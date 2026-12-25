# Directory submission materials

Materials for listing FELPRA in Anthropic's directory, prepared before submission. A person submits
them in the developer portal at <https://claude.ai/directory/manage>, signed in with a paid Claude
plan; nothing in this repository submits anything by itself. Checked against Anthropic's
documentation on 2026-11-30 (sources at the end). Where the portal differs from this file, the portal
is right.

Status labels:

- **Ready**: exists and was checked on 2026-11-30.
- **Draft**: text prepared here, to paste or choose in the portal.
- **Missing**: does not exist yet.

## Two submissions, in this order

1. **MCP connector**: the remote server `https://api.felpra.ai/mcp`. Anthropic's documentation asks
   for the server to be submitted as a connector even though the plugin references it.
2. **Plugin bundle**: the `plugins/felpra` folder of this repository, which holds the skill and
   points at the same server.

Submit both from the same Claude organization, so the portal can pair the two listings. The plugin's
`.mcp.json` and the connector use the same URL, so people who add both see one set of tools.

Before starting, open **Submissions** in the portal and check for earlier submissions of this server
or of an earlier repository. Continue, withdraw or delist those instead of creating a second listing
of the same server.

## 1. MCP connector

Submitted on 2026-12-07 with the values below (slug `felpra`). An automated scan asked for changes; the
server's tool descriptions were revised and the listing was resubmitted and published on 2026-12-08.

