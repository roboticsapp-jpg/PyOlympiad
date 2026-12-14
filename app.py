import os
import sys
import time
import hmac
import shutil
import signal
import tempfile
import threading
import secrets
import subprocess
from collections import defaultdict, deque

from flask import Flask, render_template, request, jsonify, Response
from werkzeug.middleware.proxy_fix import ProxyFix

import config

app = Flask(__name__)
app.config["SECRET_KEY"] = config.SECRET_KEY

# Render sits behind a proxy: trust one hop so request.remote_addr
# is the real client IP.
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1)

_slots = threading.BoundedSemaphore(config.MAX_CONCURRENT_RUNS)
_hits = defaultdict(deque)
_hits_lock = threading.Lock()

# ------------------------------------------------------------
#  Isolated Linux launcher
# ------------------------------------------------------------
#
# Applies resource limits, then replaces itself with the student's
# Python process. The resource limits survive exec().
#
# IMPORTANT:
# Python's -I isolated mode ignores PYTHONIOENCODING and PYTHONUTF8
# environment variables. Therefore UTF-8 must also be explicitly
# enabled with "-X utf8=1".
#
# This is especially important for Unicode output such as:
#   ✨ 🏆 ╔ ═ ║ ╗ █
#
# ANSI escape sequences are NOT removed here. They are intentionally
# preserved in stdout/stderr so the browser can render them.
#
_LAUNCHER = r"""
import os
import sys

try:
    import resource

    cpu, mem, fsize = (int(x) for x in sys.argv[2:5])

    resource.setrlimit(
        resource.RLIMIT_CPU,
        (cpu, cpu)
    )

    resource.setrlimit(
        resource.RLIMIT_AS,
        (mem, mem)
    )

    resource.setrlimit(
        resource.RLIMIT_FSIZE,
        (fsize, fsize)
    )

    resource.setrlimit(
        resource.RLIMIT_CORE,
        (0, 0)
    )

except Exception:
    pass

# IMPORTANT:
# -I isolates the Python environment.
# PYTHONIOENCODING is therefore not sufficient.
# Explicitly enable UTF-8 mode for the student's interpreter.
os.execv(
    sys.executable,
    [
        sys.executable,
        "-I",
        "-X", "utf8=1",
        "-B",
        "-u",
        sys.argv[1],
    ],
)
"""

# ------------------------------------------------------------
#  Helpers
# ------------------------------------------------------------

def _sanitize(text, temp_path):
    """
    Show 'main.py' instead of the real temporary path in tracebacks.
    """
    if not text:
        return ""

    if temp_path:
        text = text.replace(temp_path, "main.py")

        parent = os.path.dirname(temp_path)
        if parent:
            text = text.replace(parent + os.sep, "")

    return text

def _truncate(text, limit):
    """
    Keep returned output within the configured response size.
    """
    if text and len(text) > limit:
        return text[:limit] + "\n... [output truncated]"

    return text or ""

def _read(path, limit):
    """
    Read captured program output as UTF-8.

    errors='replace' prevents a malformed byte sequence from crashing
    the server. Valid Unicode, emoji, box-drawing characters, etc.
    are preserved.
    """
    try:
        with open(
            path,
            "r",
            encoding="utf-8",
            errors="replace",
            newline="",
        ) as f:
            return f.read(limit + 1)

    except OSError:
        return ""

def _clean_env(workdir):
    """
    Pass only a minimal environment to student code.

    This prevents server secrets, credentials, and unrelated
    environment variables from being inherited.

    UTF-8 is explicitly requested here. The child interpreter also
    receives '-X utf8=1' because Python isolated mode (-I) does not
    honor PYTHONIOENCODING.
    """

    env = {
        "PATH": os.environ.get(
            "PATH",
            "/usr/local/bin:/usr/bin:/bin",
        ),

        "HOME": workdir,

        "TMPDIR": workdir,

        "LANG": "C.UTF-8",

        # Keep these for normal Python launches.
        "PYTHONIOENCODING": "utf-8",
        "PYTHONDONTWRITEBYTECODE": "1",
    }

    # Windows Python needs SYSTEMROOT for normal operation.
    if os.name == "nt":
        env["SYSTEMROOT"] = os.environ.get(
            "SYSTEMROOT",
            "",
        )

    return env

