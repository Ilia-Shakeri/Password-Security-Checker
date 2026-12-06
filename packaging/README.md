# Windows build

The portable x64 EXE was built with CPython 3.14.5 and the pinned PyInstaller 6.22.3 toolchain. The build installs into the project's virtual environment and saves its outputs under `build/windows`. It uses Windows libraries from the operating system and takes the packaged runtime files from Python and its installed wheels.

From the repo root in PowerShell, after creating `.venv` as shown in the [setup guide](../README.md#run)

```powershell
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements.txt -r packaging/requirements-windows.txt
.\scripts\build_windows.ps1
.\scripts\test_windows_exe.ps1 -Path build\windows\Password-Security-Checker.exe
```

The build script writes a SHA-256 file and checks that Authenticode reports `NotSigned`. The test opens the EXE and checks its icon, protected field, and score for a synthetic Persian sample. It needs a Windows desktop session.

Use the [v1.0.0 release](https://github.com/Ilia-Shakeri/Password-Security-Checker/releases/tag/v1.0.0) for the published build. The matching repo copy and checksum live in [`release/`](../release). The ignored `build/` directory holds local build outputs and can be cleared after verification.

## Runtime sources and licenses

The app uses the MIT license. The EXE includes the unmodified LGPLv3 Qt Base, PySide6 Essentials, and Shiboken libraries. The project hosts their matching source archives.

The EXE and these archives use Git LFS. If your clone contains pointer files, install Git LFS and run `git lfs pull` to fetch the actual files.

| Source archive | SHA-256 |
| --- | --- |
| [Qt Base 6.12.1](sources/qtbase-everywhere-src-6.12.1.tar.xz) | `cd837bb9fd631e20439a04eaa0c2f252f19ad92fdf5adf10229d0fbc2fab2d53` |
| [PySide6 and Shiboken 6.12.1](sources/pyside-setup-everywhere-src-6.12.1.tar.xz) | `0aa1cc6fccad1a3d326c01a793597d2c7cc9c81a9da2c2dd37e5d0bab04f2300` |

To use modified libraries, build compatible Qt for Python wheels from the [Qt build guide](https://doc.qt.io/qtforpython-6/gettingstarted/build_from_source.html) and the source archives above. Replace the `PySide6-Essentials` and `shiboken6` wheels in `.venv` with your builds, then rerun `scripts/build_windows.ps1` to combine them with the app. You can also run the Python launcher directly with those wheels.

The [license texts](licenses) cover the bundled Qt libraries, Python, OpenSSL, zxcvbn, and the PyInstaller bootloader. They accompany the EXE's embedded files. [Qt licensing guidance](https://www.qt.io/development/open-source-lgpl-obligations)
