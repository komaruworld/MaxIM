# Agent Instructions

This repository contains a MAX userbot application plus a reusable MAX library.

## Code Style

- Follow the Google Python Style Guide language rules:
  - Use absolute imports for project modules.
  - Import packages/modules instead of individual classes/functions in new library code.
  - Prefer built-in exception types such as `ValueError` for bad inputs.
  - Do not use bare `except:`. Catch specific exceptions, or catch `Exception` only at isolation boundaries where errors are reported and suppressed.
  - Avoid mutable global state. Module-level constants are allowed and must be uppercase.
  - Keep comprehensions simple. Use regular loops when logic has multiple branches.
  - Do not use `assert` for runtime validation.
  - Add type hints and docstrings for public library APIs.
- Keep bot-specific behavior out of `maxlib`.
- Keep hardcoded local paths out of the code. Use `maxlib.paths.PROJECT_ROOT`.
- Do not reintroduce HTML/Markdown tags into language JSON files. MAX formatting should use message `elements`.

## Project Layout

- `maxlib/`: reusable MAX client/protocol helpers, similar in spirit to a small TDLib-style layer.
- `userbot/`: application logic, command manager, plugins, and i18n.
- `userbot/plugins/`: user-facing commands only.

## Verification

Before committing Python changes, run:

```bash
python3 -m compileall run.py maxlib userbot
git diff --check
```

For command registry changes, also smoke-test plugin loading:

```bash
python3 -c 'from userbot.client import UserbotClient; from userbot.manager import PluginManager; c=UserbotClient("t","u","d"); m=PluginManager(c); c.plugin_manager=m; m.load_plugins(); print(sorted(m.command_registry))'
```