def _rate_limited(ip):
    """
    Basic per-IP rate limiter.
    """
    now = time.time()

    with _hits_lock:

        # Keep memory bounded.
        if len(_hits) > 5000:
            stale_keys = [
                key
                for key, q in _hits.items()
                if not q
                or now - q[-1] > config.RATE_LIMIT_WINDOW
            ]

            for key in stale_keys:
                del _hits[key]

        q = _hits[ip]

        while q and now - q[0] > config.RATE_LIMIT_WINDOW:
            q.popleft()

        if len(q) >= config.RATE_LIMIT_MAX:
            return True

        q.append(now)

        return False

def _kill(proc):
    """
    Kill a running student process and wait briefly for cleanup.

    On POSIX, the process is started in its own process group so the
    entire child process group can be terminated.
    """

    try:
        os.killpg(
            os.getpgid(proc.pid),
            signal.SIGKILL,
        )

    except Exception:
        try:
            proc.kill()

        except Exception:
            pass

    try:
        proc.wait(timeout=2)

    except Exception:
        pass

# ------------------------------------------------------------
#  Optional site-wide password
#  Set BASIC_AUTH_USER / BASIC_AUTH_PASS in config.py
# ------------------------------------------------------------

@app.before_request
def _require_login():

    if not (
        config.BASIC_AUTH_USER
        and config.BASIC_AUTH_PASS
    ):
        return None

    if request.path == "/health":
        return None

    auth = request.authorization

    if auth:

        user_ok = hmac.compare_digest(
            (auth.username or "").encode(),
            config.BASIC_AUTH_USER.encode(),
        )

        pass_ok = hmac.compare_digest(
            (auth.password or "").encode(),
            config.BASIC_AUTH_PASS.encode(),
        )

        if user_ok and pass_ok:
            return None

    return Response(
        "Login required",
        401,
        {
            "WWW-Authenticate":
                'Basic realm="PyOlympiad"'
        },
    )

# ------------------------------------------------------------
#  Routes
# ------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/health")
def health():
    return "ok", 200

