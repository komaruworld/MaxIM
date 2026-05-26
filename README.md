# MaxIM

Minimal Python userbot and reusable MAX protocol library for `web.max.ru`.

The project is split into two layers:

- `maxlib/` - reusable MAX websocket/protocol helpers.
- `userbot/` - command manager, plugins, language packs, and runtime app code.

Keep `session.json` private. It contains the account token and device data.

## Features

- Async MAX websocket client with reconnects.
- Small TDLib-style `maxlib` layer for protocol payloads, message parsing, formatting, storage, and paths.
- Plugin-based userbot commands.
- Russian and English language packs.
- MAX message formatting through `elements`, not visible HTML/Markdown tags.
- Local JSON runtime database.

## Layout

```text
.
|-- AGENTS.md                 # Rules for agents and contributors
|-- README.md                 # English readme
|-- README.ru.md              # Russian readme
|-- run.py                    # Userbot entry point
|-- save_session.py           # Extracts a MAX web session from Chromium CDP
|-- maxlib/                   # Reusable MAX library
|   |-- client.py             # Async websocket client
|   |-- protocol.py           # Opcodes and payload builders
|   |-- messages.py           # Raw update/reply parsing
|   |-- formatting.py         # MAX elements renderer
|   |-- storage.py            # JSON database
|   `-- paths.py              # Project-relative paths
`-- userbot/
    |-- client.py             # App adapter on top of maxlib
    |-- manager.py            # Plugin registry and dispatcher
    |-- events.py             # Userbot event wrapper
    |-- i18n.py               # Language pack loader
    |-- lang/                 # ru/en JSON strings
    `-- plugins/              # Built-in commands
```

## Quick Start

Start Chromium with remote debugging:

```bash
chromium --remote-debugging-port=4223
```

Open `https://web.max.ru`, log in, then extract the session:

```bash
python3 save_session.py
```

Run the bot:

```bash
python3 run.py
```

Commands are sent from the same MAX account. Default prefix: `.`.

## Docker

Extract `session.json` first, then start the bot with Docker Compose:

```bash
docker compose up --build -d
```

Useful commands:

```bash
docker compose logs -f maxim
docker compose restart maxim
docker compose down
```

Compose mounts `session.json` as a Docker secret and stores runtime state in the
`maxim-data` volume. The image never contains your session token.

You can run a prebuilt image by overriding `MAXIM_IMAGE`:

```bash
MAXIM_IMAGE=registry.example.com/group/maxim:latest docker compose up -d
```

## Commands

| Command | Description |
| --- | --- |
| `.help` | Show modules and commands. |
| `.help command` | Show one command description. |
| `.info` | Show compact runtime info. |
| `.fetch` | Show account, bot, and system status. |
| `.ping` | Measure websocket latency. |
| `.calc expression` | Calculate a basic math expression. |
| `.e code` | Execute Python code in the bot context. |
| `.e r` | Show raw JSON for the replied message. |
| `.logs` | Show in-memory logs. |
| `.clearlogs` | Clear logs. |
| `.lang ru` / `.lang en` | Switch language. |
| `.aliases` | Show aliases. |
| `.addalias alias command` | Add an alias. |
| `.delalias alias` | Remove an alias. |
| `.spam count text` | Send text repeatedly. |
| `.loadmod path_or_url` / `.lm` | Load a Python module. |
| `.unloadmod module [-d]` / `.ulm` | Unload a module. |
| `.ml` | Show loaded module origins. |

## maxlib

`maxlib` is the reusable MAX-only layer. It does not know about userbot plugins.

Useful APIs:

- `maxlib.client.MaxClient`
- `maxlib.protocol.send_message_payload`
- `maxlib.protocol.edit_message_payload`
- `maxlib.messages.replied_message`
- `maxlib.formatting.render_message_content`
- `maxlib.storage.JsonDatabase`

New MAX protocol code should go into `maxlib`, not into plugins.

## Local Files

Ignored runtime files:

- `session.json` - MAX auth session.
- `database.json` - userbot settings and state.
- `userbot/loaded_modules/*.py` - runtime-loaded modules.

## CI/CD

GitLab CI is configured in `.gitlab-ci.yml`:

- `python-check` compiles the project and smoke-tests plugin loading.
- `compose-check` validates `docker-compose.yml`.
- `build-image` builds and pushes `$CI_REGISTRY_IMAGE:$CI_COMMIT_SHORT_SHA`.
- The default branch also publishes `$CI_REGISTRY_IMAGE:latest`.
- `deploy-compose` is a manual production job that runs `docker compose pull`
  and `docker compose up -d --remove-orphans`.

For deployment, run the job on a runner that has Docker access. Provide
`session.json` either as a local file next to the compose file or as a protected
GitLab CI variable named `MAXIM_SESSION_JSON`.

## Development

Follow `AGENTS.md`. New library code should follow the Google Python Style Guide language rules.

Before committing:

```bash
python3 -m compileall run.py maxlib userbot
git diff --check
```

Smoke-test command loading:

```bash
python3 -c 'from userbot.client import UserbotClient; from userbot.manager import PluginManager; c=UserbotClient("t","u","d"); m=PluginManager(c); c.plugin_manager=m; m.load_plugins(); print(sorted(m.command_registry))'
```
