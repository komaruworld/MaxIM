# maxlib

`maxlib` is the reusable MAX protocol layer for this repository. It should stay
independent from userbot commands, plugins, and language packs.

Current modules:

- `maxlib.client`: async websocket client with connect/auth/request/reconnect.
- `maxlib.protocol`: MAX opcodes, websocket request/frame wrappers, request factories, payload builders, attachment/reaction builders, reply links, and pushed-message ACK helpers.
- `maxlib.errors`: reusable protocol exception types.
- `maxlib.session`: MAX web session parsing and persistence helpers.
- `maxlib.messages`: raw update parsing plus `UpdatePayload`, `Message`, attachment, reaction, and poll wrappers.
- `maxlib.events`: reusable incoming update wrappers and an event factory for pushed websocket frames.
- `maxlib.media`: reusable media source, attachment download, upload, and local save helpers.
- `maxlib.links`: MAX web/deep link parsing and resolve-response helpers.
- `maxlib.entities`: reusable wrappers/extractors for users, chats, organizations, and folders.
- `maxlib.formatting`: MAX message `elements` rendering and text helpers.
- `maxlib.storage`: JSON-backed key/value storage.
- `maxlib.paths`: repository-relative path helpers.

The `userbot` package is an application built on top of this library.

All websocket operations in `MaxClient` are routed through reusable
`maxlib.protocol.WebSocketRequest` descriptors. New MAX operations should add
a payload builder and a request factory in `maxlib.protocol` first, then call
that factory from clients or applications.

Convenience methods may wrap raw responses as `maxlib.entities` or
`maxlib.messages` objects, but the raw request methods should remain available
for callers that need the exact server payload.
