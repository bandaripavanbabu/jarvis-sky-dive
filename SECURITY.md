# Privacy and safety

## Before you start

Use Jarvis only on authorized devices, with the consent of anyone whose data or voice may be involved. Respect service terms and applicable laws. Use a non-sensitive test desktop before enabling control. A model can misunderstand speech, misread a screen or follow a misleading instruction embedded in a webpage. Check every destination, recipient and action yourself.

- Keep confirmation prompts and input interruption enabled. Never hand off passwords, purchases, payments, security settings, deletion, external messages or confidential work to unattended automation.
- Console opens require `--allow-open` plus a typed confirmation. Use Ctrl+C to quit. For desktop tasks press Escape twice to interrupt. Quit the app and revoke permissions if it behaves unexpectedly.
- Choose the smallest scope. A private app window can still contain sensitive data. Do not rely on redaction alone. Never expose a local agent port to the network.

## What leaves the device

| Operation | Data flow |
| --- | --- |
| Local self-test and typed console | Standard-library routing on the computer. No model, microphone or screen access. |
| Install or model download | Package and model hosts receive normal download requests. The speech downloader checks the expected hashes. |
| Console with local Whisper | Microphone audio is processed locally. Transcripts appear in the terminal. Replies use system speech. |
| Confirmed search | The browser and named site receive the query URL. Browser history and signed-in sessions may apply. |
| Atlas globe and image relief | Atlas uses bundled geography and processes the selected image in memory. Browser history may contain the local viewer path and route endpoints. Like any visible window, Atlas can appear in shared screen context. |
| Optional Mac gestures | Apple Vision processes camera frames locally. Only hand coordinates, confidence and timing reach the embedded viewer. Closing or minimizing Atlas stops its camera. Gestures cannot inject desktop input. |
| Desktop AI and remote speech | Depending on provider and scope, requests may include prompts, images, app text, audio, transcripts and saved context. Review the provider's retention terms and costs. Desktop dry-run can still capture and transmit data. |

Hands-free and Atlas camera startup are separate opt-ins in Voice settings. Approve the sensors manually before enabling either. On later launches, nearby speech may start requests with screen context under the selected provider and scope. Disable the startup switches to prevent future automatic starts. For the current session, turn off Hands-free in the panel and stop Hands in the Atlas title bar.

## Local storage

- The checkout can contain ignored `.runtime/`, `app/.build/` and `runs/` directories. The CLI's local event logs can include typed content. Treat terminal scrollback, diagnostics, model caches and generated paths as private.
- User settings and state can also live under `~/.config/jarvis-community/` and `~/.jarvis-community/` including Windows speech models. Here `~` means the current user's home folder.
- On macOS check `~/Library/Application Support/JarvisCommunity/`, `~/Library/Logs/JarvisCommunity/`, app preferences and the Keychain service `org.jarviscommunity.agent`. Depending on settings, history, memory and app notes may persist. Remove only entries you own and intend to discard.
- Provider accounts and their own caches are managed separately. The application can also read environment variables. Use an isolated environment if your shell has provider credentials. Never commit a config file, virtual environment or recording.

## Reporting concerns

For an exposed key, revoke it at its provider immediately. Removing a file in a later commit leaves earlier copies in history. Use GitHub's private vulnerability reporting option if available. Otherwise open a public issue asking for a private contact channel without including exploit details, account names, credentials or personal data. Share sanitized reproduction steps and synthetic inputs only.
