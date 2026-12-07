# Upgrade roadmap

<img src="assets/logo.png" width="48" height="48" alt="Password Security Checker mark">

Each step runs its checks, updates this log and the user docs, then gets its own commit and push. Compare the remote branch with the local commit before starting the next step.

| Step | Work | Pass when |
| --- | --- | --- |
| 0. Baseline | Read all tracked files and exercise the old Tkinter app. | The app starts, the main defects are reproduced, and this roadmap is linked from the README. |
| 1. Password logic | Use a local pattern-based estimator and the operating system's secure random source. Keep both separate from Tkinter. | Tests cover common passwords, repeats, sequences, Unicode, spaces, input limits, and generated characters. Both entry points start and show a result. |
| 2. Desktop flow | Fix result state, keyboard use, masking, and clipboard actions. Keep the original launcher. | Real Tk tests cover check, edit, suggest, show, hide, copy, paste, and clipboard errors. |
| 3. Test gates and docs | Add Windows, macOS, and Linux checks. Verify setup from a clean checkout and update the README. | Core tests run across supported Python versions, Tk tests run with displays on Windows and Linux, and GitHub Actions results match the pushed revision. |
| 4. Review and fix | Review all files, then stress the password and UI edge cases. | Record the score on both scales. For a score below 9/10 or at or below 95/100, list each gap, fix it, retest, update this log, commit, push, and reassess. |

## Baseline

Windows, Python 3.14.5, Tk 8.6.15. The old script compiled and opened a real Tk window on commit `4bb2fe6`.

- [Password check]: Rated `Aa1!1111` strong. Repeats boosted the score.
- [Password check]: Rejected a passphrase with spaces. Useful input got no score.
- [Password suggestion]: Used `random.choice` and could omit a character class. Its own checker could reject the result.
- [Desktop]: Kept old results after input changes and allowed the result field to be edited. The shown score could mislead.
- [Clipboard]: Copied empty input and made a blanket claim about persistence. The system can behave differently.
- [README]: Used the wrong script name and told users to install Tk via pip. Setup failed as written.
- [Tests]: Had no test suite or CI. Regressions had no gate.

## Step 1. Password logic

