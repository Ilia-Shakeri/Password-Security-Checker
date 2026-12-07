<p align="center">
  <img src="docs/assets/logo.png" width="80" height="80" alt="">
</p>
<h1 align="center">Password Security Checker</h1>
<p align="center">Check password strength or generate a new password. Everything runs on your device.</p>

[![Checks](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/workflows/checks.yml) [![MIT license](https://img.shields.io/badge/license-MIT-205846)](LICENSE)

## Download for Windows

**[Download v1.0.2 for Windows (.exe)](https://github.com/Ilia-Shakeri/Password-Security-Checker/releases/download/v1.0.2/Password-Security-Checker.exe)** · [SHA-256 checksum](https://github.com/Ilia-Shakeri/Password-Security-Checker/releases/download/v1.0.2/Password-Security-Checker.exe.sha256) · [Release notes](https://github.com/Ilia-Shakeri/Password-Security-Checker/releases/tag/v1.0.2)

This portable, unsigned Windows x64 build was tested on Windows 11. It includes Python and Qt. To verify the download, run this command next to the file and compare the hash with the checksum above.

```powershell
Get-FileHash .\Password-Security-Checker.exe -Algorithm SHA256
```

<img src="docs/assets/app-preview.png" width="620" alt="Password Security Checker with an eye button inside the masked password field and a Very strong result">

Preview from the current source.

## What it does

- **Estimates strength offline.** The colored meter pairs its five levels with text and emoji. It checks up to 72 characters, including spaces and Unicode.
- **Checks patterns across languages.** The [zxcvbn meter](https://github.com/dwolfhub/zxcvbn-python) and curated word lists cover English, Persian, Arabic, Urdu, Spanish, French, German, Russian, Turkish, Portuguese, Hindi, Chinese, Japanese, and Korean. The meter compares Persian and Arabic digits, common letter variants, and half-spaces. It flags simple Persian keyboard walks and common word chains, including when you add a date or a simple digit run. The clipboard keeps the text you entered.
- **Makes secure random suggestions.** Each suggestion has 20 characters, with uppercase and lowercase letters, digits, and symbols.
- **Works by keyboard and screen reader.** Real speech tests covered NVDA on Windows 11, VoiceOver on macOS, and Orca on Ubuntu X11. See the [test log](docs/ROADMAP.md#step-17-eye-button-and-live-screen-readers).

Strength is an estimate based on known patterns. Passwords are processed in memory. Breach status stays unknown.

## Use the app

| Action | Control |
| --- | --- |
| Check the current value | **Check**, or **Enter** in the field |
| Fill the field with a new password | **Suggest Password** |
| Reveal or mask the value | Click the eye in the field, or tab to it and press **Space**. **Escape** masks the value. |
| Move through the controls | **Tab** and **Shift+Tab**. **Alt+P** focuses the field |
| Copy or clear the value | **Copy** or **Clear** |

The eye is named **Show password** for screen readers. It opens a read-only preview while the edit field stays protected. Scroll sideways to read a long password. Press **Escape** or toggle the eye again to edit.

Use your platform’s usual Paste shortcut. Clipboard paste, Copy, and Check reject line breaks and control characters. If a paste would exceed the field limit, the app keeps the current text and warns you.

**Copy** sends the password to the system clipboard. Clipboard history and clipboard managers may retain copies. On X11, keep the app open until you paste if no clipboard manager is running.

## Run

Run from source with Python 3.11 through 3.14. Start from a desktop session. Setup installs the hash-pinned Qt runtime.

```sh
git clone https://github.com/Ilia-Shakeri/Password-Security-Checker.git
cd Password-Security-Checker
```

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt
.\.venv\Scripts\python.exe -m password_security_checker
```

**Ubuntu 24.04 with X11** needs these system libraries before the Python setup.

```sh
sudo apt-get install python3-venv libegl1 libgl1 libx11-xcb1 libxcb-cursor0 \
  libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 libxcb-render-util0 \
  libxcb-shape0 libxcb-sync1 libxcb-util1 libxcb-xfixes0 libxkbcommon-x11-0
```

**macOS and Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install --require-hashes -r requirements.txt
.venv/bin/python -m password_security_checker
```

The original `"Password Security Checker.py"` launcher also works with the virtual environment’s Python. If startup reports missing dependencies, repeat the install command with the Python used to launch the app.

## Test and build

With the virtual environment active, run `python -m unittest discover -s tests -v`. The hosted suite runs on Windows, macOS, and Linux. For headless Linux with X11, prefix the command with `xvfb-run -a`. Set `CHECKER_TEST_SYSTEM_CLIPBOARD=1` only in a test session where replacing the clipboard with sample text is safe.

GitHub Actions also builds and opens the unsigned Windows package. For release tags, it checks and opens the exact EXE committed with its checksum.

The [Orca smoke test](tests/accessibility/orca_smoke.py) runs in a private X11 session. It needs Orca, Speech Dispatcher with its dummy module, D-Bus, AT-SPI, Xvfb, Openbox, xdotool, and xclip. Run it with `.venv/bin/python tests/accessibility/orca_smoke.py`.

## Repository layout

| Path | Contents |
| --- | --- |
| [`password_security_checker/`](password_security_checker) | Desktop app and offline password checks |
| [`tests/`](tests) | Core, desktop, clipboard, and Orca checks |
| [`docs/`](docs) | Project page, artwork, and [test log](docs/ROADMAP.md) |
| [`scripts/`](scripts) and [`packaging/`](packaging) | Artwork tools and [Windows build instructions](packaging/README.md) |
| [`release/`](release) | Checked-in EXE and SHA-256 file |

Local builds and smoke-test downloads can go in the ignored `build/` folder. See the [MIT license](LICENSE) and [bundled runtime licenses](packaging/licenses).
