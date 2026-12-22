# FELPRA Trading Intelligence — agent skill and MCP connector

This plugin holds two parts that work together:

- the **`felpra-trading-intelligence` skill**, written in the open
  [Agent Skills](https://agentskills.io/specification) format (a folder with a `SKILL.md`). It tells
  an AI agent when to call FELPRA, which tool to call, and how to quote the results honestly. Any
  agent that supports skills can use it.
- the **FELPRA MCP connector** at `https://api.felpra.ai/mcp`, a read-only remote server.

For Claude, this folder is a plugin that installs both at once.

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

FELPRA does **not** provide absolute prices, buy or sell advice, or order placement. Positions,
trades and P&L are paper trading (simulated, not real money). Nothing here is investment advice.
Measured hit-rate tables are part of the Pro plan; the skill needs only the free plan. This README does
not quote numbers that change.

## How to use it

After installing, ask in your own words, for example:

- "오늘 장 어때?" ("How's the market today?")
- "Why does NVDA read down on the daily?"
- "Was the prediction ledger edited later?"

## What data is sent, and where

- To answer, the agent calls FELPRA tools with the symbols, markets and keywords from your question.
  Those calls go to `https://api.felpra.ai/mcp`. The skill and the plugin contact no other service.
- The free tier needs no account or key. It allows 1,500 calls per day per IP address and 60 per
  minute.
- The tools take only what they need to build a response: symbols, markets, intervals, dates, limits
  and keywords. No tool asks for the full text of your question.
- FELPRA does not serve prices. When you ask for a price, the skill has the agent use the web or
  market-data tools you already have, so that part of the question goes wherever those tools send it.
- Privacy policy: <https://felpra.ai/privacy> · Terms: <https://felpra.ai/terms> ·
  Contact: contact@felpra.ai

FELPRA is a public beta with no SLA.

## Install

### Any agent that supports skills

1. **Connect the server.** Add `https://api.felpra.ai/mcp` to your agent as a remote MCP server
   (Streamable HTTP). The free tier needs no key. If your agent only starts local MCP commands,
   bridge the URL as [connect.md](skills/felpra-trading-intelligence/references/connect.md) shows.
2. **Add the skill.** Copy the [`felpra-trading-intelligence`](skills/felpra-trading-intelligence/)
   folder (the one that holds `SKILL.md`) to the place your agent loads skills from. The same folder
   is offered as a ZIP file at <https://felpra.ai/skill>.
3. **Ask** "오늘 장 어때?" ("How's the market today?"). The skill decides which FELPRA tool to call.

Where your agent keeps skills is in its own documentation. An agent that supports only MCP can use
the connector without the skill.

### Claude (web, desktop, mobile)

1. **Connect the connector.** In **Customize > Connectors**, click **+ Add** → **Add custom
   connector**. Enter a name (for example `FELPRA`) and the URL `https://api.felpra.ai/mcp`. The free
   tier needs no sign-in.
2. **Add the skill.** Get the skill ZIP file from <https://felpra.ai/skill>. In
   **Customize > Skills**, click **+** → **Create skill** → **Upload a skill**, and choose that file.
3. **Turn the skill on** and ask "오늘 장 어때?".

Menu names change with product updates. For the current steps, and for which plans and settings
(such as code execution) skills need, see Anthropic's help:
[Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) ·
[Custom connectors using remote MCP](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp).

### Claude Code

In Claude Code 2.1.292 or later, type this line in the prompt box:

```text
/plugin install felpra --marketplace felpra-ai/felpra-skills
```

The connector and the skill are added together. On an earlier version, open the `/plugin` menu, add
the marketplace `felpra-ai/felpra-skills` and pick **felpra** there.

### Add by repository address (claude.ai)

In **Customize > Plugins**, choose **Add > Add marketplace**, enter the address of this repository
(`felpra-ai/felpra-skills` on GitHub) and pick **felpra** from that marketplace.

## Troubleshooting

- **The agent answers without calling FELPRA.** Check that the FELPRA connector is enabled for the
  conversation and that the skill is loaded (in the Claude apps, turned on). Then ask about a
  market, a symbol or FELPRA's prediction ledger.
- **A FELPRA connect screen appears.** Choose **Connect free**. It needs no account, email or API
  key. Only the `get_account_status` tool needs this step; the other tools work without it.
- **A rate-limit error.** The free tier allows 1,500 calls per day per IP address and 60 per minute.
  The error message says how many seconds to wait before retrying.
- **Part of an answer is missing.** FELPRA reports missing data as missing instead of filling it in.
  Responses that leave something out list it under `gaps`, with a reason such as stale or
  unavailable data.
- **Anything else.** Email contact@felpra.ai and include the `request_id` that comes with every
  response, so the request can be found.

## What is in this folder

```text
.claude-plugin/                   plugin manifest and listing icon
.mcp.json                         the remote MCP server
skills/felpra-trading-intelligence/
    SKILL.md, references/         the skill
    evals/                        test cases for the skill (left out of the ZIP)
```

The plugin runs nothing on your machine: it has no hooks, commands, agents or local servers. The
build and check scripts that maintainers use are kept outside this folder, in the
[repository](https://github.com/felpra-ai/felpra-skills).

## License

MIT — see [LICENSE](LICENSE).
