# MaxIM

Минимальный Python-юзербот и отдельная библиотека MAX-протокола для `web.max.ru`.

Проект разделен на два слоя:

- `maxlib/` - переиспользуемая библиотека для MAX websocket/protocol.
- `userbot/` - менеджер команд, плагины, языки и runtime-приложение.

Не публикуйте `session.json`. В нем лежат токен аккаунта и данные устройства.

## Возможности

- Async MAX websocket client с переподключением.
- Небольшой TDLib-like слой `maxlib` для payload, parsing, formatting, storage и paths.
- Плагины команд для userbot.
- Русский и английский языки.
- Форматирование MAX через `elements`, без видимых HTML/Markdown тегов.
- Локальная JSON-база runtime-состояния.

## Структура

```text
.
|-- AGENTS.md                 # Правила для агентов и контрибьюторов
|-- README.md                 # README на английском
|-- README.ru.md              # README на русском
|-- run.py                    # Точка входа userbot
|-- save_session.py           # Извлекает MAX web session через Chromium CDP
|-- maxlib/                   # Переиспользуемая MAX-библиотека
|   |-- client.py             # Async websocket client
|   |-- protocol.py           # Opcodes и payload builders
|   |-- errors.py             # Protocol exception types
|   |-- session.py            # Parsing и сохранение MAX web session
|   |-- messages.py           # Parsing raw update/reply
|   |-- events.py             # Переиспользуемые wrappers входящих updates
|   |-- media.py              # Helpers для media source/download
|   |-- formatting.py         # Renderer MAX elements
|   |-- storage.py            # JSON database
|   `-- paths.py              # Пути относительно корня проекта
`-- userbot/
    |-- client.py             # App adapter поверх maxlib
    |-- manager.py            # Реестр и dispatch плагинов
    |-- events.py             # Userbot event wrapper
    |-- i18n.py               # Загрузка языковых файлов
    |-- lang/                 # ru/en JSON строки
    `-- plugins/              # Встроенные команды
```

## Быстрый старт

Запустите Chromium с remote debugging:

```bash
chromium --remote-debugging-port=4223
```

Откройте `https://web.max.ru`, войдите в аккаунт и извлеките сессию:

```bash
python3 save_session.py
```

Запустите бота:

```bash
python3 run.py
```

Команды отправляются с того же MAX-аккаунта. Префикс по умолчанию: `.`.

## Docker

Сначала получите `session.json`, затем поднимите бота через Docker Compose:

```bash
docker compose up --build -d
```

Эта команда собирает локальный image `maxim:local`.

Полезные команды:

```bash
docker compose logs -f maxim
docker compose restart maxim
docker compose down
```

Compose подключает `session.json` как Docker secret и хранит runtime-состояние в
volume `maxim-data`. Токен сессии не попадает в image.

### Запуск image из GitLab Registry

CI публикует images в GitLab Container Registry:

- image конкретного коммита: `registry.gitlab.com/komaruworld/maxim:<commit-sha>`
- latest для default branch: `registry.gitlab.com/komaruworld/maxim:latest`

Если registry/package приватный, сначала войдите:

```bash
docker login registry.gitlab.com
```

Запуск latest image:

```bash
MAXIM_IMAGE=registry.gitlab.com/komaruworld/maxim:latest docker compose up -d
```

Или положите значение в `.env` рядом с `docker-compose.yml`:

```env
MAXIM_IMAGE=registry.gitlab.com/komaruworld/maxim:latest
```

После этого запускайте обычной командой:

```bash
docker compose up -d
```

## Команды

