# SMEX

An AI automation suite with three front-ends over one shared engine: a desktop
GUI, a terminal-styled GUI, and a pure CLI.

Every agent, tool, plugin, MCP server, setting, provider, session, schedule and
template is driven through the same `AgentManager` / `PluginManager` /
`MCPManager` objects — so all three entry points stay in sync automatically.

---

## Entry points

| File | Lines | What it is |
|---|---|---|
| `smex.py` | 2,644 | **Terminal-styled desktop window.** Dark scanline aesthetic, block-art banner, a button deck so every action is one click, a slash-command line (`/run`, `/agent`, `/settings`, `/plugins`, `/mcp`), and an optional real-PTY shell tab. |
| `main.py` | 711 | **Main GUI entry point.** `main()`, `headless()`, `selftest()`. Launches the full desktop app. |
| `terminal.py` | 1,973 | **Pure CLI / REPL companion.** No GUI needed. Interactive prompt with slash commands, agent listing, key status, and a device-profile setup wizard. |

## Engine modules

These are shared by all three entry points and are not meant to be run directly:

| File | What it holds |
|---|---|
| `core.py` | Constants, theme, paths, `CancelToken`, `Session`, memory, the four stores. **No UI, no agent loop.** |
| `tools.py` | `FileTools`, `HttpTools`, `ProcessTools`, `WebTools`, `Clipboard`, `TermuxBridge`, `Launcher`, `SystemInfo`, … |
| `plugins.py` | `Plugin`, `PluginManager`, `MCPClient`, `MCPManager`, `RealtimeServer` |
| `brain.py` | LLM adapters, `call_llm_tools`, `AgentManager`, `Scheduler`, `TaskMonitor`, `ConfirmationBroker` |
| `app.py` | Single File Engine for Terminal.py, `call_llm_tools`, `AgentManager`, `Scheduler`, `TaskMonitor`, `ConfirmationBroker` |
| `ui.py` | `AIAgentApp` and every window/dialog/theme helper — **edit this to change the look** |
| `tui.py` | Text-UI design system used by `terminal.py` |
| `ui_manager.py` | Management UI helpers |

Dependencies flow one way only: `core → tools → plugins → brain → ui → main`.
There are no backwards imports.

---

## Requirements

- Python 3.8+
- Standard library only — **no `pip install` required**
- `tkinter` for the GUI entry points (`smex.py` default mode, `main.py`).
  It ships with python.org builds on macOS and Windows. On Linux/Termux install
  it via your package manager, or use `terminal.py`, which needs no GUI at all.

---
## Installation

```bash
git clone https://github.com/aycodewith-tech/SMEX.git
cd SMEX

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt   # or: pip install requests

# Optional extras
pip install aiohttp beautifulsoup4 playwright
playwright install chromium
```


## Quick start

```sh
# Terminal-styled desktop app (buttons + slash commands)
python3 smex.py

# Main GUI
python3 main.py

# Pure CLI, no GUI required
python3 terminal.py
```

### `smex.py` flags

```sh
python3 smex.py                     # terminal-styled window with button deck
python3 smex.py --shell-only        # just a PTY shell with a quick-command bar
python3 smex.py --headless --agent "Auto-Pilot (Agentic)" --input "list /tmp"
python3 smex.py --selftest          # offline checks, no API key needed
```

### `main.py` flags

```sh
python3 main.py                     # GUI
python3 main.py --selftest          # offline check, 22 sections
python3 main.py --headless --agent "Auto-Pilot (Agentic)" --input "list /tmp"
```

### `terminal.py` flags

```sh
python3 terminal.py                 # interactive REPL
python3 terminal.py --agent "..."   # start with a specific agent
python3 terminal.py --input "..."   # run one task and exit
python3 terminal.py --list-agents   # list agents and exit
python3 terminal.py --list-keys     # show key status and exit
python3 terminal.py --setup         # re-run the device profile wizard
```

---

## Shared data

All three entry points read and write the same location, so state carries
across whichever one you launch:

```
~/.ai_agents_2027/
├── settings.json       API keys + behaviour toggles
├── agents.json         agent definitions
├── schedules.json      scheduled tasks
├── mcp_servers.json    MCP server definitions
├── memory/             conversation memory (*.json)
├── sessions/           saved sessions
└── plugins/            user plugins
```

---

## Platform support

| Entry point | macOS | Windows | Linux | Termux |
|---|---|---|---|---|
| `smex.py` (GUI mode) | ✅ | ✅ | ✅ | ✗ (needs tkinter) |
| `smex.py --shell-only` | ✅ | ✅ | ✅ | ✗ (needs tkinter) |
| `smex.py --headless` | ✅ | ✅ | ✅ | ✅ |
| `main.py` (GUI) | ✅ | ✅ | ✅ | ✗ |
| `terminal.py` | ✅ | ✅ | ✅ | ✅ |

---

## Honest limitations

These are real and worth knowing before you file a bug:

- **`smex.py`'s window is not a terminal emulator.** It is *terminal-styled*.
  It uses `TERM=dumb` semantics, so there is no colour escape handling and no
  cursor addressing. `vim`, `htop` and `less` will render badly or not at all.
  The `--shell-only` mode runs a genuine PTY, but it is a command runner, not a
  VT100 emulator. Real emulation needs `pyte` or similar — not currently wired in.
- **Plugin readiness is global, not per-plugin.** The UI calls `is_ready()` on
  the manager, which reports overall state rather than the state of an
  individual named plugin.
- **Schedules need the scheduler enabled** before they will fire. Rows can be
  created and saved while it is off, but nothing runs until it is on.
- **`--selftest` needs no API key.** Anything that actually calls an LLM does.

---

## Verification

Two self-tests scan source text. Since the code lives across several modules,
they read a combined view of the sources rather than their own file. The
regexes and assertions are unchanged — this was necessary, not cosmetic.

```sh
python3 main.py --selftest    # 22 sections
python3 smex.py --selftest    # terminal edition checks
```

---

## Licence

MIT — see `LICENSE`.

Copyright (c) 2026 SMEX
