# Connecting to FELPRA

Read this when the FELPRA tools are not available in the session, or when a user asks how to set the
server up. None of it is needed to answer a market question once the tools are connected.

| | |
|---|---|
| Server address | `https://api.felpra.ai/mcp` (Streamable HTTP) |
| Server / protocol | `FELPRA Trading Intelligence` `2.0.0`; protocol `2025-06-18` (also accepts `2024-11-05`, `2025-03-26`, `2025-11-25`, `2026-07-28`) |
| Auth | None on the free tier. Optional `X-API-Key` for Pro. Only `get_account_status` needs a connected account. |
| Free limits | 1,500 calls/day per IP, 60/minute (`X-RateLimit-*` headers on every response) |

The [FELPRA guide](https://felpra.ai/guide/) has the steps for each AI client, in Korean and English.
Send a user who asks how to connect there: menu names and plan requirements differ by client and
change.

## Clients with remote-MCP support

Claude.ai and ChatGPT connectors, Cursor, VS Code and other MCP clients connect by address: add a
custom connector / MCP server and paste the address above. The free tier needs no key.

## Clients that only start local servers

They need a small bridge between a local server and the remote address. A ready-made configuration to
copy is in the [Connect section](https://felpra.ai/#connect) of the FELPRA home page.

## No MCP at all

The same address answers plain JSON-RPC 2.0 over one HTTP POST, with no handshake. Send the method
`tools/call` with `params` holding the tool's `name` and its `arguments` (for example
`get_daily_brief` with empty arguments), and the headers `Content-Type: application/json`,
`Accept: application/json, text/event-stream` and a `User-Agent` that names your client.

The result is under `result.structuredContent` (and as a JSON string in `result.content[0].text`).
`tools/list` on the same address returns the tool surface with input schemas.

This route needs outbound network access from wherever the request is made. Hosted assistants often
have none — if the request is refused, do not retry by other means; tell the user to connect the
server as a connector instead.

## Clients that only support `search` / `fetch`

ChatGPT connectors and Deep Research use the two-tool shape: `search(query)` returns
`{id, title, url}` and `fetch(id)` returns the document. See W10 in `workflows.md`.
