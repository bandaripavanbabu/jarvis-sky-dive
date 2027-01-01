"""Local jarvis sky dive console. No screen capture, remote model or implicit launches."""
import argparse
import asyncio
from contextlib import aclosing
import os
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlsplit
import webbrowser

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from freefall import jarvis_v2 as router
from freefall.open_links import link_error
from freefall.visuals import display, viewer_url

WIN_APPS = {"Calculator": "System32/calc.exe", "Notepad": "System32/notepad.exe",
            "Paint": "System32/mspaint.exe", "File Explorer": "explorer.exe"}
END = {"exit", "quit", "stop", "adios jarvis", "bye my man", "see you later"}
SYNTH = """$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
$voice=New-Object System.Speech.Synthesis.SpeechSynthesizer
try { $voice.Speak([Console]::In.ReadToEnd()) } finally { $voice.Dispose() }"""


def launch_args(name, platform):
    if platform == "win32" and name in WIN_APPS:
        return [str(Path(os.environ["SystemRoot"]) / WIN_APPS[name])]
    if platform == "darwin" and name in router._APPS.values() and name not in {"Notepad", "Paint", "File Explorer"}:
        return ["/usr/bin/open", "-a", name]
    return None


def web_target(name):
    if not name.startswith("https://") or link_error(name):
        return False
    return urlsplit(name).netloc in {host for host, _ in router._SITES.values()}


def speak(text):
    if sys.platform == "win32":
        shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
        args = [str(shell), "-NoProfile", "-NonInteractive", "-Command", SYNTH]
    elif sys.platform == "darwin":
        args = ["/usr/bin/say"]
    else:
        return
    try:
        subprocess.run(args, input=text, text=True, timeout=30, check=True)
    except (OSError, subprocess.SubprocessError):
        print("System speech unavailable. The reply is printed above.")


def respond(text, *, allow_open=False, audio=False):
    if event := display(text):
        if event["view"] in ("globe", "inspect"):
            print(event["reply"])
            if audio:
                speak(event["reply"])
            if not allow_open:
                print("Preview only. Use --allow-open to open the local Atlas viewer.")
                return True
            if not sys.stdin.isatty() or input("Open Atlas in your browser? Type yes to confirm: ").strip().lower() != "yes":
                print("Cancelled.")
                return False
            try:
                return webbrowser.open(viewer_url(event))
            except (OSError, webbrowser.Error):
                print("Could not launch the local viewer.")
                return False
        print("Use the native Mac agent or the controls inside Atlas for this command.")
        return False
    batch = router.route(text, facts=False)
    if batch is None:
        print("No local match. Try 'what time is it', '12 times 24' or 'open Calculator'.")
        return False
    targets = [p.text for p in batch.parts if p.kind == "open"]
    if any(not web_target(t) and not launch_args(t, sys.platform) for t in targets):
        print("This app isn't supported here. Nothing opened.")
        return False
    if targets:
        print("Open request:", " | ".join(targets))
        if not allow_open:
            print("Preview only. Use --allow-open for an interactive confirmation.")
        elif not sys.stdin.isatty() or input("Open these now? Type yes to confirm: ").strip().lower() != "yes":
            print("Cancelled.")
            return False
    for part in batch.parts:
        if part.kind == "say":
            print(part.text)
            if audio:
                speak(part.text)
        elif part.kind == "open" and allow_open:
            try:
                if web_target(part.text):
                    if not webbrowser.open(part.text):
                        raise OSError("Browser unavailable")
                else:
                    subprocess.Popen(launch_args(part.text, sys.platform))
            except (OSError, webbrowser.Error):
                print("Could not launch this app or browser.")
                return False
    return True


async def listen(args):
    from freefall.audio.local_speech import LocalTranscription, problem
    from freefall.audio.sources import mic_chunks
    from freefall.audio.vad import EnergyVAD
    from freefall.audio.utterance import clean_transcript, is_stop
    if why := problem(args.model):
        raise SystemExit(why)
    engine = LocalTranscription(args.model, "en")
    print("Loading local speech. Say stop or press Ctrl+C to end.")
    await engine.warm()
    while True:
        detector = EnergyVAD(hangover_ms=560)
        print("Listening...", flush=True)
        # Close the stream before decoding, confirming or speaking.
        async with aclosing(mic_chunks()) as chunks:
            async for pcm, rate in chunks:
                final = next((e for e in detector.feed(pcm, emit_speech=False) if e.kind == "end"), None)
                if final:
                    break
            else:
                return
        text = clean_transcript(await engine.transcribe(final.pcm, rate))
        if not text:
            continue
        print("Heard:", text)
        if is_stop(text) or text.lower().rstrip(".?!") in END:
            return
        respond(text, allow_open=args.allow_open, audio=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--ask", help="one local request")
    mode.add_argument("--self-test", action="store_true", help="offline routing check")
    mode.add_argument("--listen", action="store_true", help="local microphone loop with spoken replies")
    parser.add_argument("--model", choices=["whisper:small", "whisper:turbo"], default="whisper:small")
    parser.add_argument("--speak", action="store_true", help="speak typed answers")
    parser.add_argument("--allow-open", action="store_true", help="ask for keyboard approval to launch apps or searches")
    args = parser.parse_args()
    if args.self_test:
        batch = router.route("Jarvis, what version are you and 12 times 24?", facts=False)
        if not batch or [x.text for x in batch.parts] != ["Jarvis version three is online.", "288."]:
            raise SystemExit("Routing check failed.")
        if router.route("open Calculator and delete files", facts=False) is not None:
            raise SystemExit("Safety check failed.")
        print("jarvis sky dive local checks passed.")
    elif args.listen:
        try:
            asyncio.run(listen(args))
        except ImportError:
            raise SystemExit("Run install.py and use the Python in .runtime/venv for speech.")
    elif args.ask is not None:
        return int(not respond(args.ask, allow_open=args.allow_open, audio=args.speak))
    else:
        print("jarvis sky dive | Local console | Type quit to stop.")
        while True:
            text = input("You > ").strip()
            if text.lower().rstrip(".?!") in END:
                break
            if text:
                respond(text, allow_open=args.allow_open, audio=args.speak)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.")
