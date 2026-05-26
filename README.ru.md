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
|   |-- messages.py           # Parsing raw update/reply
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

## Команды

| Команда | Описание |
| --- | --- |
| `.help` | Показать модули и команды. |
| `.help command` | Показать описание одной команды. |
| `.info` | Показать краткую runtime-информацию. |
| `.fetch` | Показать состояние аккаунта, бота и системы. |
| `.ping` | Измерить websocket latency. |
| `.calc expression` | Посчитать простое математическое выражение. |
| `.e code` | Выполнить Python-код в контексте бота. |
| `.e r` | Показать raw JSON сообщения из reply. |
| `.logs` | Показать runtime-логи из памяти. |
| `.clearlogs` | Очистить логи. |
| `.lang ru` / `.lang en` | Переключить язык. |
| `.aliases` | Показать алиасы. |
| `.addalias alias command` | Добавить алиас. |
| `.delalias alias` | Удалить алиас. |
| `.spam count text` | Отправить текст несколько раз. |
| `.loadmod path_or_url` / `.lm` | Загрузить Python-модуль. |
| `.unloadmod module [-d]` / `.ulm` | Выгрузить модуль. |
| `.ml` | Показать источники загруженных модулей. |

## maxlib

`maxlib` - это отдельный MAX-only слой. Он не знает про плагины userbot.

Основные API:

- `maxlib.client.MaxClient`
- `maxlib.protocol.send_message_payload`
- `maxlib.protocol.edit_message_payload`
- `maxlib.messages.replied_message`
- `maxlib.formatting.render_message_content`
- `maxlib.storage.JsonDatabase`

Новый код протокола MAX должен попадать в `maxlib`, а не в плагины.

## Локальные файлы

Runtime-файлы, которые игнорируются Git:

- `session.json` - auth-сессия MAX.
- `database.json` - настройки и состояние userbot.
- `userbot/loaded_modules/*.py` - модули, загруженные во время работы.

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
