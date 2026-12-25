# FELPRA Trading Intelligence — agent skill and MCP connector

This plugin holds two parts that work together:

- the **`felpra-trading-intelligence` skill**, written in the open
  [Agent Skills](https://agentskills.io/specification) format (a folder with a `SKILL.md`). It tells
  an AI agent when to call FELPRA, which tool to call, and how to quote the results honestly. Any
  agent that supports skills can use it.
- the **FELPRA MCP connector** at `https://api.felpra.ai/mcp`, a read-only remote server.

For Claude, this folder is a plugin that holds both.

FELPRA is a public beta service run by an individual. It gives context, not conclusions.

## What it does

FELPRA covers crypto, Korean stocks, US stocks and eight macro categories. It provides:

- market regime and lead-lag context, computed from live market data;
- a position map: for each symbol, four independent readings (timing, trend, swing, regime), each made
  by a fixed indicator rule on its own interval. FELPRA has not published a hit rate for them yet;
- a ledger of its macro regime predictions, each recorded before its outcome is known, with a daily
  hash chain that anyone can recompute.

With the skill, the agent:

- makes the fewest FELPRA calls the question needs;
- gives the four readings as they are, without adding them into one verdict or implying a hit rate;
- dates each number by the data's own timestamp, not by the time you asked;
- reports an empty result as empty instead of filling the gap;
- ends the answer with a one-line disclaimer.

FELPRA does **not** provide absolute prices, buy or sell advice, or order placement, and it does not
provide its paper-trading records (positions, trades and P&L). Nothing here is investment advice.
Measured hit-rate tables are part of the Pro plan; the skill needs only the free plan. This README does
not quote numbers that change.

## How to use it

Once FELPRA is connected, ask in your own words, for example:

- "오늘 장 어때?" ("How's the market today?")
- "Why does NVDA read down on the daily?"
- "Was the prediction ledger edited later?"

## What data is sent, and where

- To answer, the agent calls FELPRA tools with the symbols, markets and keywords from your question.
  Those calls go to `https://api.felpra.ai/mcp`. The skill and the plugin contact no other service.
- The free tier needs no account. It allows 1,500 calls per day per IP address and 60 per minute.
- The tools take only what they need to build a response: symbols, markets, intervals, dates, limits
  and keywords. No tool asks for the full text of your question.
- FELPRA does not serve prices. When you ask for a price, the skill has the agent use the web or
  market-data tools you already have, so that part of the question goes wherever those tools send it.
- [Privacy policy](https://felpra.ai/privacy) · [Terms](https://felpra.ai/terms) · Contact:
  contact@felpra.ai

FELPRA is a public beta with no SLA.

## Setting it up

The [FELPRA guide](https://felpra.ai/guide/) has the steps for each AI client, in Korean and English.
The [skill page](https://felpra.ai/skill/) offers the skill on its own, for any client that supports
skills. A client that supports only MCP can use the connector without the skill.

## Troubleshooting

- **The agent answers without calling FELPRA.** Check that the FELPRA connector is enabled for the
  conversation and that the skill is loaded (in the Claude apps, turned on). Then ask about a
  market, a symbol or FELPRA's prediction ledger.
- **A FELPRA connect screen appears.** Choose **Connect free**. It is free and asks for no account or
  email. Only the `get_account_status` tool needs this step; the other tools work without it.
- **A rate-limit error.** The free tier allows 1,500 calls per day per IP address and 60 per minute.
  The error message says how many seconds to wait before retrying.
- **Part of an answer is missing.** FELPRA reports missing data as missing instead of filling it in.
  Responses that leave something out list it under `gaps`, with a reason such as stale or
  unavailable data.
- **Anything else.** Email contact@felpra.ai and include the `request_id` that comes with every
  response, so the request can be found.

## What is in this folder

- the plugin manifest and the listing icon;
- one entry for the remote FELPRA server;
- the skill: `SKILL.md`, its reference files, and test cases for it.

The plugin runs nothing on your machine. It holds only text files, the icon and the address of that
one remote server.

## License

MIT — see [LICENSE](LICENSE).
