"""Run with python -m unittest discover -s tests after installing requirements."""
import time
import unittest
import app

class InteractiveTests(unittest.TestCase):
    def setUp(self):
        self.client = app.app.test_client()
        self.tokens = []
    def tearDown(self):
        for token in self.tokens:
            self.client.post('/interactive/'+token+'/stop')
    def start(self, code):
        r = self.client.post('/interactive/start', json={'code': code})
        self.assertEqual(r.status_code, 200, r.json)
        token = r.json['token']; self.tokens.append(token); return token
    def poll(self, token, predicate):
        deadline = time.monotonic()+12
        while time.monotonic()<deadline:
            r = self.client.get('/interactive/'+token)
            self.assertEqual(r.status_code,200)
            if predicate(r.json): return r.json
            time.sleep(.025)
        self.fail('Expected state not reached')
    def send(self, token, number, value):
        self.poll(token,lambda r:r['waiting'] and r['prompt']==number)
        r=self.client.post('/interactive/'+token+'/input',json={'prompt':number,'value':value})
        self.assertEqual(r.status_code,200,r.json)
    def done(self,token): return self.poll(token,lambda r:r['done'])
    def test_pin(self):
        t=self.start('correct_pin = "1234"\npin = " "\nwhile pin != correct_pin:\n    pin = input("Enter your PIN: ")\nprint("Correct PIN! Access Granted.")')
        for n,v in enumerate(['1111','2222','5678','1234'],1): self.send(t,n,v)
        r=self.done(t); self.assertTrue(r['success'],r); self.assertEqual(r['output'].count('Enter your PIN: '),4); self.assertIn('Correct PIN! Access Granted.',r['output'])
    def test_loop_unicode_blank(self):
        t=self.start('for i in range(3):\n    print(input(f"Value {i}: "))')
        for n,v in enumerate(['','తెలుగు','hello'],1): self.send(t,n,v)
        r=self.done(t); self.assertTrue(r['success'],r); self.assertIn('తెలుగు',r['output'])
    def test_conditional(self):
        t=self.start('if input("Choice: ") == "yes":\n    input("Name: ")\nprint("done")'); self.send(t,1,'no'); r=self.done(t); self.assertTrue(r['success']); self.assertEqual(r['prompt'],1)
    def test_normal(self):
        t=self.start('print("hello")'); self.assertEqual(self.done(t)['output'],'hello\n')
    def test_stop(self):
        t=self.start('input("Wait: ")'); self.poll(t,lambda r:r['waiting']); r=self.client.post('/interactive/'+t+'/stop').json; self.assertTrue(r['done']); self.assertIn('cancelled',r['error'])
    def test_error(self):
        t=self.start('raise ValueError("test")'); r=self.done(t); self.assertFalse(r['success']); self.assertIn('ValueError: test',r['error'])
    def test_timeout(self):
        t=self.start('while True: pass'); r=self.done(t); self.assertFalse(r['success']); self.assertIn('timed out',r['error'])

    def test_long_input(self):
        t=self.start('name = input("Name: ")\nprint(repr(name))')
        value='  A long student name with spaces ' * 12
        self.send(t,1,value); r=self.done(t)
        self.assertTrue(r['success']); self.assertIn(repr(value),r['output'])
    def test_carriage_return_and_ansi(self):
        t=self.start('print("\\x1b[31m10%\\x1b[0m\\r99%", end="", flush=True)')
        r=self.done(t); self.assertTrue(r['success']); self.assertEqual(r['output'],'\x1b[31m10%\x1b[0m\r99%')
    def test_stdin_readline(self):
        t=self.start('import sys\nprint("Name: ",end="")\nname=sys.stdin.readline().strip()\ncity=input("City: ")\nprint(name,city)')
        self.send(t,1,'Long Name'); self.send(t,2,'Hyderabad'); r=self.done(t)
        self.assertTrue(r['success'],r); self.assertIn('Long Name Hyderabad',r['output']); self.assertGreaterEqual(r['elapsed'],0)
    def test_syntax_on_run(self):
        t=self.start('if True\n    pass'); r=self.done(t)
        self.assertFalse(r['success']); self.assertIn('SyntaxError:',r['error']); self.assertIn('line 1',r['error'])
        t=self.start('print(42)'); r=self.done(t); self.assertTrue(r['success']); self.assertEqual(r['output'],'42\n')
    def test_parallel_sessions(self):
        a=self.start('print(input("A: "))'); b=self.start('print(input("B: "))')
        self.send(a,1,'alpha'); self.send(b,1,'beta'); self.assertNotIn('beta',self.done(a)['output']); self.assertNotIn('alpha',self.done(b)['output'])