**Changed on the server since then (checked 2026-12-22).** The signal engine was stopped on 2026-12-11 and
the position map replaced it; since 2026-12-19 the free plan lists 17 tools, and the measured hit-rate
tables (`get_prediction_accuracy`, `get_signal_calibration`, `get_structure_calibration`,
`get_strategy_leaderboard`) are on the Pro plan. The first listing copy below is what was published on
2026-12-08, so its sentences about signal scores and hit rates are out of date. The updated copy under
[Listing copy](#listing-copy) and the 17-tool list were submitted as an edit on 2026-12-22. The published
listing stays as it is until a reviewer approves the edit.

**Changed again on 2026-12-25.** Trade history, paper-trading positions, decision logs, the strategy
leaderboard and bulk export are offered on no public plan any more, so the free plan lists 16 tools
(`get_trade_history` is gone). The edit submitted on 2026-12-22 still carries the 17-tool list and a
sentence about paper trades; see the note under the updated copy.

| Item | Status | Value |
|---|---|---|
| Server URL | Ready | `https://api.felpra.ai/mcp` (Streamable HTTP, HTTPS on port 443) |
| Tool annotations | Ready | 16 tools on the free tier (17 in the edit of 2026-12-22, 22 when first submitted). Every tool has a `title`, `readOnlyHint: true` and `destructiveHint: false` (also `idempotentHint: true`, `openWorldHint: false`). Names are at most 25 characters. |
| Authentication | Ready | No sign-in for 15 of the 16 tools. `get_account_status` asks for sign-in (OAuth 2.1 with PKCE). See [Authentication](#authentication). |
| Name | Draft | [Listing copy](#listing-copy) |
| One-liner | Draft | [Listing copy](#listing-copy) |
| Description | Draft | [Listing copy](#listing-copy) |
| Categories (1 to 5) | Draft | Finance; Data & analytics (or Research). Pick the closest from the portal's list. |
| Documentation URL | Ready | <https://felpra.ai/#connect> (how to connect, example questions and the tools they use). Install page for Claude: <https://felpra.ai/skill/>. Troubleshooting: the [plugin README](../plugins/felpra/README.md#troubleshooting). |
| Privacy policy URL | Ready | <https://felpra.ai/privacy> (effective 2026-12-25) |
| Terms | Ready | <https://felpra.ai/terms> |
| Support contact | Ready | contact@felpra.ai (mail for felpra.ai is routed through Cloudflare Email Routing) |
| Icon | Ready | The 512 × 512 PNG shown below, kept beside the plugin manifest. The connector listing uses the same picture from <https://felpra.ai/images/opt/logo-512-dark.png>. |
| URL slug | Draft | `felpra`. It cannot change after publication. |
| Use cases | Draft | [Use cases](#use-cases) |
| Company | Draft | [Company](#company) |
| Data handling | Draft | [Data handling](#data-handling) |
| Test & launch | Draft | [Test & launch](#test--launch) |
| Compliance (7 acknowledgments) | Draft | [Compliance](#compliance) |
| Allowed link URIs | Not needed | The server does not use `ui/open-link`. |
| Carousel screenshots | Not needed | The server is not an MCP App. |

![FELPRA listing icon, 512 × 512 PNG](../plugins/felpra/.claude-plugin/icon.png)

### Listing copy

Name (27 of 100 characters):

```text
FELPRA Trading Intelligence
```

One-liner (173 of 200 characters):

```text
Market regime context, signal scores and their measured hit rates for crypto, Korean and US stocks, with a prediction ledger anyone can recompute. Research data, not advice.
```

Description (1,750 of 2,000 characters):

```text
FELPRA is a public-beta market research server operated by an individual. It covers crypto (15-minute to daily bars), Korean and US stocks (5-minute to daily bars) and eight macro categories. Signal scores are recalculated every 5-15 minutes from live market prices; macro regimes update daily.

What you can ask:
- "How's the market today?" - regime, notable signals and yesterday's paper-trading outcomes (get_daily_brief)
- "What does FELPRA show for NVDA, Samsung Electronics or BTC?" - regime, signal score and the measured track record behind it (get_symbol_context)
- "Is the macro backdrop risk-on or risk-off?" (get_macro_context)
- "How accurate have the predictions been?" - hit rates against baselines, with sample sizes (get_prediction_accuracy, get_signal_calibration)
- "Was the record edited later?" - a daily SHA-256 chain over the macro regime predictions, with the raw rows to recompute it (get_ledger_integrity, get_resolved_predictions)

How to read the output: signal scores are internal ranking scores, not probabilities. Numbers come with the time of the data they describe and, where one exists, the measured past hit rate with its baseline and sample size. Positions, trades and P&L are paper trading: simulated fills at live market prices, not real money, before fees and taxes. Absolute prices are not served.

What it does not do: it gives no buy or sell recommendations, places no orders and moves no money or crypto. Every response carries a disclaimer and the fields is_investment_advice=false and data_classification=research_information_only. Past hit rates do not guarantee future results.

Access: no account, email or API key is needed. If a connect screen appears, choose "Connect free". All tools are read-only.
```

#### Updated copy (submitted for review on 2026-12-22)

One-liner (166 of 200 characters):

```text
Market regime context and per-symbol position map readings for crypto, Korean and US stocks, with a prediction ledger anyone can recompute. Research data, not advice.
```

Description (1,699 of 2,000 characters):

```text
FELPRA is a public-beta market research server operated by an individual. It covers crypto (15-minute to daily bars), Korean and US stocks (5-minute to daily bars) and eight macro categories. The position map is recalculated every 5-15 minutes from live market prices; macro regimes update daily.

What you can ask:
- "How's the market today?" - macro regime and, per market, how many symbols read up, down or neutral (get_daily_brief)
- "What does FELPRA show for NVDA, Samsung Electronics or BTC?" - four readings (timing, trend, swing, regime), each with the conditions behind it (get_symbol_context)
- "Is the macro backdrop risk-on or risk-off?" (get_macro_context)
- "What changed since yesterday?" - confirmed regime changes (get_regime_changes)
- "Was the record edited later?" - a daily SHA-256 chain over the macro regime predictions, with the raw rows to recompute it (get_ledger_integrity, get_resolved_predictions)

How to read the output: each reading is the result of a fixed indicator rule on one interval, not a probability or a forecast, and no hit rate has been published for it. Numbers come with the time of the data they describe. Trades are paper trading: simulated fills at live market prices, not real money, before fees and taxes. Absolute prices are not served.

What it does not do: it gives no buy or sell recommendations, places no orders and moves no money or crypto. Every response carries a disclaimer and the fields is_investment_advice=false and data_classification=research_information_only. Past results do not guarantee future results.

Access: no account, email or API key is needed. If a connect screen appears, choose "Connect free". All tools are read-only.
```

Since 2026-12-25 the sentence "Trades are paper trading: ..." in this copy no longer applies, because no
public plan serves trades. In the next edit, replace it with "Paper-trading records are not provided."

Use cases:

```text
Primary use cases: a daily overview of crypto, Korean and US markets; context for one symbol, sector or macro category; reading FELPRA's recorded macro predictions with their outcomes and recomputing the prediction ledger.
Before connecting: nothing - no account, plan or API key. If a FELPRA connect screen appears, choose "Connect free".
Data access: reads data only.
```

### Use cases

```text
Primary use cases: a daily overview of crypto, Korean and US markets; context for one symbol, sector or macro category; checking the measured accuracy of FELPRA's own predictions and recomputing its prediction ledger.
Before connecting: nothing - no account, plan or API key. If a FELPRA connect screen appears, choose "Connect free".
Data access: reads data only.
```

### Company

| Field | Value |
|---|---|
| Company name | FELPRA |
| Website | <https://felpra.ai> |
| Primary contact for review updates | contact@felpra.ai |

### Authentication

- **Authentication requirement:** *Required when the server asks.* The server answers without sign-in,
  and only `get_account_status` asks for it.
- **Authentication methods:** *OAuth sign-in*, with the default client setup: Claude registers itself
  through a Client ID Metadata Document, with dynamic registration as the fallback. Do not choose
  Anthropic-held client credentials; there is no client ID or secret to enter.
- Checked on 2026-11-30:
  - <https://api.felpra.ai/.well-known/oauth-authorization-server> has issuer
    `https://api.felpra.ai`, `client_id_metadata_document_supported: true`,
    `token_endpoint_auth_methods_supported: ["none"]`, `code_challenge_methods_supported: ["S256"]`
    and a registration endpoint.
  - <https://api.felpra.ai/oauth/protected-resource> names the resource `https://api.felpra.ai/mcp`.
  - Calling `get_account_status` without sign-in returns HTTP 401 with
    `WWW-Authenticate: Bearer resource_metadata="https://api.felpra.ai/oauth/protected-resource"`.
- The connect screen offers **Connect free**. It creates a free connection with no key, email or
  other personal details.

### Data handling

| Question | Answer |
|---|---|
| Whose API does the server use? | Our own. The server reads FELPRA's own database; FELPRA computes its values from market data it collects. One resource, `market://indicators/fear-greed` (also reachable through `fetch`), includes the public Crypto Fear & Greed Index from alternative.me. The server fetches it with no user data and caches it for 5 minutes. |
| Personal health data? | No. |
| Sponsored content? | No. FELPRA serves no advertisements, sponsored content or paid placements. |

### Test & launch

The portal asks for confirmation that every tool was run, through MCP Inspector or as a custom
connector in Claude. Run all 16 tools again on the day of submission. Do not put credentials in the
portal. These notes are safe to share with reviewers:

```text
1. Add https://api.felpra.ai/mcp as a custom connector. No account, email or API key is needed.
2. If the FELPRA connect screen opens, choose "Connect free" (shown as "무료로 연결 · Connect free"). It creates a free connection with no key or personal details.
3. All 16 listed tools work on the free plan. 15 work without any sign-in; get_account_status reports the plan of a connected session and asks for the connect step otherwise, by design.
4. Try: "How's the crypto market today?", "What does FELPRA show for NVDA?", "Check the integrity of FELPRA's prediction ledger."
No test account or Pro key is needed: no listed tool requires one.
```

If the portal offers a custom connector that is already added to Claude instead of the pasted URL,
make sure that connector was connected with **Connect free** and not with an API key, so that the
portal reads the free-plan tool list (16 tools).

### Compliance

The portal lists seven acknowledgments, and all seven are required. The basis for each:

| Acknowledgment | Basis |
|---|---|
| Directory guidelines | FELPRA follows the [Directory Terms](https://support.claude.com/en/articles/13145338-anthropic-software-directory-terms) and [Directory Policy](https://support.claude.com/en/articles/13145358-anthropic-software-directory-policy). Finance is a high-risk area under the Usage Policy. FELPRA gives research context and no advice or recommendations. Every response carries a disclaimer and `is_investment_advice=false`. |
| First-party API usage | The server runs on FELPRA's own domain (`api.felpra.ai`) and reads FELPRA's own data. The one public index it includes is listed under [Data handling](#data-handling). |
| Financial transactions | See the paragraph below. |
| AI media generation | None. No tool generates images, video or audio. |
| Prompt injection | Each tool description says what the tool returns and when it applies (revised on 2026-12-08: sentences about call order and about how to present results were removed). No description contains hidden or encoded text, tells Claude to call software outside FELPRA, or discourages it from using other tools. |
| Conversation data collection | Tools take only the arguments they need: symbols, markets, intervals, dates, limits and keywords. The five context tools no longer list the optional `question` text (removed from the tool list on 2026-12-08); the server still accepts it from a client that holds an older tool list, does not keep its text, and at most records its length. The server reads no memory, chat history or user files and builds no user profiles. Request records are kept as the [privacy policy](https://felpra.ai/privacy) states. |
| Public documentation | <https://felpra.ai/#connect>, <https://felpra.ai/skill/>, the [privacy policy](https://felpra.ai/privacy), the [terms](https://felpra.ai/terms) and the [plugin README](../plugins/felpra/README.md). |

**Financial transactions.** FELPRA has no function that places orders, moves money, cryptocurrency or
other assets, connects to brokerage, exchange or wallet accounts, or takes payments. All 16 tools are
read-only (`readOnlyHint: true`, `destructiveHint: false`). They return computed market context:
regimes, position map readings and a ledger of macro regime predictions. It provides
no positions, trades or P&L. FELPRA's own paper trading is a simulation, and no order goes to any
broker or exchange. Crypto is one of the three markets the data covers, as context only.
FELPRA holds no keys, wallets or assets and cannot transfer anything. Every response carries a
disclaimer and the fields `is_investment_advice=false` and
`data_classification=research_information_only`.

## 2. Plugin bundle

| Item | Status | Value |
|---|---|---|
| Repository | Ready | <https://github.com/felpra-ai/felpra-skills> (public) |
| Plugin path | Ready | `plugins/felpra`. Only that folder is submitted. The portal does not accept scripts from organizations that are not Verified, so the maintainer scripts in `tools/` stay outside it. |
| Branch or tag | Ready | Leave empty to follow the default branch, `main`. |
| GitHub connection | Missing | Connect GitHub on claude.ai in the submitting organization with an account that can push to the repository. Setting up the push webhook needs admin access to the repository. |
| `plugin.json` | Ready | `felpra` 1.3.7: `displayName`, `description`, `author`, `homepage`, `repository`, `license`, `icon`, `privacyPolicyUrl`, `termsOfServiceUrl` |
| README | Ready | [plugins/felpra/README.md](../plugins/felpra/README.md): what it does, how to use it, what data is sent and where, install, troubleshooting. Far more than the 40 words required outside code blocks. |
| License | Ready | [LICENSE](../plugins/felpra/LICENSE) (MIT, the same text as the repository's) and `"license": "MIT"` in `plugin.json` |
| Local validation | Ready | `claude plugin validate --strict plugins/felpra` and `claude plugin validate --strict --profile directory plugins/felpra` pass (Claude Code 2.1.332). The portal's **Validate** runs more checks than these. |
| Skill matches the live server | Ready | `python3 tools/check_drift.py` exits 0. Version 1.1.0 (2026-11-30) brought the skill up to that day's server update (`get_resolved_predictions` `resolved_day` and `format`, `get_signals` `bias_filter`, and the response fields that came with them); 1.2.0 (2026-12-01) to that day's update (`get_regime_changes`, track-record windows, the pre-registered skill test and the skill-cell bounds — apart from the new tool, response fields only, so the drift check alone does not show them); 1.2.1 to the 2026-12-03 update (the signal judgment horizon, the confidence definitions and frozen-input labels — response fields only); 1.3.0 to the 2026-12-04 update (`get_macro_context` `instrument`, the global summary's `overall_basis` and `validation.scope` in compact views — apart from the new parameter, response fields only) and to the server's instruction to call `get_system_card` first; 1.3.2 (2026-12-07) moved the plugin into `plugins/felpra` and left the skill text as it was; 1.3.3 (2026-12-08) to that day's update (the five context tools no longer list `question`, and tool descriptions were reworded — the skill's quote of the `get_system_card` description follows the new text); 1.3.4 (2026-12-22) to the position map that replaced the signal engine on 2026-12-11 and to the 17-tool free plan of 2026-12-19 (the skill no longer routes questions to the hit-rate tables, which are Pro tools). Run the check again on the day of submission. 1.3.5 and 1.3.6 (2026-12-22) only reword: commands and setup steps left the plugin folder, and no rule or recipe changed. 1.3.7 (2026-12-25) follows that day's update: `get_trade_history` and the other paper-trading records left every public plan (16 free tools), and the pricing and key pages moved to felpra.ai. |
| Data handling answers | Draft | [Data handling answers](#data-handling-answers) |
| Contact email | Draft | contact@felpra.ai |
| Acknowledgments (4) | Read in the portal | The portal shows them on the Compliance step. |
| How new versions arrive | Draft | *GitHub push webhook* (the default). The directory also checks on a schedule. |
| Auto-publish | Draft | Leave off. Under the default publish setting, an Anthropic reviewer publishes each version after you select **Publish**. |

### Data handling answers

| Question | Answer |
|---|---|
| Does the plugin read or store personal data? | No. The plugin is a skill (instructions for Claude) and a reference to one remote MCP server. It reads no files, memory or chat history and stores nothing on the user's device. The server it calls receives each request's IP address and user-agent, which the [privacy policy](https://felpra.ai/privacy) covers. |
| Does it send data to services other than its declared connectors? | No. Its only network destination is the declared server, `https://api.felpra.ai/mcp`. The server receives the tool arguments Claude sends: symbols, markets, keywords, limits and, on five tools, an optional short question whose text is not kept. FELPRA does not serve prices, so for a price question the skill tells Claude to use the web or market-data tools the user already has. Those requests go wherever those tools send them, not through this plugin. |
| How long does it keep data? | The plugin keeps nothing. The server keeps identifying request fields (such as IP address, session key and user-agent) for up to 90 days, then replaces them irreversibly or deletes them. It keeps the responses it sent for up to 90 days after they were last sent, keeps server logs (with IP addresses masked) for up to 90 days, and deletes database backups within about four weeks. Details: [privacy policy](https://felpra.ai/privacy), sections 02 to 04. |
| Is it intended for people under 18? | No. It is market research data for adults. The privacy policy states that the service is not directed at children under 14 and does not knowingly collect their information. |

### Notes for review

- **What the plugin runs.** Nothing on the user's machine: there are no hooks, commands, agents or
  local servers. It contains one skill and one remote MCP server entry with a fixed `https://` URL.
- **Maintainer scripts.** The scripts in `tools/` are for maintainers. They are outside the
  submitted folder (`plugins/felpra`), and the plugin never runs them. `build_zip.py` writes `dist/`.
  `check_drift.py` calls `initialize` and `tools/list` on `https://api.felpra.ai/mcp`.
  `stage_site.py` copies a build into a local checkout of the felpra.ai site. The repository README
  describes all three.
- **Evaluation cases.** `plugins/felpra/skills/felpra-trading-intelligence/evals/` holds test cases
  for `claude plugin eval`. They are plain text and stay out of the skill ZIP offered on felpra.ai.
- **Payments.** The skill's reference file on quotas mentions x402, a pay-per-call protocol. It
  records that x402 is not live on FELPRA and tells Claude not to send payment headers. If a metered
  mode is ever enabled, the skill requires the user to agree to a price ceiling before any paid call.
  The server has no payment endpoint.

## 3. After submitting

- **Connector.** Track the status in the portal. An *Approved* connector is not live until someone
  who can edit the listing selects **Publish**. Listing edits go through review. The slug is
  permanent. Delisting and other changes go by email to mcp-review@anthropic.com.
- **Plugin.** Each new commit on `main` is validated and security-scanned. A passing version goes
  live when it is published: select **Publish**, and under the default setting an Anthropic reviewer
  then publishes it. Raise `version` in
  `plugin.json` and `metadata.version` in `SKILL.md` with every release, as the README's release
  steps say. The directory's automatic check has refused every version since 1.3.3
  ("commands in the plugin's text"). Version 1.3.5 (2026-12-22) moved the commands, setup steps and
  settings file names out of the plugin folder, and `README.md` and `connect.md` then passed.
  `SKILL.md` and `references/tools-catalog.md` were still refused in 1.3.5 and 1.3.6, although they
  hold no command, variable or character code; the portal names the files but not the text. The
  portal says that the check matches words, can flag harmless text, and that an appeal is the way to
  say so. A new commit on `main` closes an open appeal, so push nothing while one is open.
  Keep commands, setup steps, package managers, `$` variables, command-line options and settings
  file names out of every file under `plugins/felpra/`; they belong in the repository README and on
  <https://felpra.ai/guide/>. The local `claude plugin validate` advises adding an install line to
  the plugin README; leave it out.
- **Pairing.** When both listings exist in the same organization, pair the plugin with the connector
  in the portal.
- **Material changes.** The Directory Policy (3H) asks developers to tell Anthropic about material
  changes to functionality, tool descriptions, data practices or endpoints after listing.

## Sources (read on 2026-11-30)

- [Publish to the directory](https://claude.com/docs/directory/publish)
- [Plugin pre-submission checklist](https://claude.com/docs/plugins/pre-submission-checklist) and
  [Submit your plugin](https://claude.com/docs/plugins/submit)
- [Connector pre-submission checklist](https://claude.com/docs/connectors/building/review-criteria)
  and [Submit a connector to the directory](https://claude.com/docs/connectors/building/submission)
- [Track your directory submission](https://claude.com/docs/directory/submission-status),
  [Manage your directory listing](https://claude.com/docs/connectors/building/managing-your-listing)
  and [Manage your listing after publishing](https://claude.com/docs/connectors/building/after-publishing)
- [Anthropic Software Directory Policy](https://support.claude.com/en/articles/13145358-anthropic-software-directory-policy)
  (dated 2026-10-27)
