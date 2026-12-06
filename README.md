# Password Security Checker

Check how easy a password may be to guess, or generate a new one. The Tkinter app works offline after setup.

## Run

Use Python 3.11 through 3.14 with Tkinter. Run `python -m tkinter` on Windows or `python3 -m tkinter` on macOS or Linux to check that Tk opens a window. On Debian or Ubuntu, the system Python uses the `python3-tk` and `python3-venv` packages.

```sh
git clone https://github.com/Ilia-Shakeri/Password-Security-Checker.git
cd Password-Security-Checker
```

Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
.\.venv\Scripts\python.exe -m password_security_checker
```

macOS and Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.txt
.venv/bin/python -m password_security_checker
```

You can also run `"Password Security Checker.py"` with the same virtual environment's Python.

## Check and generate

- **Check** or **Enter** estimates how easy the text may be to guess. The local [zxcvbn meter](https://github.com/dwolfhub/zxcvbn-python) checks common patterns and scores up to 72 characters, including spaces and Unicode. It compares some look-alike forms and invisible marks for scoring while keeping your input intact.
- **Suggest Password** fills the masked field with a 20-character password and checks it. Each suggestion uses the system's secure random source and includes lowercase and uppercase letters, digits and symbols.
- **Show** reveals the field. **Hide** or **Escape** masks it. **Tab** moves through the controls. **Alt+P** focuses the field.
- **Copy** writes single-line text to the system clipboard. Paste into the field with your usual shortcut. Clipboard paste, Copy, and Check reject line breaks and control characters.
- **Clear** empties the field, removes its result and returns focus to the field.

System clipboard history and clipboard managers may keep copies. On Linux with X11, a clipboard manager can keep the copied text available after the app closes.

The offline meter checks English and common words, names, and phrases in Persian, Arabic, Urdu, Spanish, French, German, Russian, Turkish, Portuguese, Hindi, Chinese, Japanese, and Korean. It handles Persian and Arabic digits, Arabic and Persian letter variants, and half-spaces in its comparison. It can still miss local words, names and phrases. Password checks run in memory. Breach status stays unknown.

If startup reports missing dependencies, repeat the install command with the same Python used to run the app. If Tk cannot open a window, check Tk from a desktop session.

## Test

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On macOS or Linux, use `.venv/bin/python -m unittest discover -s tests -v`. The Tk tests need a display. On headless Linux, run the command with `xvfb-run -a`.

The system clipboard test runs on GitHub Actions. To run it locally with a disposable display or test session, set `CHECKER_TEST_SYSTEM_CLIPBOARD=1`. It replaces the current clipboard contents with sample text.

[CI runs](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/workflows/checks.yml) · [Upgrade roadmap and test log](docs/ROADMAP.md) · [MIT license](LICENSE)
