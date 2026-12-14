# PyOlympiad 🐍

**Write, Run, and Learn Python Online.**

PyOlympiad is a browser-based Python coding environment built with **Flask**. It allows students to write, execute, and test Python programs directly through a web interface without installing a separate coding environment.

The platform provides a simple coding interface where students can enter Python code, provide custom input, execute programs, and view their output or errors instantly.

## 🌐 Live Application

**PyOlympiad – Online Python Coding Platform**

[https://pyolympiad.vercel.app/](https://pyolympiad.vercel.app/)

Open the application directly in your browser and start coding in Python.

## ✨ Features

- **Online Python Editor:** Write Python programs directly in your browser.
- **Code Execution:** Execute Python programs and view results instantly.
- **Standard Input Support:** Accept user input through `input()`.
- **Output Display:** View program output and execution errors.
- **Execution Timeout:** Stop programs that exceed the configured execution time.
- **Temporary Working Directories:** Create temporary directories for individual executions.
- **Code Size Restrictions:** Limit the maximum submitted code size.
- **Input and Output Limits:** Prevent excessively large input and output.
- **Rate Limiting:** Restrict excessive execution requests from individual IP addresses.
- **Concurrent Execution Control:** Limit the number of programs running simultaneously.
- **Health Check:** Provide an endpoint for deployment monitoring.
- **Unicode Support:** Display UTF-8 characters, symbols, and emojis.
- **Responsive Interface:** Access the coding environment through supported desktop and mobile browsers.

## 🛠️ Technology Stack

| Technology      | Purpose                                     |
| --------------- | ------------------------------------------- |
| Python          | Main programming language                   |
| Flask 3.0.3     | Backend web framework                       |
| Gunicorn 22.0.0 | WSGI production server                      |
| HTML5           | Web page structure                          |
| CSS3            | User interface styling                      |
| JavaScript      | Frontend interactions and API communication |
| Vercel          | Live application deployment                 |

## 📁 Project Structure

```text
PyOlympiad-main/
│
├── app.py
├── config.py
├── requirements.txt
├── templates/
│   └── index.html
│
└── README.md
```

### File Description

| File                   | Description                                          |
| ---------------------- | ---------------------------------------------------- |
| `app.py`               | Flask application and Python code execution endpoint |
| `config.py`            | Application configuration and execution settings     |
| `requirements.txt`     | Required Python dependencies                         |
| `templates/index.html` | Main browser-based Python coding interface           |
| `README.md`            | Project documentation                                |

## ⚙️ Requirements

Before running the application locally, make sure you have:

- Python 3.9 or newer (Python 3.10+ recommended).
- pip package manager.
- A working Python interpreter available to the Flask process.
- A code editor such as VS Code (optional).

## 🚀 Installation and Setup

### Step 1: Clone the Repository

```bash
git clone YOUR_REPOSITORY_URL
```

Alternatively, download and extract the project ZIP file.

### Step 2: Open the Project Directory

```bash
cd PyOlympiad-main
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Run the Application

```bash
python app.py
```

### Step 5: Open in Browser

Visit:

```text
http://127.0.0.1:5000
```

The application will now be available on your local machine.

## 🔧 Configuration

Application settings are maintained in `config.py`. Most deployment settings can be overridden using environment variables.

| Setting           | Environment Variable  | Default              | Description                       |
| ----------------- | --------------------- | -------------------- | --------------------------------- |
| Secret Key        | `SECRET_KEY`          | `dev-only-change-me` | Flask security key                |
| Debug Mode        | `DEBUG`               | `false`              | Enables Flask debug mode          |
| Host              | `HOST`                | `0.0.0.0`            | Server bind address               |
| Port              | `PORT`                | `5000`               | Application port                  |
| Execution Timeout | `CODE_TIMEOUT`        | `5`                  | Maximum execution time in seconds |
| CPU Limit         | `CPU_LIMIT`           | `10`                 | POSIX CPU time limit in seconds   |
| Memory Limit      | `MEMORY_MB`           | `256`                | Memory limit in MB                |
| Concurrent Runs   | `MAX_CONCURRENT_RUNS` | `3`                  | Maximum simultaneous executions   |
| Rate Limit        | `RATE_LIMIT_MAX`      | `120`                | Maximum requests per IP           |
| Rate Limit Window | `RATE_LIMIT_WINDOW`   | `60`                 | Rate-limit window in seconds      |

### Fixed Execution Limits

The application also defines the following limits in `config.py`:

- Maximum submitted code: 20,000 characters.
- Maximum standard input: 10,000 characters.
- Maximum returned output per stream: 50,000 characters.
- Maximum file size written by a student program on POSIX: 1 MB.

### Production Recommendations

- Use a strong and unique `SECRET_KEY`.
- Keep debug mode disabled.
- Configure appropriate execution limits.
- Use isolated execution environments for submitted programs.

## 🌍 Deployment

### Vercel Deployment

PyOlympiad is deployed on Vercel and can be accessed using the following production URL:

[**https://pyolympiad.vercel.app/**](https://pyolympiad.vercel.app/)

Students can access the application directly without installing Python or setting up the project locally.

For deployment updates:

1. Connect the project repository to Vercel.
2. Configure the required environment variables.
3. Deploy the latest project changes.
4. Test the live application.
5. Verify the code execution endpoint.

**Deployment Considerations:**

Vercel uses a serverless execution environment, which differs from a continuously running local Flask server. Temporary filesystem access, subprocess execution, execution duration, and operating-system resource limits depend on the deployment runtime and configuration.

Verify that all code execution features work correctly in production. For a public coding platform, a separate isolated Linux execution service is recommended.

### Gunicorn Deployment

For traditional Linux-based hosting platforms, the application can be started using Gunicorn.

```bash
gunicorn --workers 1 --threads 8 app:app
```

For platforms such as Render:

**Build Command:**

```bash
pip install -r requirements.txt
```

**Start Command:**

```bash
gunicorn --workers 1 --threads 8 app:app
```

Configure the necessary environment variables in the hosting dashboard.

## 🔌 API Documentation

PyOlympiad provides an API endpoint for executing Python programs.

### Execute Python Code

**Endpoint:**

```text
POST /run
```

**Content-Type:**

```text
application/json
```

### Example Request

```json
{
  "code": "name = input('Name: ')\nprint('Hello,', name)",
  "input": "Ram"
}
```

### Example Output

```json
{
  "success": true,
  "output": "Name: Hello, Ram",
  "error": ""
}
```

The actual response depends on the submitted program and the application's output-capture implementation.

### Response Parameters

| Parameter | Description                                              |
| --------- | -------------------------------------------------------- |
| `success` | Indicates whether the program completed successfully     |
| `output`  | Contains captured standard output                        |
| `error`   | Contains captured error text or execution error messages |

### API Execution Process

1. The browser submits Python code and standard input.
2. The Flask backend validates the submitted data.
3. Rate and concurrency limits are applied.
4. A temporary working directory is created.
5. The Python program is executed.
6. Standard output and errors are captured.
7. The execution result is returned as JSON.
8. The temporary working directory is removed.

## ❤️ Health Check

The application provides a health-check endpoint for deployment monitoring.

**Endpoint:**

```text
GET /health
```

**Expected Response:**

```text
ok
```

**HTTP Status:**

```text
200 OK
```

This endpoint can be configured as the health-check path on supported hosting platforms.

## 🔒 Security Considerations

PyOlympiad executes Python programs submitted by users.

Resource limits and temporary directories provide useful safeguards, but **they do not make arbitrary code execution completely secure**.

Before making the application publicly available, consider the following security recommendations:

- Run submitted programs inside dedicated isolated containers or virtual machines.
- Use a non-root operating-system account.
- Apply container-level CPU, memory, process, and filesystem restrictions.
- Restrict network access from submitted programs.
- Never expose application secrets or production database credentials to the execution environment.
- Do not mount sensitive host directories or Docker sockets.
- Monitor execution activity and suspicious requests.
- Keep the operating system and Python runtime updated.
- Test the execution sandbox against potential security vulnerabilities.

### Operating System Limitations

The POSIX execution launcher applies resource limits on supported Linux/Unix systems.

The Windows execution path does not provide the same operating-system-level CPU, memory, and file-size restrictions.

For public deployment, use a properly isolated Linux execution environment rather than relying on the Windows execution path.

## 🎯 Project Objective

The main objective of PyOlympiad is to provide students with an accessible Python programming environment.

It helps students:

- Practice Python programming.
- Understand programming concepts.
- Test coding solutions.
- Learn through practical coding exercises.
- Execute Python programs without installing a local development environment.

## 📌 Future Enhancements

Potential improvements for future versions include:

- Support for additional programming languages.
- Python coding challenges and practice problems.
- Automated test-case evaluation.
- Student coding progress tracking.
- Programming competitions.
- Leaderboards and rankings.
- Enhanced code editor features.

These are possible future improvements and are not claimed as existing features.

## 📄 License

No license file was included in the supplied project archive.

Add a `LICENSE` file before redistributing the project if you intend to publish it as open source.

---

## 👨‍💻 Project Information

**Project Name:** PyOlympiad

**Category:** Educational Technology / Online Coding Platform

**Backend:** Python Flask

**Frontend:** HTML, CSS, JavaScript

**Deployment:** Vercel

**Live Website:** [https://pyolympiad.vercel.app/](https://pyolympiad.vercel.app/)

**PyOlympiad – Write. Run. Learn. Code.**

## Live interactive input (updated)

Click Run once. The interpreter runs continuously in a separate process. When Python calls `input()`, the shell displays its actual prompt and a response field appears. Enter a value (or an empty line) and press Enter. Repeated, conditional and loop inputs do not require restarting the program. Stop terminates the session. The existing `/run` endpoint remains available for batch input.

### Deployment requirements

Use a persistent Flask/Gunicorn host such as Render, with **one worker and multiple threads**, e.g. `gunicorn --workers 1 --threads 8 app:app`. Sessions are stored in worker memory, so multiple workers, multiple replicas, or serverless request execution (such as Vercel Functions) are not supported by this implementation. Local development: `python app.py`.

Default limits: 300 seconds per interactive session, 30 seconds without browser contact, 5 seconds between execution start/input submission and the next input request or completion, 10,000 cumulative input bytes, 4,096 bytes per input line, and three simultaneous executions. CPU, memory, and output limits remain in effect on Linux. Adjust `INTERACTIVE_TIMEOUT`, `INTERACTIVE_IDLE_TIMEOUT`, `CODE_TIMEOUT` and `MAX_CONCURRENT_RUNS` through environment variables. Windows lacks the Linux resource limits.

This update supports Python's built-in `input()`; direct `sys.stdin` reads and terminal-specific programs are not interactive through this UI. The shell echoes submitted input (do not enter real passwords).

### Security

The inherited subprocess/resource-limit design is not a security sandbox for untrusted Python. Python isolated mode, a temporary directory and a minimal environment do not prevent filesystem/network access or all process abuse. Before exposing this service to untrusted users, run student code in a separately isolated, restricted execution environment with network and filesystem restrictions, process limits, and no server credentials.

### Regression tests

Install dependencies (`pip install -r requirements.txt`) and run `python -m unittest discover -s tests`. Tests cover repeated PIN input, conditional execution, loop input, Unicode, empty input, ordinary output, cancellation, exceptions and timeout. In the preparation environment Flask was unavailable, so backend route logic was exercised with a minimal test adapter and real system Python child processes; actual Flask HTTP integration and browser UI still need deployment smoke testing.

### Inline terminal input
Input is entered beside the runtime prompt in Shell Output. The field fills the remaining row width. Press Enter on the keyboard; no separate Enter button is shown. Long prompts wrap within their own column on narrow screens. The separate Program Input panel has been removed. Clear is disabled during execution; use Stop to cancel.


### Matching inline shell controls
The prompt and typed input inherit the console typography. Compact neutral borders and a visible focus state keep the controls minimal. Touch screens use matching 16px console typography to reduce mobile keyboard zoom.

## Auto-expanding shell input and formatted output

The input field fills the available shell width, with a visible border and focus state. Long values scroll within the field. Submit with keyboard Enter; no separate button is shown. Completed output preserves fixed-width columns and supports horizontal scrolling; the active prompt wraps. ANSI SGR strikethrough is supported, and carriage returns overwrite the current line (basic progress bars). This is not a full terminal emulator; cursor movement, complex terminal applications and direct stdin reads remain unsupported.

Verification: nine interactive backend tests were exercised using real Python subprocesses with a lightweight Flask-route adapter (Flask unavailable in the verification environment). Chromium DOM tests at 1280, 390 and 320 px verified expanding/shrinking input, width bounds, ANSI color rendering, whitespace, carriage returns, safe text rendering and wide-output scrolling. A live Flask/browser end-to-end deployment test is still required. External Python packages are not guaranteed to be installed. Do not expose the inherited subprocess runner to untrusted students without separate execution isolation.

## Advanced learning update

Open the editor menu (☰) for **Run history**. Run history stores the last 20 completed program source snapshots and statuses in this browser's local storage (not the server); clear it from the history dialog on shared computers. Do not include secrets in student code. Run automatically reports Python syntax errors in the shell. Error hints are rule-based, not AI. The displayed elapsed time includes time spent waiting for input.

Interactive `sys.stdin.readline()` is supported along with `input()`; raw stdin reads, iteration, terminal EOF controls and full terminal emulation are not supported. Package requirements include colorama, tabulate and rich; install dependencies before deployment. Package compatibility has not been verified in the test environment.

### Manual test guide (standalone files in examples/)

| Example | Input / expected result |
|---|---|
| 01_login.py | 1111, 2222, 1234: two red errors, green success |
| 02_stdin.py | Long full name, city: both prompts work |
| 03_table.py | Aligned Unicode stock table with colored quantities |
| 04_id_card.py | Full name and student ID: centered heading and aligned borders |
| 05_progress.py | Progress updates on one line, then Done |
| 06_validation.py | abc, 0, 5: two retries then 20.0 |
| 07_nested.py | 2, name, 3 marks, name, 3 marks: two summaries |
| 08_packages.py | Table, Rich panel and colored text (dependencies required) |
| 09_unicode.py | Telugu or blank input: exact representation and Unicode output |
| 10_stop.py | Press Stop; rerun a normal program. Without Stop, timeout should occur |
| 11_error.py | 0: previous output, ZeroDivisionError and learning hint |
| 12_syntax.py | Run: line 1 syntax error |

Also verify history restoration, clearing history, running valid and invalid code, and mobile input resizing. Run `python -m unittest discover -s tests` after installing requirements. In this development environment 12 regression tests passed using a Flask route adapter with actual subprocesses; full Flask and browser deployment testing and package imports were not verified.

**Deployment warning:** Resource limits and independent temporary folders are not a security sandbox. Do not expose untrusted Python execution to students or the public without a separate hardened execution service/container isolation with no host secrets, restricted networking, filesystem and process limits. Keep a persistent single-worker server for the existing in-memory session model. Classroom-scale load testing is still required. Graphics output, debugger, autocomplete, and automatic grading are not part of this update.
