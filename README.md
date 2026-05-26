# MaxIM Userbot

MaxIM Userbot is an asynchronous Python userbot for `web.max.ru`. It connects to the MAX WebSocket API with a browser session token, listens for your own command messages, and edits or sends messages through a small plugin system.

> Keep `session.json` private. It contains the account token, viewer ID, and device ID used to authenticate the userbot.

## Features

- WebSocket client with automatic reconnects.
- Session extraction from an already logged-in Chromium tab via Playwright CDP.
- Dynamic plugin discovery from `userbot/plugins`.
- Runtime-loaded external modules from `userbot/loaded_modules`.
- JSON-backed settings database in `userbot_db.json`.
- English and Russian interface strings.
- Configurable command prefix, aliases, blacklist rules, and module/command toggles.
- In-memory runtime log capture.

## Project Structure

```text
.
|-- run.py                    # Main userbot entry point
|-- save_session.py           # Extracts MAX session data from Chromium
|-- requirements.txt          # Python dependencies
`-- userbot/
    |-- client.py             # WebSocket connection, auth, messaging
    |-- manager.py            # Plugin loading, command registry, settings
    |-- events.py             # Message event wrapper
    |-- database.py           # JSON key/value database
    |-- i18n.py               # Language pack loader
    |-- logging_utils.py      # In-memory log buffer
    |-- lang/                 # en/ru translations
    |-- plugins/              # Built-in modules
    `-- loaded_modules/       # Runtime-installed modules
```

## Requirements

- Python 3.10 or newer is recommended.
- A Chromium-based browser that can be started with remote debugging enabled.
- An active MAX Web session at `https://web.max.ru`.

Install Python dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Getting Started

1. Start Chromium or Chrome with CDP remote debugging on port `4223`.

   ```bash
   chromium --remote-debugging-port=4223 --user-data-dir=/tmp/maxim-profile
   ```

   If your binary is named differently, use `google-chrome`, `chromium-browser`, or the equivalent command for your system.

2. Open `https://web.max.ru` in that browser and log in.

3. Extract the session into `session.json`.

   ```bash
   python3 save_session.py
   ```

4. Start the userbot.

   ```bash
   python3 run.py
   ```

5. Send commands from the same account in MAX. By default, commands use the `.` prefix.

## Built-in Commands

| Command | Description |
| --- | --- |
| `.help` | Show loaded modules and commands. |
| `.help <command>` | Show details for one command. |
| `.info` | Show runtime info: prefix, language, modules, commands, uptime. |
| `.fetch` | Show a neofetch-style account, bot, and system status card. |
| `.ping` | Measure WebSocket round-trip latency and show uptime. |
| `.calc <expression>` | Calculate a basic math expression. |
| `.crypto` | Fetch BTC, ETH, SOL, and TON rates from OKX. |
| `.weather <city>` | Fetch weather from wttr.in. |
| `.wiki <query>` | Search Russian Wikipedia and show a short summary. |
| `.spam <count> <text>` | Send a message multiple times. |
| `.loading` | Animate a loading bar by editing the command message. |
| `.typing <text>` | Animate text typing by editing the command message. |
| `.logs [level] [limit]` | Show captured in-memory logs. |
| `.clearlogs` | Clear captured logs. |
| `.lang ru\|en` | Switch interface language. |
| `.setprefix <prefix>` | Change the command prefix. |
| `.aliases` | Show configured aliases. |
| `.addalias <alias> <command>` | Add an alias, for example `.addalias p ping`. |
| `.delalias <alias>` | Remove an alias. Use `-c` or `--clear` to remove all aliases. |
| `.blacklist [chat_id]` | Ignore commands in a chat. Defaults to the current chat. |
| `.unblacklist [chat_id]` | Stop ignoring commands in a chat. |
| `.blacklistuser <user_id>` | Ignore commands from a user. |
| `.unblacklistuser <user_id>` | Stop ignoring commands from a user. |
| `.togglemod <module>` | Enable or disable a module. |
| `.togglecmd <command>` | Enable or disable a command. |
| `.clearmodule <module>` | Clear database entries and disabled flags for a module. |
| `.cleardb --confirm` | Clear the userbot database. |
| `.loadmod <path_or_url>` / `.lm` | Load an external Python module. |
| `.unloadmod <module> [-d]` / `.ulm` | Unload a module; `-d` also deletes its file. |
| `.ml` | Show loaded module origins. |

## Configuration and State

Runtime state is stored in local files that are intentionally ignored by Git:

- `session.json` - authentication session extracted from `web.max.ru`.
- `userbot_db.json` - settings, language, aliases, blacklists, disabled modules, and module data.
- `userbot/loaded_modules/*.py` - modules loaded at runtime.

The default language is Russian. Use `.lang en` or `.lang ru` to switch. The default command prefix is `.` and can be changed with `.setprefix`.

## Writing a Module

Create a Python file with a `Module` subclass and decorate async methods with `@command`.

```python
from userbot.manager import Module, command


class ExampleModule(Module):
    """Example module."""

    @command(name="hello")
    async def hello_cmd(self, event):
        """Say hello."""
        if not event.is_self:
            return

        await event.edit("Hello from MaxIM Userbot")
```

Load it at runtime:

```text
.loadmod path/to/example.py
```

External modules are copied into `userbot/loaded_modules` and loaded into the current process.

## Development Notes

- Commands are dispatched only when the incoming command message belongs to the userbot account.
- Message output supports lightweight HTML-like templates internally, then strips unsupported formatting before sending to MAX.
- Network-based modules depend on external services such as OKX, wttr.in, and Wikipedia.
- Use `Ctrl+C` or send a termination signal to stop the bot gracefully.

## Security Notes

- Do not commit or share `session.json`.
- Loading modules from URLs executes downloaded Python code in the userbot process. Only load code you trust.
- `userbot_db.json` may contain local preferences and identifiers; treat it as private runtime data.
