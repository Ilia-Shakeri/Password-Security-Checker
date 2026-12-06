# Password Security Checker

<img src="docs/assets/logo.png" width="72" height="72" alt="Password Security Checker mark">

Check how easy a password may be to guess, or generate a new one. The app works offline after setup.

## Download for Windows

[Download the unsigned Windows x64 EXE](https://media.githubusercontent.com/media/Ilia-Shakeri/Password-Security-Checker/main/release/Password-Security-Checker.exe) · [SHA-256](release/Password-Security-Checker.exe.sha256) · [Build and licenses](packaging/README.md)

The portable EXE runs without a separate Python install. The build was tested on Windows 11. To check a download in PowerShell, run `Get-FileHash .\Password-Security-Checker.exe -Algorithm SHA256` and compare the hash with the checksum file.

## Run

Use Python 3.11 through 3.14. Setup installs the hash-pinned Qt runtime.

On Ubuntu 24.04 with X11, install the system libraries first.

```sh
sudo apt-get install python3-venv libegl1 libgl1 libx11-xcb1 libxcb-cursor0 \
  libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 \
  libxcb-shape0 libxcb-sync1 libxcb-util1 libxcb-xfixes0 libxkbcommon-x11-0
```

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
- **Show password** reveals the field. Clear the box or press **Escape** to mask it again. **Tab** moves through the controls. **Alt+P** focuses the field.
- **Copy** writes single-line text to the system clipboard. Paste into the field with your usual shortcut. Clipboard paste, Copy, and Check reject line breaks and control characters.
- **Clear** empties the field, removes its result and returns focus to the field.

System clipboard history and clipboard managers may keep copies. On Linux with X11, a clipboard manager can keep the copied text available after the app closes.

The offline meter checks English and common words, names, and phrases in Persian, Arabic, Urdu, Spanish, French, German, Russian, Turkish, Portuguese, Hindi, Chinese, Japanese, and Korean. It handles Persian and Arabic digits, Arabic and Persian letter variants, and half-spaces in its comparison. It can still miss local words, names and phrases. Password checks run in memory. Breach status stays unknown.

If startup reports missing dependencies, repeat the install command with the same Python used to run the app. Start from a desktop session to open the window.

## Screen reader

Orca on Ubuntu 24.04 X11 read the protected field, keyboard controls, validation, strength, and action confirmations. The masked test samples stayed out of its speech. The [Orca test](tests/accessibility/orca_smoke.py) runs against a private X11 session with synthetic input. It needs Orca, Speech Dispatcher with its dummy module, D-Bus, AT-SPI, Xvfb, Openbox, xdotool, and xclip.

```sh
.venv/bin/python tests/accessibility/orca_smoke.py
```

## Test

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

On macOS or Linux, use `.venv/bin/python -m unittest discover -s tests -v`. On headless Linux, use `xvfb-run -a` for tests against an X11 display.

The system clipboard test runs on GitHub Actions. To run it locally with a disposable display or test session, set `CHECKER_TEST_SYSTEM_CLIPBOARD=1`. It replaces the current clipboard contents with sample text.

[Docs page](docs/index.html) · [CI runs](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/workflows/checks.yml) · [Upgrade roadmap and test log](docs/ROADMAP.md) · [MIT license](LICENSE)
