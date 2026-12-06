"""Check the pinned CPython runtime and inspect a frozen Windows build."""

import argparse
import platform
import sys
from pathlib import Path, PureWindowsPath

from PyInstaller.archive.readers import CArchiveReader

PYTHON_PIN = Path(__file__).resolve().parents[1] / "packaging" / "windows-python-version.txt"


def verify_runtime(executable: Path | None):
    expected = PYTHON_PIN.read_text(encoding="utf-8").strip()
    actual = platform.python_version()
    if actual != expected:
        raise SystemExit(f"Expected CPython {expected}, found {actual}.")

    if executable is not None:
        archive = CArchiveReader(str(executable))
        python_dll = f"python{sys.version_info.major}{sys.version_info.minor}.dll"
        reference = Path(sys.base_prefix) / python_dll
        if python_dll not in archive.toc or archive.extract(python_dll) != reference.read_bytes():
            raise SystemExit(f"The EXE does not contain the expected {python_dll}.")
        for name in archive.toc:
            if PureWindowsPath(name).name.lower().startswith(("libssl", "libcrypto", "_ssl.", "_hashlib.")):
                raise SystemExit(f"The offline EXE contains an unused OpenSSL dependency: {name}.")
        print(f"PASS bundled CPython {actual} and no OpenSSL binaries")
    else:
        print(f"PASS CPython {actual}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path, nargs="?")
    verify_runtime(parser.parse_args().executable)
