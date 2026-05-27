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
|   |-- errors.py             # Protocol exception types
|   |-- session.py            # MAX web session parsing and persistence
|   |-- messages.py           # Raw update/reply parsing
|   |-- events.py             # Reusable incoming update wrappers
|   |-- media.py              # Media source/download helpers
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

This builds the image locally as `maxim:local`.

Useful commands:

```bash
docker compose logs -f maxim
docker compose restart maxim
docker compose down
```

Compose mounts `session.json` as a Docker secret and stores runtime state in the
`maxim-data` volume. The image never contains your session token.

### Run the GitLab Registry Image

The CI pipeline publishes images to the GitLab Container Registry:

- commit image: `registry.gitlab.com/komaruworld/maxim:<commit-sha>`
- latest default-branch image: `registry.gitlab.com/komaruworld/maxim:latest`

Log in if the registry/package is private:

```bash
docker login registry.gitlab.com
```

Run the latest published image:

```bash
MAXIM_IMAGE=registry.gitlab.com/komaruworld/maxim:latest docker compose up -d
```

Or put it in `.env` next to `docker-compose.yml`:

```env
MAXIM_IMAGE=registry.gitlab.com/komaruworld/maxim:latest
```

Then start normally:

```bash
docker compose up -d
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
| `.bm text` / `.burmalda text` | Hide a message until another user replies to it with `бурмалда`. |
| `.e code` | Execute Python code in the bot context. |
| `.e r` | Show raw JSON for the replied message. |
| `.logs` | Show in-memory logs. |
| `.clearlogs` | Clear logs. |
| `.lang ru` / `.lang en` | Switch language. |
| `.aliases` | Show aliases. |
| `.addalias alias command` | Add an alias. |
| `.delalias alias` | Remove an alias. |
| `.settings` | Show active userbot settings. |
| `.set key value` | Change a userbot setting, such as `prefix` or `spam_delay`. |
| `.folders` | Show MAX chat folders. |
| `.folders create title` | Create a MAX chat folder. |
| `.folders delete id` | Delete a MAX chat folder. |
| `.maxdel` | Show MAX account deletion status. |
| `.maxdel schedule` / `.maxdel cancel` | Schedule or cancel MAX account deletion. |
| `.profile` | Show your MAX profile. |
| `.profile name first [last]` | Update first and last name. |
| `.profile bio text` | Update profile description. |
| `.profile username link` | Update profile link. |
| `.profile avatar source` | Update avatar from URL, path, or replied media. |
| `.profile avatar clear` | Reset avatar. |
| `.react emoji_or_alias` / `.r` | React to the replied message. Aliases like `like`, `love`, `fire`, and `100` are normalized to MAX emoji IDs. |
| `.react clear` | Remove your reaction from the replied message. |
| `.react list` | List reactions from the replied message update. |
| `.photo source` | Send a photo from a URL or local path. |
| `.video source` | Send a video from a URL or local path. |
| `.file source` | Send a file from a URL or local path. |
| `.audio source` | Send audio from a URL or local path. |
| `.download` | Download media from the replied message into local downloads. |
| `.spam count text` | Send text repeatedly. |
| `.loadmod path_or_url` / `.lm` | Load a Python module. |
| `.unloadmod module [-d]` / `.ulm` | Unload a module. |
| `.ml` | Show loaded module origins. |

## maxlib

`maxlib` is the reusable MAX-only layer. It does not know about userbot plugins.

Useful APIs:

- `maxlib.client.MaxClient`
- `maxlib.session.load_session`
- `maxlib.session.session_from_local_storage`
- `maxlib.protocol.send_message_payload`
- `maxlib.protocol.reply_message_payload`
- `maxlib.protocol.reply_link`
- `maxlib.protocol.edit_message_payload`
- `maxlib.protocol.message_body`
- `maxlib.protocol.photo_attachment`
- `maxlib.protocol.file_attachment`
- `maxlib.protocol.websocket_request`
- `maxlib.protocol.WebSocketRequest`
- `maxlib.protocol.request_from_payload_builder`
- `maxlib.protocol.ping_request`
- `maxlib.protocol.send_message_request`
- `maxlib.protocol.reply_message_request`
- `maxlib.protocol.edit_message_request`
- `maxlib.protocol.photo_upload_request`
- `maxlib.protocol.video_upload_request`
- `maxlib.protocol.file_upload_request`
- `maxlib.protocol.video_sources_request`
- `maxlib.protocol.file_download_request`
- `maxlib.protocol.resolve_link_request`
- `maxlib.protocol.update_draft_request`
- `maxlib.protocol.update_presence_request`
- `maxlib.protocol.member_mgmt_request`
- request factories for auth, comments, reactions, folders, stickers, media stats,
  organizations, banners, polls, profile updates, user info, chat history,
  message deletion, pinning, typing indicators, and chat join
- `maxlib.protocol.normalize_reaction_id`
- `maxlib.protocol.parse_websocket_frame`
- `maxlib.protocol.WebSocketFrame`
- `maxlib.protocol.ping_payload`
- `maxlib.protocol.new_message_ack_frame`
- `maxlib.protocol.new_message_ack_frame_from_update`
- `maxlib.errors.MaxProtocolError`
- `maxlib.errors.protocol_error_from_frame`
- `maxlib.messages.Message`
- `maxlib.messages.Attachment`
- `maxlib.messages.Reaction`
- `maxlib.messages.Poll`
- `maxlib.messages.UpdatePayload`
- `maxlib.messages.update_payload_from_update`
- `maxlib.messages.message_object_from_update`
- `maxlib.messages.message_from_update`
- `maxlib.messages.chat_id_from_update`
- `maxlib.messages.message_attachment_objects`
- `maxlib.messages.message_reactions`
- `maxlib.messages.message_poll`
- `maxlib.links.parse_link`
- `maxlib.links.chat_id_from_link`
- `maxlib.links.message_id_from_link`
- `maxlib.links.invite_token_from_link`
- `maxlib.entities.User`
- `maxlib.entities.Chat`
- `maxlib.entities.Organization`
- `maxlib.entities.Folder`
- `maxlib.entities.users_from_response`
- `maxlib.entities.chats_from_response`
- `maxlib.entities.organizations_from_response`
- `maxlib.entities.folders_from_response`
- `maxlib.entities.user_from_response`
- `maxlib.entities.chat_from_response`
- `maxlib.client.MaxClient.get_user_entities`
- `maxlib.client.MaxClient.get_common_chat_entities`
- `maxlib.client.MaxClient.get_organization_entities`
- `maxlib.client.MaxClient.sync_folder_entities`
- `maxlib.client.MaxClient.get_folder_entities`
- `maxlib.client.MaxClient.get_chat_history_messages`
- `maxlib.client.MaxClient.send_photo`
- `maxlib.client.MaxClient.send_video`
- `maxlib.client.MaxClient.send_file`
- `maxlib.client.MaxClient.send_audio`
- `maxlib.client.MaxClient.download_attachment_content`
- `maxlib.client.MaxClient.update_profile`
- `maxlib.client.MaxClient.update_avatar`
- `maxlib.events.UpdateEvent`
- `maxlib.events.MessageUpdate`
- `maxlib.events.MessageEdit`
- `maxlib.events.MessageDelete`
- `maxlib.events.UserTyping`
- `maxlib.events.UserPresence`
- `maxlib.events.event_from_update`
- `maxlib.events.event_type_name`
- `maxlib.messages.replied_message`
- `maxlib.media.fetch_media_source`
- `maxlib.media.download_target_from_attachment`
- `maxlib.media.download_url_from_response`
- `maxlib.media.save_download`
- `maxlib.formatting.render_message_content`
- `maxlib.storage.JsonDatabase`

New MAX protocol code should go into `maxlib`, not into plugins.

## Local Files

Ignored runtime files:

- `session.json` - MAX auth session.
- `database.json` - userbot settings and state.
- `logs/` - runtime log files.
- `userbot/loaded_modules/*.py` - runtime-loaded modules.

## CI/CD

GitLab CI is configured in `.gitlab-ci.yml`:

- `python-check` compiles the project and smoke-tests plugin loading.
- `compose-check` validates `docker-compose.yml`.
- `build-image` builds and pushes `$CI_REGISTRY_IMAGE:$CI_COMMIT_SHORT_SHA`.
- The default branch also publishes `$CI_REGISTRY_IMAGE:latest`.

For this repository, the image reference used for deploys is:

```bash
registry.gitlab.com/komaruworld/maxim:latest
```

Deploy from a host that has Docker access. Provide `session.json` as a local
file next to `docker-compose.yml` or through your own deployment automation.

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
