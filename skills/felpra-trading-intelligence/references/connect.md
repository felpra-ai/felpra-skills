# Connecting to FELPRA

Read this when the FELPRA tools are not available in the session, or when a user asks how to set the
server up. None of it is needed to answer a market question once the tools are connected.

| | |
|---|---|
| Endpoint | `https://api.felpra.ai/mcp` (Streamable HTTP) |
| Server / protocol | `FELPRA Trading Intelligence` `2.0.0`; protocol `2025-06-18` (also accepts `2024-11-05`, `2025-03-26`, `2025-11-25`, `2026-07-28`) |
| Auth | None on the free tier. Optional `X-API-Key` for Pro. Only `get_account_status` needs a connected account. |
| Free limits | 1,500 calls/day per IP, 60/minute (`X-RateLimit-*` headers on every response) |

## Clients with remote-MCP support

Claude.ai and ChatGPT connectors, Cursor, VS Code and other MCP clients connect by URL: add a custom
connector / MCP server and paste the endpoint. No key is required.

## Clients without remote-MCP support

Bridge through `mcp-remote` (for example Claude Desktop):

```json
{ "mcpServers": { "felpra": { "command": "npx", "args": ["-y", "mcp-remote", "https://api.felpra.ai/mcp"] } } }
```

## No MCP at all

The same endpoint answers plain JSON-RPC over one HTTP POST, with no handshake:

```bash
curl -s https://api.felpra.ai/mcp -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' -H 'User-Agent: MyAgent/1.0' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_daily_brief","arguments":{}}}'
```

The result is under `result.structuredContent` (and as a JSON string in `result.content[0].text`).
`tools/list` on the same endpoint returns the tool surface with input schemas.

This route needs outbound network access from wherever the command runs. Sandboxed assistants often
have none — if the request is refused, do not retry by other means; tell the user to connect the
server as a connector instead.

## Clients that only support `search` / `fetch`

ChatGPT connectors and Deep Research use the two-tool shape: `search(query)` returns
`{id, title, url}` and `fetch(id)` returns the document. See W10 in `workflows.md`.
