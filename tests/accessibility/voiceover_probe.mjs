import assert from "node:assert/strict";
import { spawn, execFileSync } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";
import { voiceOver } from "@guidepup/guidepup";

const fixture = "demo-pass-only";
let app;
let appOutput = "";
let lastRead = [];

async function waitFor(label, check, milliseconds = 9000) {
  const deadline = Date.now() + milliseconds;
  do {
    if (await check()) return;
    await delay(250);
  } while (Date.now() < deadline);
  throw new Error(`${label} timed out. Speech: ${JSON.stringify(lastRead)}. App: ${appOutput}`);
}

async function speech(label, pattern, action) {
  lastRead = [];
  await voiceOver.clearSpokenPhraseLog();
  if (action) await action();
  await waitFor(label, async () => {
    const latest = await voiceOver.lastSpokenPhrase();
    const log = await voiceOver.spokenPhraseLog();
    lastRead = (Array.isArray(log) ? log : []).concat(latest ?? []).filter(Boolean);
    return lastRead.some((phrase) => pattern.test(phrase));
  });
  assert.equal(lastRead.some((phrase) => phrase.toLowerCase().includes(fixture)), false);
  console.log(`PASS VoiceOver ${label}: ${lastRead.filter((phrase) => pattern.test(phrase)).at(-1)}`);
}

try {
  await voiceOver.start();
  app = spawn("python", ["-u", "-c", `
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from password_security_checker.app import PasswordSecurityChecker
app = QApplication([])
app.setApplicationName("Password Security Checker")
window = PasswordSecurityChecker()
window.input_area.setText("${fixture}")
window.show_password.toggled.connect(lambda visible: print("VISIBLE", visible, flush=True))
app.focusChanged.connect(lambda before, current: print("FOCUS", current.objectName() if current else "", flush=True))
window.show()
window.raise_()
window.activateWindow()
window.input_area.setFocus()
QTimer.singleShot(250, lambda: print("READY", flush=True))
app.exec()
`], { stdio: ["ignore", "pipe", "inherit"] });
  app.stdout.on("data", (chunk) => { appOutput += chunk; });
  await waitFor("Qt startup", () => appOutput.includes("READY"));

  await speech("protected field", /secure (text|edit)|password (text|edit|field)/i, async () => {
    execFileSync("osascript", ["-e", `tell application "System Events" to set frontmost of first process whose unix id is ${app.pid} to true`], { timeout: 7000 });
    await voiceOver.perform(voiceOver.commanderCommands.DESCRIBE_ITEM_WITH_KEYBOARD_FOCUS);
  });
  await speech("eye button label", /show password/i, () => voiceOver.press("Tab"));
  await voiceOver.press("Space");
  await waitFor("button action", () => appOutput.includes("VISIBLE True"));
  await voiceOver.press("Escape");
  await waitFor("escape remasking", () => appOutput.includes("VISIBLE False"));
  console.log("PASS VoiceOver eye activation and Escape remasking");
  await speech("Check button", /check.*button|button.*check/i, () => voiceOver.press("Tab"));
  await speech("strength feedback", /strength estimate|very weak|weak|fair|strong/i, () => voiceOver.press("Space"));
} finally {
  if (app) app.kill();
  await voiceOver.stop();
}
