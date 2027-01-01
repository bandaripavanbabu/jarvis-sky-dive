# jarvis sky dive

Try **“Jarvis, what time is it in London and what is 12 times 24?”** Jarvis can answer both locally. Add voice, preview a web search, or opt into an AI provider for help with your screen.

## Install with an AI assistant

Copy this repository's GitHub link into a coding assistant that has terminal access to **your computer**. If the chat needs a request, paste this with the link.

> Help me install and run jarvis sky dive from this repository. Read README.md and AGENTS.md first. Detect my operating system, check the code, run the offline self-test and show me one local answer. Ask before enabling voice, downloading models, sharing my screen, using an account or controlling apps. Tell me exactly what passed.

A chat that can only read the web can walk you through the commands. A cloud sandbox can test its own copy. Neither can install programs on your computer without a local connection. If the chat cannot read GitHub, download the source ZIP and provide the two instructions files.

| Feature | Windows 11 x64 | macOS 14+ |
| --- | --- | --- |
| Local text, math, clock, date, named searches | Yes | Yes |
| Local Whisper microphone loop and system speech | Console | Console or menu bar |
| App launches from the console | Calculator, Notepad, Paint, File Explorer | Named Mac apps such as Notes and Calculator |
| Optional screen agent | Experimental Python command line | Native Swift menu bar app |
| ChatGPT plan via a trusted Codex CLI | Unavailable in this adapter | Optional |
| Parakeet and Whisper MLX acceleration | Unavailable | Optional on Apple silicon |
| Offline Atlas globe, routes and image relief | Local browser | Local browser or native window |
| Camera gestures inside Atlas | Unavailable | Optional, using Apple Vision |
| Jarvis and Ultron modes | Atlas palette | Pointer, waveform, Atlas and system speech |

This project packages the Jarvis V3 agent. It excludes personal dashboards, accounts, training data, media, wake listeners and hardware-specific knock detection. There is no always-on startup service. The console understands English and a small set of Hindi and Hinglish commands, including `कितने बजे हैं` and `calculator kholo`. Speech recognition depends on the model and language settings. Saying “Jarvis” is optional.

## First run

