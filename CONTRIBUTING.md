# Contributing

Keep changes small and include tests and updated user instructions. Use a branch and pull request. Preserve MIT notices. Contribute only code and assets you have the right to share. Treat people respectfully and keep issue discussions technical.

## Checks

Run the offline checks from README.md, then run `install.py --dev` using the platform's Python 3.12 interpreter. Use `--mac-app --dev` on a Mac to build the native app as well.

- Windows PowerShell — `& .\.runtime\venv\Scripts\python.exe -m pytest`
- macOS — `.runtime/venv/bin/python -m pytest`
- Mac demo — `".runtime/Jarvis Community.app/Contents/MacOS/JarvisAgent" --self-test "$PWD/.runtime/demo"` in a logged-in graphical session. Check `ok` and `disclosure_gate_held` in the generated result. This uses synthetic frames.
- Test real microphones, speakers and desktop actions separately on an authorized machine. State which operating systems and paths you actually tested. Keep the safety checks enabled.

## Before sharing

Inspect `git diff --cached` and `git diff --cached --check`. Scan staged content with `gitleaks git --staged --redact` or an equivalent scanner. Check author metadata and filenames. The ignore list helps with generated files but does not sanitize source code. Do not force-add ignored files. Use fictional fixtures. Exclude real names, identifying paths, tokens, recordings, workspace data, screenshots, model weights, logs, signed apps and local history. Review new dependencies and disclose changes to permissions or data flow.
