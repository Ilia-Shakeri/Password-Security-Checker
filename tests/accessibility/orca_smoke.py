"""Check the app with real Orca speech output in a private X11 session."""

import os
import runpy
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
WEAK = "password123!"
SUGGESTION = "aZ0!-OnlyTest-00012$"


@contextmanager
def launch(*command, log):
    process = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=log)
    try:
        yield process
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=3)


def run(*command):
    return subprocess.run(command, check=True, capture_output=True, text=True, timeout=15).stdout


def speech(log):
    if not log.exists():
        return []
    return [line.partition("SPEECH OUTPUT:")[2] for line in log.read_text(errors="replace").splitlines()
            if "SPEECH OUTPUT:" in line]


def wait_until(condition, failure, timeout=8):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.1)
    raise RuntimeError(failure)


def check_speech(log, label, phrase, action=None):
    start = len(speech(log)) if action else 0
    if action:
        action()
    wait_until(lambda: any(phrase.casefold() in line.casefold() for line in speech(log)[start:]),
               f"Orca missed {label}.", timeout=12)
    print(f"PASS {label}", flush=True)


def keys(*strokes):
    run("xdotool", "key", "--clearmodifiers", "--delay", "130", *strokes)


def activate_app():
    ids = run("xdotool", "search", "--sync", "--onlyvisible", "--name", "^Password Security Checker$").splitlines()
    run("xdotool", "windowactivate", "--sync", ids[0])


def drive_app(log):
    check_speech(log, "protected password field", "password text", activate_app)
    check_speech(log, "empty input help", "Enter or suggest a password", lambda: keys("Return"))
    run("xdotool", "type", "--clearmodifiers", WEAK)
    check_speech(log, "weak strength estimate", "strength estimate. weak", lambda: keys("Return"))
    check_speech(log, "show control and hidden state", "Show password check box not checked", lambda: keys("Tab"))
    check_speech(log, "check control", "Check push button", lambda: keys("Tab"))
    check_speech(log, "suggest control", "Suggest Password push button", lambda: keys("Tab"))
    check_speech(log, "generated password feedback", "New password ready", lambda: keys("space"))
    check_speech(log, "copy control", "Copy password push button", lambda: keys("Tab"))
    check_speech(log, "copy confirmation", "Password copied to the system clipboard", lambda: keys("space"))
    if run("xclip", "-selection", "clipboard", "-out") != SUGGESTION:
        raise RuntimeError("Keyboard Copy changed the synthetic password.")
    check_speech(log, "clear control", "Clear password push button", lambda: keys("Tab"))
    check_speech(log, "clear confirmation", "Password cleared", lambda: keys("space"))
    if any("onlytest" in line.casefold() or WEAK in line.casefold() for line in speech(log)):
        raise RuntimeError("Orca spoke a masked sample value.")
    print("PASS masked values stayed private", flush=True)


def smoke():
    with tempfile.TemporaryDirectory(prefix="checker-orca-") as folder:
        work = Path(folder)
        for name in ("CONFIG", "CACHE", "DATA", "RUNTIME"):
            path = work / name.lower()
            path.mkdir(mode=0o700)
            os.environ[f"XDG_{name}_HOME" if name != "RUNTIME" else "XDG_RUNTIME_DIR"] = str(path)
        os.environ["LC_ALL"] = "C.UTF-8"
        os.environ["QT_QPA_PLATFORM"] = "xcb"
        os.environ["QT_LINUX_ACCESSIBILITY_ALWAYS_ON"] = "1"
        profile = work / "data" / "orca"
        profile.mkdir()
        (profile / "orca-customizations.py").write_text(
            "from orca import debug\nif debug.debugFile is not None:\n"
            "    debug.debugFile.reconfigure(line_buffering=True)\n", encoding="utf-8",
        )
        socket = work / "runtime" / "speech.sock"
        os.environ["SPEECHD_ADDRESS"] = f"unix_socket:{socket}"
        config = work / "speech-config"
        config.mkdir()
        (config / "speechd.conf").write_text(
            'AddModule "dummy" "sd_dummy" ""\nDefaultModule dummy\nAudioOutputMethod "alsa"\n'
            'AudioALSADevice "null"\n', encoding="utf-8",
        )
        speech_log = work / "speech.log"
        service_log = work / "services.log"
        for name in ("IsEnabled", "ScreenReaderEnabled"):
            run("dbus-send", "--session", "--print-reply", "--dest=org.a11y.Bus", "/org/a11y/bus",
                "org.freedesktop.DBus.Properties.Set", "string:org.a11y.Status", f"string:{name}", "variant:boolean:true")
        try:
            with (
                service_log.open("w", encoding="utf-8") as services,
                launch("openbox", log=services),
                launch("speech-dispatcher", "--run-single", "--config-dir", str(config), "--socket-path", str(socket),
                       "--pid-file", str(work / "runtime" / "speech.pid"), log=services),
            ):
                wait_until(socket.is_socket, "Speech Dispatcher did not start.")
                with launch("orca", "--enable=speech", f"--debug-file={speech_log}", log=services):
                    check_speech(speech_log, "real Orca startup", "Screen reader on")
                    with launch(sys.executable, "-B", __file__, "--fixture", log=services):
                        drive_app(speech_log)
        except (RuntimeError, subprocess.SubprocessError):
            print(service_log.read_text(errors="replace")[-3000:], file=sys.stderr)
            print("\n".join(line for line in speech(speech_log)[-25:]
                            if "onlytest" not in line.casefold() and WEAK not in line.casefold()), file=sys.stderr)
            raise


if __name__ == "__main__":
    if "--fixture" in sys.argv:
        sys.path.insert(0, str(ROOT))
        with patch("password_security_checker.app.generate_password", return_value=SUGGESTION):
            runpy.run_module("password_security_checker", run_name="__main__", alter_sys=True)
    elif "--session" in sys.argv:
        smoke()
    else:
        os.execvp("dbus-run-session", ["dbus-run-session", "--", "xvfb-run", "-a", sys.executable, "-B",
                                      __file__, "--session"])
