"""Start the desktop app with setup errors printed to the terminal."""


def main():
    try:
        from .app import main as run_desktop
    except ModuleNotFoundError as exc:
        if exc.name == "zxcvbn":
            raise SystemExit(
                "Run the install command with your project Python.\n"
                "python -m pip install --require-hashes -r requirements.txt"
            ) from None
        if exc.name in {"tkinter", "_tkinter"}:
            raise SystemExit("Tkinter is missing. Install it for your Python interpreter and try python -m tkinter.") from None
        raise
    run_desktop()
