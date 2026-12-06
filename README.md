# Password Security Checker

Check how easy a password may be to guess, or generate a new one. The Tkinter app works offline after setup.

## Run

Install Python with Tkinter. Run `python -m tkinter` to check that Tk opens a window. On Linux, install the Tk package for your Python interpreter if that check fails.

```sh
git clone https://github.com/Ilia-Shakeri/Password-Security-Checker.git
cd Password-Security-Checker
python -m pip install --require-hashes -r requirements.txt
python -m password_security_checker
```

The original `python "Password Security Checker.py"` command also works.

## Check and generate

- **Check** estimates how easy the text may be to guess. The local [zxcvbn meter](https://github.com/dwolfhub/zxcvbn-python) checks common patterns and scores up to 72 characters, including spaces and Unicode.
- **Suggest Password** makes a 20-character password from the system's secure random source. Each suggestion includes lowercase and uppercase letters, digits and symbols.
- **Copy to Clipboard** puts the entry text on the system clipboard.

The meter uses a dictionary focused on English. It can miss local words, personal details and other patterns. The app uses a built-in dictionary and pattern checks. It makes no breach lookup and does not save passwords.

## Test

```sh
python -m unittest discover -s tests -v
```

[Upgrade roadmap and test log](docs/ROADMAP.md) · [MIT license](LICENSE)
