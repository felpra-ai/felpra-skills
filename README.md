# FELPRA Trading Intelligence — agent skill and MCP connector

This repository holds two parts that work together:

- the **`felpra-trading-intelligence` skill**, written in the open
  [Agent Skills](https://agentskills.io/specification) format (a folder with a `SKILL.md`). It tells
  an AI agent when to call FELPRA, which tool to call, and how to quote the results honestly. Any
  agent that supports skills can use it.
- the **FELPRA MCP connector** at `https://api.felpra.ai/mcp`, a read-only remote server.

For Claude, the repository is also a plugin that installs both at once.

FELPRA is a public beta service run by an individual. It gives context, not conclusions.

## What it does

FELPRA covers crypto, Korean stocks, US stocks and eight macro categories. It provides:

- market regime, signal bias and lead-lag context, computed from live market data;
- its own measured track record: past hit rates with their baselines and sample sizes,
  calibration, and a daily hash chain over its macro regime predictions that anyone can recompute.

With the skill, the agent:

- makes the fewest FELPRA calls the question needs;
- quotes a hit rate only together with its baseline and sample size;
- dates each number by the data's own timestamp, not by the time you asked;
- reports an empty result as empty instead of filling the gap;
- ends the answer with a one-line disclaimer.

FELPRA does **not** provide absolute prices, buy or sell advice, or order placement. Positions,
trades and P&L are paper trading (simulated, not real money). Nothing here is investment advice.
The current track record, including its weak spots, is reported live by the `get_system_card` tool;
this README does not quote numbers that change.

## How to use it

After installing, ask in your own words, for example:

- "오늘 장 어때?" ("How's the market today?")
- "Why does NVDA read bearish?"
- "Is the track record tamper-evident?"

## What data is sent, and where

- To answer, the agent calls FELPRA tools with the symbols, markets and keywords from your question.
  Those calls go to `https://api.felpra.ai/mcp`. The skill and the plugin contact no other service.
- The free tier needs no account or key. It allows 1,500 calls per day per IP address and 60 per
  minute.
- Some tools take an optional `question` text that FELPRA uses only for service analytics. The skill
  does not put personal information in it.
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
2. **Add the skill.** Download `felpra-trading-intelligence.zip` from <https://felpra.ai/skill> and
   unzip it where your agent loads skills, keeping the `felpra-trading-intelligence/` folder with its
   `SKILL.md`, or copy `skills/felpra-trading-intelligence/` from this repository.
3. **Ask** "오늘 장 어때?" ("How's the market today?"). The skill decides which FELPRA tool to call.

Where your agent keeps skills is in its own documentation. An agent that supports only MCP can use
the connector without the skill.

### Claude (web, desktop, mobile)

1. **Connect the connector.** In **Customize > Connectors**, click **+ Add** → **Add custom
   connector**. Enter a name (for example `FELPRA`) and the URL `https://api.felpra.ai/mcp`. The free
   tier needs no sign-in.
2. **Add the skill.** Download `felpra-trading-intelligence.zip` from <https://felpra.ai/skill>. In
   **Customize > Skills**, click **+** → **Create skill** → **Upload a skill**, and choose the ZIP.
3. **Turn the skill on** and ask "오늘 장 어때?".

Menu names change with product updates. For the current steps, and for which plans and settings
(such as code execution) skills need, see Anthropic's help:
[Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) ·
[Custom connectors using remote MCP](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp).

### Claude Code

```bash
claude plugin marketplace add felpra-ai/felpra-skills
claude plugin install felpra@felpra
```

The connector and the skill are installed together. Claude Code 2.1.292 or later can also do it in
one line:

```bash
claude plugin install felpra --marketplace felpra-ai/felpra-skills
```

To update later, run `claude plugin update felpra@felpra`.

### Add by repository URL (claude.ai)

In **Customize > Plugins**, choose **Add > Add marketplace** and enter
`https://github.com/felpra-ai/felpra-skills`. Then install **felpra** from that marketplace.

## Troubleshooting

- **The agent answers without calling FELPRA.** Check that the FELPRA connector is enabled for the
  conversation and that the skill is loaded (in the Claude apps, turned on). Then ask about a
  market, a symbol or FELPRA's track record.
- **A FELPRA connect screen appears.** Choose **Connect free**. It needs no account, email or API
  key. Only the `get_account_status` tool needs this step; the other tools work without it.
- **A rate-limit error.** The free tier allows 1,500 calls per day per IP address and 60 per minute.
  The error message says how many seconds to wait before retrying.
- **Part of an answer is missing.** FELPRA reports missing data as missing instead of filling it in.
  Responses that leave something out list it under `gaps`, with a reason such as stale or
  unavailable data.
- **Anything else.** Email contact@felpra.ai and include the `request_id` that comes with every
  response, so the request can be found.

## Repository layout

```text
.claude-plugin/plugin.json        plugin manifest
.claude-plugin/marketplace.json   marketplace catalog (this repository is its own marketplace)
.mcp.json                         the remote MCP server
skills/felpra-trading-intelligence/
    SKILL.md, references/         the skill
    evals/                        test cases for `claude plugin eval` (left out of the ZIP)
assets/                           listing icon
docs/                             directory submission materials
tools/                            build, drift-check and site scripts (see below)
```

## For maintainers

Build the skill ZIP that people download for claude.ai or another agent (Python 3.8 or later,
standard library only):

```bash
sh tools/build_zip.sh
```

It writes `dist/felpra-trading-intelligence-<version>.zip`, `dist/felpra-trading-intelligence.zip`
and `dist/SHA256SUMS`, and fails if the ZIP layout is wrong or if the version in `plugin.json`
differs from `metadata.version` in `SKILL.md`. The build is reproducible: the same commit gives the
same SHA-256 on any machine, whatever its Git line-ending settings.

Check the skill against the live server before releasing the skill or deploying the MCP server:

```bash
python3 tools/check_drift.py
```

It calls `tools/list` on `https://api.felpra.ai/mcp` (`initialize` and `tools/list` are protocol
calls and do not count against the daily quota) and makes two comparisons:

- against `tools/tools_list_baseline.json`, the tools/list snapshot this version of the skill was
  written against: tool names, parameter names and types, required parameters, enum values and the
  read-only annotations must match exactly;
- against `skills/felpra-trading-intelligence/references/tools-catalog.md`: every tool needs a
  section, and its required parameters and enum values must be written there.

It exits 0 when both match, 1 with a list of differences, and 2 if it could not run. It never edits
the skill, and it does not compare description text. In a server deployment pipeline, run it
against the new build before it goes live, with `--url https://staging.example/mcp` or with a saved
reply via `--tools-json tools-list.json`. After the skill has been updated for a server change,
`--update-baseline` rewrites the snapshot (and nothing else).

Release steps:

1. Change the skill, then raise `version` in `.claude-plugin/plugin.json` and `metadata.version` in
   `SKILL.md` together. Without a version bump, `claude plugin update` reports the plugin as current
   and users keep the old copy.
2. Run `claude plugin validate --strict .`, `sh tools/build_zip.sh` and `python3 tools/check_drift.py`.
3. Push, tag the release with `claude plugin tag --push .`, then publish on felpra.ai/skill:
   `python3 tools/stage_site.py /path/to/site` (a checkout of the felpra.ai site) copies the ZIPs into
   its `skill/` folder (earlier pinned ZIPs stay), rewrites `SHA256SUMS`, writes the source of
   `/skill/SKILL.md` and updates the version, date, SHA-256 and tag shown on `skill/index.html`.
   Review the site's diff, then commit and push the site.
4. Never rename the plugin (`felpra`).

## License

MIT — see [LICENSE](LICENSE).
