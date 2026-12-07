# Windows build

The portable x64 build uses the [pinned CPython patch](windows-python-version.txt) and the pinned PyInstaller 6.22.3 toolchain. Build dependencies go in a virtual environment. Build outputs go in `build/windows`. The package uses the official Windows Python DLL and Qt wheels. The offline app runs without bundled OpenSSL binaries.

Install [CPython 3.14.10 for Windows x64](https://www.python.org/downloads/release/python-31410/). From the repo root in PowerShell, create a build environment with that Python.

```powershell
py -3.14 -m venv build\release-venv
$python = '.\build\release-venv\Scripts\python.exe'
& $python -m pip install --require-hashes -r requirements.txt -r packaging/requirements-windows.txt
.\scripts\build_windows.ps1 -Python $python
.\scripts\test_windows_exe.ps1 -Path build\windows\Password-Security-Checker.exe
```

If you have multiple Python 3.14 installs, use the pinned interpreter's full path in the first command. The build checks the Python version, compares the DLL inside the EXE to the build runtime, checks for OpenSSL binaries, and requires Authenticode to report `NotSigned`. It writes the SHA-256 file only after those checks pass. The smoke test needs a Windows desktop session. It waits for the app's own process and accessible controls, checks the eye preview, and tests the score for a Persian keyboard row with a date.

The Windows package job repeats the build and smoke test on GitHub. On release tags it also fetches and tests the matching `release/` files. Wait for the tagged checks to pass before publishing those files as release assets.

Get the published build from the [latest release](https://github.com/Ilia-Shakeri/Password-Security-Checker/releases/latest). The release tag contains the matching repo copy and checksum in [`release/`](../release). The ignored `build/` directory holds local build outputs and can be cleared after verification.

## Runtime sources and licenses

The app uses the MIT license. The EXE includes the unmodified LGPLv3 Qt Base, PySide6 Essentials, and Shiboken libraries. The project hosts their matching source archives.

The EXE and these archives use Git LFS. If your clone contains pointer files, install Git LFS and run `git lfs pull` to fetch the actual files.

| Source archive | SHA-256 |
| --- | --- |
| [Qt Base 6.12.1](sources/qtbase-everywhere-src-6.12.1.tar.xz) | `cd837bb9fd631e20439a04eaa0c2f252f19ad92fdf5adf10229d0fbc2fab2d53` |
| [PySide6 and Shiboken 6.12.1](sources/pyside-setup-everywhere-src-6.12.1.tar.xz) | `0aa1cc6fccad1a3d326c01a793597d2c7cc9c81a9da2c2dd37e5d0bab04f2300` |

To use modified libraries, build compatible Qt for Python wheels from the [Qt build guide](https://doc.qt.io/qtforpython-6/gettingstarted/build_from_source.html) and the source archives above. Replace the `PySide6-Essentials` and `shiboken6` wheels in `.venv` with your builds, then rerun `scripts/build_windows.ps1` to combine them with the app. You can also run the Python launcher directly with those wheels.

The [license texts](licenses) for the bundled Qt libraries, Python, zxcvbn, and the PyInstaller bootloader accompany the EXE's embedded files. [Qt licensing guidance](https://www.qt.io/development/open-source-lgpl-obligations)