@app.route("/run", methods=["POST"])
def run_code():

    data = request.get_json(silent=True) or {}

    code = data.get("code", "")
    user_input = data.get("input", "")

    # --------------------------------------------------------
    # Validate request
    # --------------------------------------------------------

    if not isinstance(code, str):
        return jsonify({
            "success": False,
            "output": "",
            "error": "Invalid code.",
        }), 400

    if not isinstance(user_input, str):
        user_input = ""

    if len(code) > config.MAX_CODE_SIZE:
        return jsonify({
            "success": False,
            "output": "",
            "error": "Code is too large.",
        }), 400

    if len(user_input) > config.MAX_INPUT_SIZE:
        return jsonify({
            "success": False,
            "output": "",
            "error": "Input is too large.",
        }), 400

    if not code.strip():
        return jsonify({
            "success": False,
            "output": "",
            "error": "Please enter some Python code.",
        }), 400

    # --------------------------------------------------------
    # Rate limiting
    # --------------------------------------------------------

    if _rate_limited(
        request.remote_addr or "unknown"
    ):
        return jsonify({
            "success": False,
            "output": "",
            "error": (
                "Too many runs in a short time. "
                "Please wait a few seconds and try again."
            ),
        }), 429

    # --------------------------------------------------------
    # Concurrent execution limit
    # --------------------------------------------------------

    if not _slots.acquire(blocking=False):
        return jsonify({
            "success": False,
            "output": "",
            "error": (
                "The server is busy running other programs. "
                "Please try again in a moment."
            ),
        }), 503

    workdir = None
    proc = None

    try:

        # ----------------------------------------------------
        # Every run receives a completely isolated directory.
        # ----------------------------------------------------

        workdir = tempfile.mkdtemp(
            prefix="pyrun_"
        )

        temp_path = os.path.join(
            workdir,
            "main.py",
        )

        in_path = os.path.join(
            workdir,
            ".stdin",
        )

        out_path = os.path.join(
            workdir,
            ".stdout",
        )

        err_path = os.path.join(
            workdir,
            ".stderr",
        )

        # ----------------------------------------------------
        # Write student's source code as UTF-8.
        # ----------------------------------------------------

        with open(
            temp_path,
            "w",
            encoding="utf-8",
        ) as f:
            f.write(code)

        # ----------------------------------------------------
        # Write supplied input as UTF-8.
        # ----------------------------------------------------

        with open(
            in_path,
            "w",
            encoding="utf-8",
        ) as f:
            f.write(user_input)

        # ----------------------------------------------------
        # Build execution command.
        # ----------------------------------------------------
        #
        # IMPORTANT:
        # "-X utf8=1" is deliberately specified directly on the
        # Python command line.
        #
        # This is required because "-I" isolated mode does not
        # honor PYTHONIOENCODING/PYTHONUTF8 from the environment.
        #
        # Therefore Unicode output such as:
        #
        #   ✨
        #   🏆
        #   ╔══════════════╗
        #   ██████████████
        #
        # is emitted as UTF-8 instead of Windows CP1252.
        #
        if os.name == "posix":

            cmd = [
                sys.executable,

                # Isolated Python environment.
                "-I",

                # Explicit UTF-8 mode.
                "-X",
                "utf8=1",

                # Execute the launcher.
                "-c",
                _LAUNCHER,

                # Launcher arguments.
                temp_path,
                str(config.CPU_LIMIT),
                str(config.MEMORY_LIMIT),
                str(config.MAX_FILE_BYTES),
            ]

        else:

            cmd = [
                sys.executable,

                # Isolated Python environment.
                "-I",

                # Explicit UTF-8 mode.
                "-X",
                "utf8=1",

                # Don't create __pycache__.
                "-B",

                # Student program.
                temp_path,
            ]

        # ----------------------------------------------------
        # Open redirected stdin/stdout/stderr.
        # ----------------------------------------------------
        #
        # Files are used instead of subprocess.PIPE so that
        # unlimited output cannot accumulate in server memory.
        #
        # On POSIX, RLIMIT_FSIZE is also applied by _LAUNCHER.
        #

        with open(
            in_path,
            "rb",
        ) as fin, open(
            out_path,
            "wb",
        ) as fout, open(
            err_path,
            "wb",
        ) as ferr:

            proc = subprocess.Popen(
                cmd,

                stdin=fin,
                stdout=fout,
                stderr=ferr,

                cwd=workdir,

                env=_clean_env(workdir),

                # Give POSIX executions their own process group
                # so timeout termination kills child processes too.
                start_new_session=(
                    os.name == "posix"
                ),
            )

            # ------------------------------------------------
            # Wait for normal completion or timeout.
            # ------------------------------------------------

            try:

                proc.wait(
                    timeout=config.CODE_TIMEOUT
                )

                timed_out = False

            except subprocess.TimeoutExpired:

                _kill(proc)

                timed_out = True

        # ----------------------------------------------------
        # Read captured output.
        # ----------------------------------------------------
        #
        # ANSI escape sequences are intentionally preserved.
        #
        # For example:
        #
        #   ESC[1;33m✨ Student Profile ESC[0m
        #
        # reaches the frontend unchanged.
        #
        # The frontend ANSI renderer is responsible for converting
        # those sequences into safe styled HTML.
        #
        stdout = _truncate(
            _read(
                out_path,
                config.MAX_OUTPUT_SIZE,
            ),
            config.MAX_OUTPUT_SIZE,
        )

        stderr = _truncate(
            _read(
                err_path,
                config.MAX_OUTPUT_SIZE,
            ),
            config.MAX_OUTPUT_SIZE,
        )

        # Hide temporary server paths in tracebacks.
        stderr = _sanitize(
            stderr,
            temp_path,
        )

        # ----------------------------------------------------
        # Timeout response
        # ----------------------------------------------------

        if timed_out:

            return jsonify({
                "success": False,

                "output": stdout,

                "error": (
                    "Program execution timed out.\n"
                    "Please check your code for an infinite loop "
                    "or missing input()."
                ),
            })

        # ----------------------------------------------------
        # Successful execution
        # ----------------------------------------------------

        if proc.returncode == 0:

            return jsonify({
                "success": True,
                "output": stdout,
                "error": "",
            })

        # ----------------------------------------------------
        # Program error
        # ----------------------------------------------------

        return jsonify({
            "success": False,

            "output": stdout,

            "error": (
                stderr
                or f"Program exited with code {proc.returncode}."
            ),
        })

    # --------------------------------------------------------
    # Unexpected server-side error
    # --------------------------------------------------------

    except Exception:

        app.logger.exception(
            "run failed"
        )

        return jsonify({
            "success": False,
            "output": "",
            "error": (
                "Internal server error. "
                "Please try again."
            ),
        }), 500

    # --------------------------------------------------------
    # Always clean up
    # --------------------------------------------------------

    finally:

        if (
            proc is not None
            and proc.poll() is None
        ):
            _kill(proc)

        if workdir:
            shutil.rmtree(
                workdir,
                ignore_errors=True,
            )

        _slots.release()