Use 64-bit Python **3.12** (3.13 also supported). Download [Python](https://www.python.org/downloads/) if needed. In GitHub choose **Code → Download ZIP**, extract it and open a terminal inside the folder containing `jarvis.py`. Or copy **Code → HTTPS**, run `git clone <copied-url> jarvis-sky-dive` with the actual URL and enter `cd jarvis-sky-dive`.

**Windows PowerShell**

```powershell
py -3.12 jarvis.py --self-test
py -3.12 jarvis.py --ask "Jarvis, 12 times 24"
py -3.12 jarvis.py
```

**macOS Terminal**

```sh
python3.12 jarvis.py --self-test
python3.12 jarvis.py --ask "Jarvis, 12 times 24"
python3.12 jarvis.py
```

Expect `jarvis sky dive local checks passed.` and `288.` The third command opens the console. Type `quit` to exit. These steps use the standard library, require no credentials and never access the screen or microphone. Regional clocks require a time zone database. The installer adds one on Windows.

Try `what version are you`, `open Calculator`, or `search YouTube for guitar lessons`. Launches are previews. Add `--allow-open` for a keyboard confirmation before opening anything. Search URLs include the query and may enter browser history. Use `--speak` for spoken typed answers. Windows uses the installed Windows PowerShell and System.Speech. macOS uses the system voice.

## Atlas globe and image viewer

Try `show a route from Hyderabad to London` in the console. It previews the distance in kilometers. To open the interactive globe, run one of these and confirm with `yes`.

**Windows**

```powershell
py -3.12 jarvis.py --allow-open --ask "show a route from Hyderabad to London"
```

**macOS**

```sh
python3.12 jarvis.py --allow-open --ask "show a route from Hyderabad to London"
```

The viewer runs locally. Drag to rotate, scroll to zoom and use ◎ to recenter. Try `locate Tokyo on the globe` or `show me the globe`. Distances use a spherical Earth and city centers. These are approximate great-circle paths. The offline place list has limited coverage and may pick a different city with the same name.

Choose **Inspect image** and select a visible PNG or JPEG up to 16 MB. Atlas turns pixel brightness into depth. **Explode** separates the relief into five slices and **Reassemble** joins them. A single image cannot recover hidden surfaces or identify working parts. **Globe** returns to the previous route.

## Optional local voice

The installer creates a virtual environment in `.runtime/venv`, installs the desktop and speech dependencies from PyPI and checks the CLI. It does not download speech models, grant permissions, or start listening. The next command downloads and verifies Whisper Small from Hugging Face, about 250 MB. Only run the last command when you want the microphone on.

**Windows PowerShell**

```powershell
py -3.12 install.py
$python = ".\.runtime\venv\Scripts\python.exe"
& $python -m freefall.cli speech-model install whisper:small
& $python jarvis.py --listen
```

**macOS Terminal**

```sh
python3.12 install.py
.runtime/venv/bin/python -m freefall.cli speech-model install whisper:small
.runtime/venv/bin/python jarvis.py --listen
```

Speak after **Listening**. The console closes the microphone while interpreting and speaking. Say **stop**, **adios Jarvis**, **bye my man** or **see you later**, or press **Ctrl+C**. The console prints transcripts. Keep your terminal private. To use the larger model, install `whisper:turbo` and pass `--listen --model whisper:turbo`. The local console never forwards an unsupported phrase to an AI service.

## Native Mac app

Install Apple's Command Line Tools with Swift 6 and check `swift --version`. Build inside the checkout.

```sh
python3.12 install.py --mac-app
open ".runtime/jarvis sky dive.app"
```

Keep the app beside its local environment. Use **Demo** for a first dry run. Review the sharing screen before selecting a provider. Choose Private mode for a single app where possible. You can use your own supported provider or an already installed, signed-in [Codex CLI](https://github.com/openai/codex) with an eligible ChatGPT plan. Sign in directly with the provider. Plans, models, rate limits and charges vary.

For native hands-free speech, select a downloaded Whisper model under Voice and the Mac reply voice. Enable Hands-free for the session. Grant only the macOS permissions you choose for **jarvis sky dive**. Screen Recording allows reading content, Accessibility allows reading and controlling apps, and Microphone allows voice. For a rebuild, macOS may ask again because the local signature can change. Keep one copy and restart it. Never turn off system security.

### V3 controls on Mac

- Click the globe in the menu bar panel to open Atlas. In a connected local session, try “show a route from London to Tokyo”, “open hologram”, “break it apart”, “put it back together” or “close globe”. Image selection always takes a click.
- Click the Jarvis name or say “Hey Ultron”, “Arise” or “The world needs saving” during a session. The pointer and waveform change color and Mac system speech uses a lower pitch. “Hey Jarvis” restores blue. Enable **Speak replies** with **On this Mac** to hear the difference. Cloud voices keep their own settings.
- In Atlas, click **Hands** and allow Camera. Point with one finger. Touch thumb to index and release to recenter the globe or split and rejoin an image. Hold the pinch and move to rotate. Pinch with both hands, pause for **Grabbed**, then pull toward yourself to zoom in or push toward the camera to zoom out. Stop Hands, minimize or close Atlas to stop camera capture. Gestures stay inside Atlas.
- To start either control automatically, try it manually first and then open **Settings → Voice → First connection after launch**. Enable Hands-free, Atlas camera gestures or both. Each is off by default and needs existing permission. Startup runs once on the first eligible local connection and skips demos, reconnects and queued requests. Nearby speech can trigger actions. Stop Hands-free from the menu.
- In a desktop session, try “scroll this page down”, “tap where I am pointing” or “open a new tab in Chrome” with Chrome in front. Use speech to supply a pointer position. Mode, scope and safety checks still apply. The pause before local transcription is now about 560 ms. Total response time depends on your device and provider.

The router can group up to three independent requests. In the native app, the grouped route requires the default ChatGPT provider, whole-screen scope and a supported mode such as Background. Eligible spoken facts use separate text-only requests without tools. Complex and screen-dependent requests can send screen context to the selected provider. Each request may count toward usage. Use **Esc twice** to stop a desktop task.

**Optional acceleration** on Apple silicon requires about 5.2 GB of model data plus dependencies. Review the model terms before running `.runtime/venv/bin/python accelerate.py`. This fetches pinned models and verifies their hashes. Select Whisper Turbo and restart. Short, high-confidence English commands can use Parakeet, with Whisper for other speech. The normal voice install works without this extra.

## Windows screen agent preview

After `install.py`, use the environment's CLI. Inspect the options first.

```powershell
$python = ".\.runtime\venv\Scripts\python.exe"
& $python -m freefall.cli run --help
```

**Screen sharing starts with a real request, even in dry-run mode.** Close private windows. Use your own vision-capable provider and set its credentials locally using the provider's instructions. For example, after configuring OpenAI locally, replace MODEL with a supported vision model ID. Run only after agreeing to send the display and prompt to that provider.

```powershell
& $python -m freefall.cli run --dry-run --decider local --provider "openai:MODEL" --text "Describe this test window"
```

Dry-run suppresses input injection. The CLI can log commands and typed text under `runs/`. Real mouse and keyboard input requires `--live` and interactive confirmation. Stay present, keep the safety prompts enabled and press **Esc twice** to stop. The Mac widget and ChatGPT-plan adapter are Mac-specific. No macOS permissions or Apple hardware are needed for the Windows console.

## Rules, updates and removal

- Read [privacy and safety](SECURITY.md) before using voice, external models or screen control. Use only accounts, devices and data you have permission to access. Keep a person in control of sensitive actions.
- See [AI setup instructions](AGENTS.md) and [contribution and test rules](CONTRIBUTING.md). Use fabricated examples in bug reports.
- To update a clean Git checkout, review changes, run `git pull --ff-only` and repeat the installer with the same flags. Source builds use manual updates.
- To uninstall, quit Jarvis, revoke any permissions and remove saved provider credentials through the app or system keychain. Remove the checkout and only the Jarvis-specific local data you no longer want. See [storage locations](SECURITY.md#local-storage).

## Credits and license

Atlas uses public-domain [Natural Earth](https://www.naturalearthdata.com/) land outlines at 1:110m and populated places at 1:10m, simplified here for local use.

This independent project uses [Freefall](https://github.com/walidboulanouar/freefall/tree/67d375713405aab12cea4bc5eadab121d822af71) for the agent, native Mac interface and Windows backend. Its Python package name remains `freefall`. Site routing and acceleration adapt [OsmoDive](https://github.com/shreyvaughn/osmodive/tree/fa243cab4243b547e1aee7ce239d93f31b055c5a). The source includes the [MIT license](LICENSE) and [OsmoDive notice](src/freefall/OSMODIVE-LICENSE). Third-party models, services and dependencies retain their own terms. No provider endorsement is implied.