Nine core tests passed on Python 3.14.5. Both launch commands showed a real Tk window, rated a known weak sample, and filled the entry with a 20-character suggestion. `pip check` passed after installing the wheel pinned to the [published SHA-256](https://pypi.org/project/zxcvbn/4.5.0/#files).

Inputs under 15 characters can score up to Fair. The 72-character limit follows the [meter's documented bound](https://github.com/dwolfhub/zxcvbn-python#usage). Longer inputs get a message and no estimate. The generator draws a whole candidate with `secrets.choice` and retries when a character group is missing.

## Step 2. Desktop flow

All 19 tests passed on Windows and Tk 8.6.15. The desktop tests opened real Tk windows and exercised both launchers, the focus order, Enter and Escape, input edits, Show and Hide, Clear, native paste, and copy failures. Clipboard tests at this step used sample data and a test clipboard source to preserve the desktop clipboard. The native theme supplies font, color, and focus styles, and the estimate uses text labels.

## Step 3. Test gates and docs

A fresh Windows source copy and virtual environment passed the documented install, `pip check`, and 19 tests. The system clipboard test was reserved for the isolated runners. Local compilation also passed. The GitHub Actions matrix covers Python 3.11 through 3.14 on Linux, Windows, and macOS. It requires Tk, runs the native clipboard test, and compiles both launchers. Each action is pinned to its release commit.

All five jobs passed at `d3eab1f`. [Hosted checks](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/runs/47631748467)

## Step 4. Review and fix

First pass scored **89/100 (8.9/10)**.

- [Password check]: Invisible marks and look-alike forms inflated some scores. Weak text could look strong.
- [Password check]: One stress sample took 2.4 seconds on the main thread. The form could freeze.
- [Clipboard]: Control characters could reach the clipboard. Other apps could read a changed value.
- [Desktop layout]: Long advice could overflow the minimum window size. Part of the text was hidden.
- [Launcher]: Missing setup could cause a traceback. The user got no setup steps.

The meter compares the original and normalized forms and uses the lower estimate. Checks run off the window thread and discard old results when the input changes. Copy checks the original text before writing to the clipboard. The window fits longer feedback, and both entry points give setup help.

The Windows suite passed 27 tests and reserved the system clipboard test for isolated runners. Local checks also covered 305 stress inputs, 1,000 suggestions, and closing the real Tk window while the slow sample was still running. OSV returned zero indexed advisories for the pinned meter version during the review.

The first review run scored **94/100 (9.4/10)** with four jobs passing and the Python 3.11 X11 job failing. The Linux step now puts test failure details in the check results and still exits with an error. [First review run](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/runs/47632300436)

- [X11 clipboard]: Tk handled a synthetic NUL value differently on Python 3.11. Invalid text could reach the widget before the check.

Clipboard paste now checks text before it touches the field or replaces selected text. The test covers NUL and line breaks at that boundary. The Copy guard still checks the field before writing to the clipboard. The Windows suite passed 28 tests and reserved the cross-process clipboard test for isolated runners. [Run with the failure detail](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/runs/47632656127/job/146028514517)

All five hosted jobs passed all 29 tests at `a2fa307`, including the new paste test and cross-process clipboard test. [Passing review run](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/runs/47632857087)

The final review scored **97/100 (9.7/10)**. The breakdown is 28/30 for password behavior and privacy, 24/25 for desktop behavior, 30/30 for verification, and 15/15 for docs and maintainability.

- [Password meter]: The dictionary focuses on English. Weak words from other languages can get a high score.
- [Desktop]: Screen-reader behavior still needs a live check. Spoken feedback is unverified.

## Follow-up checkpoints

| Step | Work | Pass when |
| --- | --- | --- |
| 5. Language coverage | Extend offline word checks, starting with Persian. | Common words, names, joined phrases, local digits, and spelling variants score low. Uncommon passphrases still score high. |
| 6. Screen reader | Expose the input, controls, result and status as accessible widgets. | A real reader speaks the keyboard flow, validation and strength, while the masked sample stays private. |
| 7. Mark and docs | Add one mark to the app, docs and docs favicon. | The app loads its icon and the docs favicon opens from the docs page. |
| 8. Windows EXE | Build and verify an unsigned Windows x64 EXE. | A fresh launch works, the EXE icon is present, the hash matches, and Authenticode reports `NotSigned`. |

### Step 5. Language coverage

The meter adds 583 curated words, names, and phrases across 13 languages in addition to its English dictionaries. Its comparison folds common Persian and Arabic letter variants, decimal digits, half-spaces, and Arabic vowel marks. A string made solely from these common words and a few digits or separators scores at most Fair. Copy keeps the entered spelling. These lists have limited coverage and are maintained with the app.

The Windows suite passed 31 tests. The cross-process clipboard test remains reserved for isolated runners. New tests cover all 13 added languages, common word chains, and stronger Persian and mixed-script phrases.

### Step 6. Screen reader

Qt 6.12.1 supplies the named, protected password field and standard keyboard controls. The app sends assistive-technology announcements for validation, estimates, and action feedback. Both launchers use the same desktop across Linux, Windows, and macOS.

The [Orca speech test](../tests/accessibility/orca_smoke.py) passed 13 checks in an isolated Ubuntu 24.04 X11 session. It drove the app by keyboard, read Orca's actual speech output, and verified clipboard copy from another process. Neither masked sample appeared in that speech. All 32 desktop and core tests passed in a separate X11 session. The Windows suite passed 31 locally and reserved the cross-process clipboard case for isolated runners.

- [Hosted Linux]: The Qt library needed EGL on the clean runner. Tests stopped at import.
- [Hosted macOS]: The first Qt job failed. Its public check lacked the test trace.

The workflow installs the missing Linux runtime and reports test failure details on every platform. [First Qt workflow](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/runs/47634355425)

### Step 7. Mark and docs

The check mark and three password dots share one source drawing. The app loads the PNG as its window icon. The README, roadmap, and docs page use the same image. The docs page links the ICO as its favicon. A local browser rendered the docs page, and Qt decoded all seven ICO sizes from 16 to 256 pixels. The Windows suite passed 32 tests and reserved the cross-process clipboard case for isolated runners.

- [Hosted Linux]: The clean runner found Qt's XCB plugin but could not load it. The desktop tests could not open a window.

The workflow and source setup now include the XCB libraries linked by the working Orca image. The macOS and Windows jobs passed in the same run that showed the Linux issue. [Hosted run](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/runs/47634730691)

- [macOS mask]: Escape depended on the window shortcut being active. The field could stay visible.

The password field now handles Escape directly as well as through the window shortcut. Both Linux and both Windows jobs passed in the run that showed this Mac issue. [Hosted run](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/runs/47635083725)

The next hosted run passed on Windows, macOS, and Linux at `0ce8d03`. Orca also passed all 13 speech checks again after the Escape fix. [Passing hosted run](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/runs/47635442369)

### Step 8. Windows EXE

- [Windows build]: The first bundle picked up host libraries. It could not start.

The build now limits DLLs to the Python and Qt environments and uses Windows' own ICU runtime. The Windows 11 x64 smoke test opened the final EXE with a clean path. It read the protected field via Windows UI Automation and confirmed the expected Persian score. The EXE contains all seven icon sizes and the exact app logo. Authenticode reported `NotSigned`. [EXE hash](../release/Password-Security-Checker.exe.sha256) · [Build and dependency sources](../packaging/README.md)

The repo stores the EXE and the two runtime source archives through Git LFS. Their SHA-256 values match the tested EXE and the upstream archives.

Follow-up review scored **98/100 (9.8/10)**. The extra dictionaries cover common words in the listed languages. Orca speech was tested on Ubuntu X11, and Windows UI Automation checked the packaged app.

### Step 9. Desktop and README polish

Light and dark palettes give the five strength levels distinct colors, labels, and emoji. The meter updates with the current result. The action buttons have drawn icons and keep their text and spoken names. The README now leads with the EXE download, checksum, and an app preview.

- [Status text]: The first pass clipped the emoji. The label needed more height.
- [Controls]: The light and dark borders fell short in the first two passes. The hover fill made the dark border faint.

The final palette checks measured at least 5.83:1 for text and 3.05:1 for the tested control borders. Windows previews showed the full text and emoji in both themes. Orca passed all 13 speech checks, and all 34 tests passed in the isolated Linux session with the system clipboard enabled. Windows passed 33 locally and reserved the clipboard case for an isolated runner.

The rebuilt Windows x64 file opened on Windows 11. The native test checked its icon, masked field, Persian result, and checksum, and Authenticode reported `NotSigned`. The review rose from 8.8 to 8.9 to **9.8/10 (98/100)**.

### Step 10. Repository cleanup and release check

Removed 557 generated files totaling 173.3 MiB. These were local builds, test downloads, interpreter caches, and temporary browser files. The virtual environment remains available for development. The EXE, SHA-256 file, and runtime source archives match their existing Git entries.

The README and docs page point to the same [v1.0.0 release](https://github.com/Ilia-Shakeri/Password-Security-Checker/releases/tag/v1.0.0) assets. The public EXE matched the repo copy and checksum, reported `NotSigned`, and opened in the Windows smoke test. A fresh Windows build, the 34 Linux tests with the system clipboard, the 13 Orca speech checks, and exact logo and favicon regeneration also passed.

Cleanup review scored **98/100 (9.8/10)**.

## Final review fixes

The next review scored **92/100**. Each fix has its own test, docs, and pushed commit.

| Step | Fix | Check |
| --- | --- | --- |
| 11 | Keep revealed passwords out of the X11 selection. | Reveal, try keyboard and mouse selection, then hide and clear in a private X11 session. |
| 12 | Flag simple Persian keyboard patterns. | Test weak patterns and strong Persian phrases. |
| 13 | Reject pastes that would cut text. | Test selection replacement and Unicode at the field limit. |
| 14 | Update the bundled Windows runtime. | Check the runtime in the EXE, run the Windows smoke test, and verify the checksum. |
| 15 | Test the Windows package in CI. | Wait for the build and smoke test to pass on GitHub. |
| 16 | Publish and review the new release. | Verify the public downloads, test the published EXE, and score the result. |

### Step 11. X11 clipboard

On displays with a primary selection, Show uses a read-only preview. The editable field stays masked. Keyboard and mouse actions leave the prior selection in place, including after Hide and Clear. The new test reproduced the leak before the change. All 35 tests and 13 Orca speech checks passed in a private X11 session. Windows passed 33 tests and skipped the two clipboard cases that need a private test session or a display with a primary selection.

### Step 12. Persian keyboard patterns

The meter maps the standard Persian letter keys onto the same physical QWERTY positions and checks for runs of adjacent keys. It caps simple runs with short number or symbol additions at Fair and gives advice for the pattern. The original text still goes to Copy. All 36 tests passed on private X11. Windows passed 34 and skipped the two platform or clipboard cases. The new cases cover rows in both directions, diagonal walks, local digits, half-spaces, and strong phrases that contain a short walk. [Layout source](https://sources.debian.org/src/xkeyboard-config/2.26-2/symbols/ir)

### Step 13. Paste limits

Paste checks the field's UTF-16 limit before changing the text. The review found that the X11 middle-click release could also bypass the app's checks, so it now uses the same paste handler once. The new tests cover an exact fit, an overflow with a selected range, and middle-click paste. All 38 tests and 13 Orca speech checks passed in private X11. Windows passed 35 tests and skipped the three platform or clipboard cases.

### Step 14. Windows runtime

The build pins CPython 3.14.10 and checks the DLL inside the EXE against the official build runtime. The offline EXE no longer bundles the OpenSSL DLLs and optional Python bindings. The guard rejected both the old interpreter and the v1.0.0 binary. The new unsigned candidate passed the runtime and SHA-256 checks, launched on Windows 11, and passed the desktop smoke test. [Windows build guide](../packaging/README.md)

### Step 15. Windows package gate

GitHub Actions now builds the unsigned x64 EXE from the pinned runtime and opens it with Windows UI Automation. On a release tag, the same job also checks the exact tracked EXE and SHA-256 pair. The updated smoke test passed locally, including the Persian keyboard rating and advice, and the workflow passed actionlint.

### Step 16. Release and final review

All six hosted jobs passed on the v1.0.1 tag. The Windows job built a fresh package, then checked and opened the exact tagged EXE. All 38 tests and 13 real Orca speech checks also passed in private X11. [Tagged checks](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/runs/47653564657)

The public v1.0.1 downloads and the latest-release links in the README and docs page returned the same files as the tag. The downloaded EXE matched SHA-256 `bd96c4ad72698a6a3fac29078741a860639d715e9345453c2074e2fca22c8783`, opened on Windows 11, and reported `NotSigned`. [Published release](https://github.com/Ilia-Shakeri/Password-Security-Checker/releases/tag/v1.0.1)

Final review scored **97/100 (9.7/10)**. The meter still relies on known patterns, and spoken screen-reader coverage is limited to the real Orca check on X11. Windows coverage includes the native accessibility API.

| Area | Score |
| --- | --- |
| Password behavior and privacy | 29/30 |
| Desktop behavior | 24/25 |
| Regression tests and CI | 29/30 |
| Docs and maintainability | 15/15 |

### Step 17. Eye button and live screen readers

The eye sits inside the password field. It has no visible text and keeps the spoken name “Show password.” The crossed-out eye, tooltip, and checked state mark the visible preview. Tab and Space operate the button. Escape closes the preview. The README screenshot comes from the current Windows Qt app with a masked test password.

During a reveal test, NVDA spoke the test value in an announcement that still identified the field as protected. The edit now stays masked throughout reveal. A separate, read-only preview shows the value and clears it when the eye is toggled off. Two final NVDA 2026.3.2 runs on Windows 11 spoke the protected field, both eye states, and the strength result without speaking the test value.

VoiceOver on macOS 15.8.2 spoke the secure field, the eye label and both states, the Check button, and the strength result. Escape closed the preview. The macOS keyboard tests set Qt focus before sending synthetic keys so they can run without taking over the host desktop. Orca passed 13 speech checks and all 39 tests passed in the isolated Ubuntu X11 session. The rebuilt local unsigned EXE passed the Windows smoke test, including the preview and protected edit. [macOS test and VoiceOver run](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/runs/47657594951)

The final review scored **98/100**. The meter's pattern coverage is limited and the live speech tests run outside the regular CI matrix.

### Step 18. v1.0.2 Windows release

The unsigned v1.0.2 EXE ships the eye button and the protected edit with a separate preview. The Windows smoke test waits for the accessibility provider before it drives the app. All six tagged jobs passed, including the check of the exact EXE and checksum from the tag. [Tagged checks](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/runs/47764326279)

Both versioned README links returned files that matched the tag. The downloaded EXE reported `NotSigned`, matched SHA-256 `5185899ae049d0ac95e1edaef5f97a7d9c5be3506b5423749ffc68d9795c6323`, and passed the Windows 11 launch, eye preview, protected field, and Persian keyboard pattern checks. [Published release](https://github.com/Ilia-Shakeri/Password-Security-Checker/releases/tag/v1.0.2)

### Steps 19–22. v1.0.3 fixes and release

| Step | Fix | Check before the push |
| --- | --- | --- |
| 19 | Keep dates and simple digit runs from hiding weak patterns. | Reproduce the high rating, then test dates, long runs, and unrelated digits. |
| 20 | Keep the full reveal line visible when the scroll bar appears. | Check 72-character input in a narrow X11 window. |
| 21 | Wait for a usable window in the Windows smoke test. | Reproduce the missing process ID and retry within the startup deadline. |
| 22 | Publish the unsigned Windows release. | Test the exact tagged pair, then download and run the public EXE. |

#### Step 19. Dates and simple digit runs

Dates, repeated digits, and ascending or descending digit runs now count as simple additions to a Persian keyboard walk or a chain of common words. The new cases failed before the fix. Unrelated digits and uncommon phrases still go through the normal estimator. All 41 tests passed in private X11. Windows passed 38 and skipped three display or clipboard cases.

A release review found dates with one-digit months or days could still receive a high rating. The follow-up covers those forms with compact dates and simple digit runs. Both new cases failed before the fix. The retest passed all 42 X11 tests and 39 local Windows tests, with three platform or clipboard skips.

#### Step 20. Long reveal preview

The reveal preview leaves space for the full text line and the horizontal scroll bar. In the 72-character X11 test, the old preview left 22 pixels for a line that needed 34. The fixed preview fits the full line. All 42 tests and 13 real Orca checks passed in private X11. Windows passed 39 tests and skipped three display or clipboard cases.

#### Step 21. Windows smoke test startup

The smoke test waits for a window owned by the app and for the password, eye, and Check controls to be ready. A synthetic empty process ID reproduced the old failure. The new test continued past an empty ID and an unrelated ID, then passed on the fresh unsigned EXE. Two ordinary launches also passed, including the protected preview and the Fair rating for the Persian row plus a date.

#### Step 22. v1.0.3 release and review

All six GitHub jobs passed on the v1.0.3 tag, including the check of the exact EXE and checksum. Both public README links returned the tagged files. The download reported `NotSigned`, matched SHA-256 `9eaaa4145273f629988363e6183ca0c167adfb2353b6769c0f78fc612bd8828c`, and passed the Windows launch, protected preview, and both Persian date checks. All 42 tests and 13 real Orca checks also passed in private X11. [Tagged checks](https://github.com/Ilia-Shakeri/Password-Security-Checker/actions/runs/47769075459) · [Published release](https://github.com/Ilia-Shakeri/Password-Security-Checker/releases/tag/v1.0.3)

Final review scored **98/100 (9.8/10)**. The meter's coverage is limited to known patterns. Real speech checks run outside the regular CI matrix.

| Area | Score |
| --- | --- |
| Password behavior and privacy | 29/30 |
| Desktop behavior | 25/25 |
| Regression tests and CI | 29/30 |
| Docs and maintainability | 15/15 |

## Review rubric

| Area | Points | Evidence |
| --- | ---: | --- |
| Password behavior and privacy | 30 | Pattern checks, secure generation, bounded inputs, disclosed limits, and local use |
| Desktop behavior | 25 | Native desktop tests for keyboard, focus, masking, and clipboard behavior, plus Orca speech checks |
| Regression tests and CI | 30 | Boundary tests, clean install checks and passing jobs on the pushed revision |
| Docs and maintainability | 15 | Clear launch paths, focused modules, accurate docs and verified checkpoints |

The score measures the app and its verified checks. The password meter gives an estimate. See [NIST password strength guidance](https://pages.nist.gov/800-63-4/sp800-63b/passwords/).