# Interactive sessions: one real Python process per Run, with live stdin.
# Keep the original /run endpoint for batch/API compatibility.
_sessions = {}
_sessions_lock = threading.Lock()
_INTERACTIVE_BOOTSTRAP = r"""
import builtins, os, sys, types
_original_stdin = sys.stdin
_count = 0
_root = os.path.dirname(os.path.abspath(__file__))
_source = os.path.join(_root, 'main.py')
def _request_line():
    global _count
    sys.stdout.flush()
    _count += 1
    with open(os.path.join(_root, '.prompt.tmp'), 'w', encoding='ascii') as f:
        f.write(str(_count))
    os.replace(os.path.join(_root, '.prompt.tmp'), os.path.join(_root, '.prompt'))
    value = _original_stdin.readline()
    if value:
        print(value, end='', flush=True)
    return value
class _InteractiveStdin:
    def __init__(self):
        self.pending = ''
    def readline(self, size=-1):
        if size == 0:
            return ''
        if not self.pending:
            self.pending = _request_line()
        result = self.pending if size < 0 else self.pending[:size]
        self.pending = self.pending[len(result):]
        return result
    def __getattr__(self, name):
        return getattr(_original_stdin, name)
sys.stdin = _InteractiveStdin()
def _live_input(prompt=''):
    print(str(prompt), end='', flush=True)
    value = sys.stdin.readline()
    if not value:
        raise EOFError('EOF when reading a line')
    return value.removesuffix('\n')
builtins.input = _live_input
sys.argv = [_source]
with open(_source, 'rb') as f:
    code = compile(f.read(), _source, 'exec')
module = types.ModuleType('__main__')
module.__file__ = _source
module.__package__ = None
sys.modules['__main__'] = module
exec(code, module.__dict__)
"""

class InteractiveRun:
    def __init__(self, workdir, proc):
        self.workdir, self.proc = workdir, proc
        self.lock = threading.Lock()
        self.started = self.last_contact = time.monotonic()
        self.submitted = self.input_bytes = 0
        self.result = None
        self.finished = None

    def prompt(self):
        try:
            with open(os.path.join(self.workdir, '.prompt'), encoding='ascii') as f:
                return int(f.read(32))
        except (OSError, ValueError):
            return 0

    def snapshot(self):
        if self.result is not None:
            return self.result
        prompt = self.prompt()
        out = _truncate(_read(os.path.join(self.workdir, '.stdout'), config.MAX_OUTPUT_SIZE), config.MAX_OUTPUT_SIZE)
        err = _truncate(_read(os.path.join(self.workdir, '.stderr'), config.MAX_OUTPUT_SIZE), config.MAX_OUTPUT_SIZE)
        err = _sanitize(err, os.path.join(self.workdir, 'main.py'))
        return dict(done=False, output=out, error=err, waiting=prompt > self.submitted, prompt=prompt)

    def finish(self, reason=None):
        if self.result is not None:
            return
        if self.proc.poll() is None:
            _kill(self.proc)
        snap = self.snapshot()
        snap.update(done=True, waiting=False, success=reason is None and self.proc.returncode == 0, elapsed=round(time.monotonic()-self.started, 3))
        if reason:
            snap['error'] = (snap['error'] + '\n' + reason).strip()
        elif self.proc.returncode != 0 and not snap['error']:
            snap['error'] = f'Program exited with code {self.proc.returncode}.'
        self.result = snap
        self.finished = time.monotonic()
        try:
            self.proc.stdin.close()
        except OSError:
            pass
        shutil.rmtree(self.workdir, ignore_errors=True)
        _slots.release()

    def watch(self):
        while True:
            with self.lock:
                if self.result is not None:
                    return
                now = time.monotonic()
                if self.proc.poll() is not None:
                    self.finish()
                elif now - self.last_contact > config.INTERACTIVE_IDLE_TIMEOUT:
                    self.finish('Session disconnected or inactive.')
                elif now - self.started > config.INTERACTIVE_TIMEOUT:
                    self.finish('Interactive session time limit reached.')
                elif self.prompt() <= self.submitted and now - self.last_input > config.CODE_TIMEOUT:
                    self.finish('Program execution timed out. Check for an infinite loop.')
                if self.result is not None:
                    return
            time.sleep(0.1)


def _get_run(token):
    with _sessions_lock:
        return _sessions.get(token)


