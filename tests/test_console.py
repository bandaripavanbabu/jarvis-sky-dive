"""Run with python -m unittest discover -s tests -p test_console.py."""
import asyncio
from contextlib import redirect_stdout
import io
import os
import sys
import unittest
from unittest.mock import patch
import jarvis


class ConsoleTest(unittest.TestCase):
    def setUp(self):
        self.output = io.StringIO()
        self.enterContext(redirect_stdout(self.output))
        self.enterContext(patch.dict(os.environ, {"SystemRoot": "C:/Windows"}))

    def test_offline(self):
        with patch("webbrowser.open") as web, patch("subprocess.Popen") as launch:
            self.assertTrue(jarvis.respond("Jarvis, 19 times 4 and what version are you?"))
            self.assertIn("76.", self.output.getvalue())
            self.assertIn("version three", self.output.getvalue())
            self.assertTrue(jarvis.respond("Search YouTube for guitar lessons"))
            self.assertIn("guitar%20lessons", self.output.getvalue())
            self.assertFalse(jarvis.respond("open Calculator and send it"))
            web.assert_not_called()
            launch.assert_not_called()

    def test_local_viewer_requires_approval(self):
        with patch("webbrowser.open", return_value=True) as web, patch.object(sys.stdin, "isatty", return_value=True), \
             patch("builtins.input", side_effect=["no", "yes"]):
            self.assertTrue(jarvis.respond("open globe"))
            self.assertFalse(jarvis.respond("open globe", allow_open=True))
            web.assert_not_called()
            self.assertTrue(jarvis.respond("open globe", allow_open=True))
            web.assert_called_once()
            self.assertTrue(web.call_args.args[0].startswith("file:"))

    def test_windows_confirmation(self):
        with patch.object(sys, "platform", "win32"), patch("subprocess.Popen") as launch, \
             patch.object(sys.stdin, "isatty", return_value=True), patch("builtins.input", side_effect=["no", "yes"]):
            self.assertFalse(jarvis.respond("open Notepad", allow_open=True))
            launch.assert_not_called()
            self.assertTrue(jarvis.respond("open Notepad and Calculator", allow_open=True))
            self.assertEqual(launch.call_count, 2)
            self.assertTrue(launch.call_args_list[0].args[0][0].endswith("notepad.exe"))
            self.assertFalse(jarvis.respond("open Paint and Safari", allow_open=True))
            self.assertEqual(launch.call_count, 2)

    def test_no_untrusted_target(self):
        for name in ("https://github.com.example.net/", "https://github.com@evil.example", "file:///x", "cmd.exe"):
            self.assertFalse(jarvis.web_target(name))
            self.assertIsNone(jarvis.launch_args(name, "win32"))

    def test_tts_uses_stdin_only(self):
        with patch.object(sys, "platform", "win32"), patch("subprocess.run") as run:
            line = 'Example "quote" $variable'
            jarvis.speak(line)
            self.assertEqual(run.call_args.kwargs["input"], line)
            self.assertNotIn(line, str(run.call_args.args))
            self.assertFalse(run.call_args.kwargs.get("shell"))

    def test_mic_closes_before_speaking(self):
        try:
            from freefall.audio import sources, local_speech
        except ImportError:
            self.skipTest("Install the voice dependencies to exercise the audio stream")
        closed = []

        async def stream():
            try:
                for sample in (b'\x00\x40', b'\x00\x00'):
                    for i in range(50):
                        yield sample * 320, 16000
            finally:
                closed.append(True)

        with patch.object(sources, "mic_chunks", stream), patch.object(local_speech, "problem", return_value=None), \
             patch.object(local_speech.LocalTranscription, "warm"), \
             patch.object(local_speech.LocalTranscription, "transcribe", side_effect=["12 times 24", "stop"]), \
             patch.object(jarvis, "speak", side_effect=lambda t: self.assertEqual(closed, [True])) as say:
            asyncio.run(jarvis.listen(type("Options", (), {"allow_open": False, "model": "whisper:small"})))
            say.assert_called_once_with("288.")
            self.assertEqual(len(closed), 2)


if __name__ == "__main__":
    unittest.main()
