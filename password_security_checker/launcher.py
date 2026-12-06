"""Start the desktop app with setup errors printed to the terminal."""


def main():
    try:
        from .app import main as run_desktop
    except ModuleNotFoundError as exc:
        if exc.name in {"zxcvbn", "PySide6", "shiboken6"}:
            raise SystemExit(
                "Run the install command with your project Python.\n"
                "python -m pip install --require-hashes -r requirements.txt"
            ) from None
        raise
    return run_desktop()