@app.post('/interactive/start')
def interactive_start():
    data = request.get_json(silent=True) or {}
    code = data.get('code') if isinstance(data, dict) else None
    if not isinstance(code, str) or not code.strip() or len(code) > config.MAX_CODE_SIZE:
        return jsonify(error='Please enter valid Python code within the size limit.'), 400
    if _rate_limited(request.remote_addr or 'unknown'):
        return jsonify(error='Too many runs. Please try again shortly.'), 429
    if not _slots.acquire(blocking=False):
        return jsonify(error='The server is busy. Please try again shortly.'), 503
    workdir = None
    proc = None
    try:
        workdir = tempfile.mkdtemp(prefix='pyrun_')
        source = os.path.join(workdir, 'main.py')
        bootstrap = os.path.join(workdir, '_interactive.py')
        with open(source, 'w', encoding='utf-8') as f:
            f.write(code)
        with open(bootstrap, 'w', encoding='utf-8') as f:
            f.write(_INTERACTIVE_BOOTSTRAP)
        if os.name == 'posix':
            cmd = [sys.executable, '-I', '-X', 'utf8=1', '-c', _LAUNCHER, bootstrap, str(config.CPU_LIMIT), str(config.MEMORY_LIMIT), str(config.MAX_FILE_BYTES)]
        else:
            cmd = [sys.executable, '-I', '-X', 'utf8=1', '-B', '-u', bootstrap]
        with open(os.path.join(workdir, '.stdout'), 'wb') as out, open(os.path.join(workdir, '.stderr'), 'wb') as err:
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=out, stderr=err, cwd=workdir, env=_clean_env(workdir), start_new_session=os.name == 'posix', bufsize=0)
        run = InteractiveRun(workdir, proc)
        run.last_input = run.started
        token = secrets.token_urlsafe(32)
        with _sessions_lock:
            for key, old in list(_sessions.items()):
                if old.finished is not None and time.monotonic() - old.finished > 120:
                    del _sessions[key]
            _sessions[token] = run
        threading.Thread(target=run.watch, daemon=True).start()
        return jsonify(token=token)
    except Exception:
        if proc is not None:
            _kill(proc)
        if workdir:
            shutil.rmtree(workdir, ignore_errors=True)
        _slots.release()
        app.logger.exception('Interactive start failed')
        return jsonify(error='Unable to start Python.'), 500


@app.get('/interactive/<token>')
def interactive_poll(token):
    run = _get_run(token)
    if run is None:
        return jsonify(error='Execution session expired.'), 404
    with run.lock:
        run.last_contact = time.monotonic()
        if run.result is None and run.proc.poll() is not None:
            run.finish()
        return jsonify(run.snapshot())


@app.post('/interactive/<token>/input')
def interactive_input(token):
    run = _get_run(token)
    if run is None:
        return jsonify(error='Execution session expired.'), 404
    data = request.get_json(silent=True) or {}
    value = data.get('value') if isinstance(data, dict) else None
    if not isinstance(value, str) or '\n' in value or '\r' in value:
        return jsonify(error='Enter one line at a time.'), 400
    try:
        payload = (value + '\n').encode('utf-8')
    except UnicodeError:
        return jsonify(error='Invalid input text.'), 400
    with run.lock:
        if run.result is not None or run.proc.poll() is not None:
            return jsonify(error='Program has finished.'), 409
        if run.prompt() <= run.submitted or data.get('prompt') != run.prompt():
            return jsonify(error='No matching input request is pending.'), 409
        if len(payload) > 4096 or run.input_bytes + len(payload) > config.MAX_INPUT_SIZE:
            return jsonify(error='Input size limit reached.'), 400
        try:
            if os.name == 'posix':
                os.set_blocking(run.proc.stdin.fileno(), False)
            written = run.proc.stdin.write(payload)
            if written != len(payload):
                run.finish('Unable to deliver complete input.')
                return jsonify(error='Unable to deliver input.'), 409
        except (OSError, ValueError):
            run.finish('Unable to deliver input.')
            return jsonify(error='Unable to deliver input.'), 409
        run.submitted += 1
        run.input_bytes += len(payload)
        run.last_contact = run.last_input = time.monotonic()
        return jsonify(ok=True)


@app.post('/interactive/<token>/stop')
def interactive_stop(token):
    run = _get_run(token)
    if run is None:
        return jsonify(error='Execution session expired.'), 404
    with run.lock:
        run.finish('Execution cancelled.')
        return jsonify(run.result)

# ------------------------------------------------------------
#  Entry point
#
#  Local development only.
#  Render uses gunicorn.
# ------------------------------------------------------------

if __name__ == "__main__":

    app.run(
        host=config.HOST,
        port=config.PORT,
        debug=config.DEBUG,
    )
