from pathlib import Path, PurePosixPath
import sys

root = Path(SPECPATH).resolve().parent
analysis = Analysis(
    [str(root / "Password Security Checker.py")],
    pathex=[str(root)],
    datas=[
        (str(root / "docs/assets/logo.png"), "docs/assets"),
        (str(root / "LICENSE"), "licenses"),
        *((str(path), "licenses") for path in sorted((root / "packaging/licenses").glob("*.txt"))
          if path.name != "OpenSSL.txt"),
    ],
    excludes=["tkinter", "ssl", "_ssl", "_hashlib"],
)

qt_modules = {"qt6core.dll", "qt6gui.dll", "qt6widgets.dll", "qt6network.dll", "qt6opengl.dll"}
qt_plugins = {"qwindows.dll", "qmodernwindowsstyle.dll"}
system_libraries = {"icu.dll", "icuin.dll", "icuuc.dll", "ucrtbase.dll"}
unused_libraries = {"opengl32sw.dll"}
python_roots = {Path(sys.prefix).resolve(), Path(sys.base_prefix).resolve()}


def desktop_binary(entry):
    path = PurePosixPath(entry[0].replace("\\", "/").lower())
    if path.name.startswith("qt6") and path.suffix == ".dll":
        return path.name in qt_modules
    if "pyside6" in path.parts and "plugins" in path.parts:
        return path.name in qt_plugins
    return path.name not in system_libraries | unused_libraries and not path.name.startswith(
        ("api-ms-win-", "libcrypto", "libssl")
    )


analysis.binaries = [entry for entry in analysis.binaries if desktop_binary(entry)]
for name, source, _kind in analysis.binaries:
    if not any(Path(source).resolve().is_relative_to(directory) for directory in python_roots):
        raise RuntimeError(f"Unexpected binary outside the Python environment: {name}")
analysis.datas = [entry for entry in analysis.datas if not entry[0].lower().endswith(".qm")]

exe = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    analysis.binaries,
    analysis.datas,
    [],
    name="Password-Security-Checker",
    console=False,
    upx=False,
    icon=str(root / "docs/assets/favicon.ico"),
)
