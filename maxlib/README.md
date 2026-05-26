# maxlib

`maxlib` is the reusable MAX protocol layer for this repository. It should stay
independent from userbot commands, plugins, and language packs.

Current modules:

- `maxlib.client`: async websocket client with connect/auth/request/reconnect.
- `maxlib.protocol`: MAX opcodes and payload builders.
- `maxlib.messages`: raw update and reply-link parsing.
- `maxlib.formatting`: MAX message `elements` rendering and text helpers.
- `maxlib.storage`: JSON-backed key/value storage.
- `maxlib.paths`: repository-relative path helpers.

The `userbot` package is an application built on top of this library.