| Команда | Описание |
| --- | --- |
| `.help` | Показать модули и команды. |
| `.help command` | Показать описание одной команды. |
| `.info` | Показать краткую runtime-информацию. |
| `.fetch` | Показать состояние аккаунта, бота и системы. |
| `.ping` | Измерить websocket latency. |
| `.calc expression` | Посчитать простое математическое выражение. |
| `.bm text` / `.burmalda text` | Скрыть сообщение, пока собеседник не ответит на него словом `бурмалда`. |
| `.e code` | Выполнить Python-код в контексте бота. |
| `.e r` | Показать raw JSON сообщения из reply. |
| `.logs` | Показать runtime-логи из памяти. |
| `.clearlogs` | Очистить логи. |
| `.lang ru` / `.lang en` | Переключить язык. |
| `.aliases` | Показать алиасы. |
| `.addalias alias command` | Добавить алиас. |
| `.delalias alias` | Удалить алиас. |
| `.settings` | Показать активные настройки юзербота. |
| `.set key value` | Изменить настройку юзербота, например `prefix` или `spam_delay`. |
| `.folders` | Показать папки чатов MAX. |
| `.folders create title` | Создать папку чатов MAX. |
| `.folders delete id` | Удалить папку чатов MAX. |
| `.maxdel` | Показать статус удаления аккаунта MAX. |
| `.maxdel schedule` / `.maxdel cancel` | Запланировать или отменить удаление аккаунта MAX. |
| `.profile` | Показать ваш профиль MAX. |
| `.profile name first [last]` | Изменить имя и фамилию. |
| `.profile bio text` | Изменить описание профиля. |
| `.profile username link` | Изменить ссылку профиля. |
| `.profile avatar source` | Обновить аватар по URL, локальному пути или медиа из reply. |
| `.profile avatar clear` | Сбросить аватар. |
| `.react emoji_or_alias` / `.r` | Поставить реакцию на сообщение из reply. Алиасы вроде `like`, `love`, `fire` и `100` нормализуются в MAX emoji IDs. |
| `.react clear` | Убрать свою реакцию с сообщения из reply. |
| `.react list` | Показать реакции из update сообщения в reply. |
| `.photo source` | Отправить фото по URL или локальному пути. |
| `.video source` | Отправить видео по URL или локальному пути. |
| `.file source` | Отправить файл по URL или локальному пути. |
| `.audio source` | Отправить аудио по URL или локальному пути. |
| `.download` | Скачать медиа из reply-сообщения в локальные downloads. |
| `.spam count text` | Отправить текст несколько раз. |
| `.loadmod path_or_url` / `.lm` | Загрузить Python-модуль. |
| `.unloadmod module [-d]` / `.ulm` | Выгрузить модуль. |
| `.ml` | Показать источники загруженных модулей. |

## maxlib

`maxlib` - это отдельный MAX-only слой. Он не знает про плагины userbot.

Основные API:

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
- request-фабрики для auth, comments, reactions, folders, stickers, media stats,
  organizations, banners, polls, profile updates, user info, chat history,
  message deletion, pinning, typing indicators и chat join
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

Новый код протокола MAX должен попадать в `maxlib`, а не в плагины.

## Локальные файлы

Runtime-файлы, которые игнорируются Git:

- `session.json` - auth-сессия MAX.
- `database.json` - настройки и состояние userbot.
- `logs/` - runtime-логи.
- `userbot/loaded_modules/*.py` - модули, загруженные во время работы.

## CI/CD

GitLab CI настроен в `.gitlab-ci.yml`:

- `python-check` компилирует проект и smoke-тестит загрузку плагинов.
- `compose-check` проверяет `docker-compose.yml`.
- `build-image` собирает и пушит `$CI_REGISTRY_IMAGE:$CI_COMMIT_SHORT_SHA`.
- Для default branch также публикуется `$CI_REGISTRY_IMAGE:latest`.

Для этого репозитория image для деплоя:

```bash
registry.gitlab.com/komaruworld/maxim:latest
```

Для деплоя используйте хост с доступом к Docker. `session.json` можно положить
рядом с `docker-compose.yml` или передать через собственную deploy-автоматизацию.

## Разработка

Следуйте `AGENTS.md`. Новый библиотечный код должен придерживаться Google Python Style Guide language rules.

Перед коммитом:

```bash
python3 -m compileall run.py maxlib userbot
git diff --check
```

Smoke-test загрузки команд:

```bash
python3 -c 'from userbot.client import UserbotClient; from userbot.manager import PluginManager; c=UserbotClient("t","u","d"); m=PluginManager(c); c.plugin_manager=m; m.load_plugins(); print(sorted(m.command_registry))'
```
