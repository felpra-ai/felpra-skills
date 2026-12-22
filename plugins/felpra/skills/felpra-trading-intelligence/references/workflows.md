# Workflows — minimum tool chains per question

Each recipe is the smallest chain that answers the question well. Budgets are calls, not effort:
a second call that re-serves the same cache costs quota, latency and context without changing the
answer. Everything below runs on the free plan (17 tools, 1,500 calls/day).

Budgets count the calls a recipe needs. They exclude the conversation's opening `get_system_card`
call: make it once, before the first recipe, and reuse the card rather than calling it per question
(SKILL.md, "Before the first call"). Braces in the answer skeletons are slots to fill from the live
response — this file carries no figures to quote.

| Question | Recipe | Calls |
|---|---|---|
| "How's the market today?" / "오늘 장 어때" | W1 | 1 |
| "What about X / what's the signal on X?" | W2 | 1 |
| "Which stocks read up on the daily?" | W2b | 1 |
| "Why does X read up / down?" | W3 | 1 |
| "Which sectors are rotating?" / "How are semis?" | W4 | 1–2 (one named sector: 1) |
| "Is the macro backdrop risk-on?" | W5 | 1–2 |
| "Why is the global backdrop risk-off?" | W5 | 1 |
| "Does copper lead X?" / "구리가 삼성전자에 영향 줘?" | W5b | 1 (+1) |
| "What does that news mean for markets?" | W6 | 1–2 |
| "예측 잘 맞아?" / "Is your record real / tamper-proof?" | W7 | 1–3 |
| "How did the paper trades do?" / "Where did they lose?" | W8 | 1 |
| "What are you predicting right now?" | W9 | 1 |
| ChatGPT connector / Deep Research | W10 | 2 |
| "Should I buy X?" / "What's X trading at?" | W11 | 1 (or 0) |
| "What changed since yesterday?" / "어제랑 뭐가 달라졌어?" | W12 | 1 (+1) |

Rule of thumb per extra call: name the part of the question the first response left open. If you
cannot, stop at one.

---

## W1 — Market briefing (1 call)

```json
{"market": "all", "view": "compact"}          // or "crypto" / "kr_stock" / "us_stock"
```
`get_daily_brief`. Everything read below is in the compact view; use `view: "full"` only when the
user asks how a figure is computed.

Read in this order:

1. `meta.basis_by_market` and `meta.current_basis_by_market.{market}.decision_at` — `last_session`
   means that market is closed and its counts describe the last session, not now. Say which. For an
   open market the decision time is the stamp (`data_as_of` is `null` for counts by design); for a
   closed one it is only when the cycle ran, and the session's date is in
   `full_data.yesterday_trades.by_market.{market}.market_status.last_session.date`.
2. `full_data.macro_regime` — `regime`, `regime_signed`, `as_of`, `stale`. `regime_score` is a 0.5–1
   strength of label agreement, not a probability; a `null` regime with `unavailable_reason` means the
   macro layer is out of date — say so.
3. `full_data.position_map_by_market.{market}.breadth` — for each role, how many symbols read `UP`,
   `DOWN`, `NEUTRAL` and `INSUFFICIENT`, with the role's interval in `meta.role_intervals`. This is
   the cross-section. Give one or two roles per market, not all four for all three: the daily
   `regime` role for the slow picture, a shorter one for today. If a role you leave out leans much
   harder than those (say, most of a market's symbols one way), mention it. Keep `INSUFFICIENT` in the
   line — in crypto it can be most of the symbols.
4. `full_data.active_predictions_count` — macro regime forecasts on record before their outcome.

`top_ranked_signals`, `last_session_signals` and `market_breadth` belonged to the stopped signal
engine and are empty (`gaps`, `reason: "engine_retired"`). `yesterday_trades` shows zeros with
`status: "not_served"`: missing data, not a day without trades, so leave the counts out. FELPRA
publishes no ranked list of symbols; do **not** build one of your own from the counts or from other
calls.

`summary_for_user` holds the same content as templated Korean prose (the full view repeats it as
`narrative`): a cross-check, not text to paste. The brief does not carry a market's structure regime;
that is `get_market_context`, and only if asked.

Answer skeleton:

> As of {macro_regime.as_of, local time}: engine global macro regime {regime} ({regime_signed}).
> Position map, number of symbols per reading — crypto (cycle {decision_at}): daily regime role {UP} up
> / {DOWN} down / {NEUTRAL} neutral / {INSUFFICIENT} not enough evidence of {symbols}; KR {…}; US, as
> of the last session, {…}. These are fixed indicator rules per interval; FELPRA publishes no hit rate
> for them yet. {active_predictions_count} macro forecasts are on record. {disclaimer}

## W2 — One symbol (1 call)

```json
{"symbol": "BTC", "market_id": "crypto", "view": "compact"}
```

`get_symbol_context`. Prefer tickers or KRX codes over names (`삼성` → 8 candidates). Read
`headline[0].claim` first — a complete sentence with the four roles, their intervals, the cycle time
and the basis. Then:

- `position_map.roles[]` — per role: `role`, `interval`, `evidence_state`, `direction`,
  `conditions[]`, `bar.state`. Check `evidence_state` before `direction`: an `INSUFFICIENT` role shows
  `direction: "NEUTRAL"` and must be reported as "not enough evidence", with its `path_reason` in
  plain words (`forming_not_received` = the current bar has not arrived).
- `meta.current_basis` — `data_as_of`, `decision_at`, `basis`. `last_session` = market closed, roles
  read from the last session's confirmed bars.
- `self.change.change_pct` with `change_basis` and `as_of`; `self.market_regime`;
  `self.global_macro_regime`.
- `gaps[]` for what is missing. `self.signal` is `null` with `engine_retired`: expected.

How to say it:

- State each role with its interval: "15-minute timing up, 30-minute trend neutral, 4-hour swing down,
  daily regime neutral". Do not sum them into one direction.
- `forming` bars can still change the reading before they close. Say "so far" for them.
- `self.change.change_since` is the start of the change; `change_basis` only names its kind.
- `self.change.change_pct` is measured against the previous daily close, so just after a day boundary
  (crypto: the KST day boundary, `close_basis`) it sits near zero by construction.
  `change_window_minutes` says how many minutes it covers. When the response adds `change_note` and
  `prev_day_change_pct`, give that figure under its own label rather than a near-zero one. Always give
  the change with its `as_of` and `change_basis`, and do not read a flat number as "nothing happened".

If `resolution.status` is `ambiguous`, either call once more with the candidate whose `call` string
matches the user's intent, or ask which of the named candidates was meant. If `not_covered`, say the
symbol is not tracked; do not fall back to a web price inside a FELPRA answer.

Answer skeleton:

> {symbol}, as of {data_as_of, local time} ({basis}): {interval} timing {…}, {interval} trend {…},
> {interval} swing {…}, daily regime {…}. {One sentence naming a disagreement, if any.} Change
> {change_pct}% since {change_since, local time}. {market} structure regime {…}; global macro {…}. These are fixed
> indicator rules with no published hit rate — context, not a forecast. {disclaimer}

## W2b — Which symbols read a given way (1 call)

```json
{"market_id": "kr_stock", "interval": "1d", "bias_filter": "positive", "limit": 50}
```

`get_signals`. `interval` picks the role (its interval in that market) and `bias_filter` the state:
`positive` = `UP`, `neutral` = `NEUTRAL`, `negative` = `DOWN`. Pass both; without `interval` the rows
are not filtered. Read `full_data.position_map`: `filters` (what was applied), `total_available`,
`returned`, `rows[]{symbol, timing, trend, swing, regime}`. The order is alphabetical (`order`), so
"the first five" are not the strongest five — say how many match and that the list is unranked. For a
long list give the count and about twenty names, and offer the rest. A closed market's response has no
session date (`data_as_of` is `null`): write "as of the last session".
`signals[]` belongs to the stopped engine and is empty; `min_score`, `min_confidence` and
`action_filter` act only on it.

## W3 — Why a symbol reads that way (1 call)

`get_symbol_context` already carries the reason; if you hold the response from W2, make no new call.
Check the premise first: if the role on that interval does not read the way the question says, open
with what it does read, then explain that. For each role the user asks about, read from
`position_map.roles[]`:

- `conditions[]` — the conditions behind the result (`macd<signal`, `rsi<45`, `close<ma20`,
  `momentum10<0`, `adx>=20`, `integrated=Bearish`, `regime=bullish`). For a mixed `trend` role
  (`path_reason: trend_mixed`) only `adx>=20` is listed: say that price against its average and
  momentum point different ways.
- `evidence[]` — the indicator values it read, by `name` and `value`. `ma20` is the 20-bar average
  divided by the close (below 1 = the close is above it); `ax_dir` is the timing rule's own result
  (1, 0, −1); `regime_confidence_c` is not the chance that the reading is right — leave it out.
- `reason` for a non-directional role: `WEAK` = the conditions did not agree, `FLAT_EVIDENCE` = no
  trend or a middle stage, `NO_EVIDENCE` = not enough to read (see `path_reason`).

What each role's rule reads is in `calibration-and-integrity.md`; open it only if the user asks how
the rule works. Say it in words — "the daily regime role reads neutral because its stage label is
sideways" — and, since that role only restates a label, do not present the label as a cause. Say the
rule describes indicator positions; it is not a cause of the move and carries no measured accuracy. Do
not attach a news item as the reason: nothing in the reading uses news.

Do not use `explain_decision` for a current reading. It explained the stopped engine: `signal` is
`null`, and what `include` returns (`history`, `feedback`, `roles`) is that engine's last record. Use
it only when the user asks what the old engine said before it stopped, and date the answer.

Add `get_group_context` (its sector) or `get_market_context` only if the user asks how the whole
sector or market looks.

## W4 — Sector / group rotation (1–2 calls)

```json
{"market": "kr_stock", "limit": 25}                      // get_market_context: where every group stands
{"market": "kr_stock", "hours_back": 72}                 // get_regime_changes: what moved
{"group": "kr_semiconductor", "market_id": "kr_stock"}   // get_group_context: one group, or "반도체", "QQQ", "defi"
```

"Which sectors are rotating?" has two parts: where each group stands now, and what changed. The first
call answers the first part, `get_regime_changes` the second (confirmed group changes of the last 72
hours; an empty list means none was confirmed). Say plainly that one snapshot shows levels, not a
move. For a question about one named sector, `get_group_context` alone.

- **Ask for enough groups.** By default the market call returns only 10, ordered by distance of
  `regime_avg` from the middle stage. That order favors ETF baskets, so real sectors can be missing
  altogether. With `limit: 25` every group fits in Korea and crypto; in the US the size budget may drop
  the last few (`payload_budget.trimmed`): say so.
- **Tell sectors from ETF baskets.** `target.group_kind` is `sector_members` (stocks of one industry),
  `etf_basket` or `asset_basket` (a crypto theme). For "sectors", report the `sector_members` rows.
  `semiconductor` (an ETF basket) and `kr_semiconductor` (the industry's stocks) are two groups.
- **Read `target_observation.direction_1d`** for the daily position. `regime_avg` and
  `regime_dominant` blend 1d, 1w and 1M, and a group with no weekly or monthly bars gets a neutral 4.0
  filled in for them (`per_interval.*.note`), which pulls it to the middle. The two can point opposite
  ways; do not quote `regime_avg` as the daily state.
- These are **regime stages** — members' average relative position over the last 200 bars, not a price
  return (`self.direction_basis` on the group).
- `per_interval.{1d,1w,1M}.role` in a group response names the group analyzer's intervals (`1d` =
  `timing`). They are not the position map's roles, where `1d` is `regime`: name the interval instead.
- `self.price_change` on a group is a real price return, but often from a few members
  (`members_priced` of `members_total`) and possibly from a bar still forming (`price_basis`,
  `bar_date`). It can point the other way from the stage; give both with their labels, and do not
  compare two groups whose `bar_date` differs.
- `per_interval.*.reliability{verdict, n}` is in the group response only. `below_baseline` means past
  calls of that kind did worse than always guessing the common outcome — say it before the direction.
  The rate itself is not on the free plan.
- A member's `target_observation` marked `legacy_combined_signal_snapshot` is the stopped engine's
  last reading. Do not quote it as current; for one member's reading call `get_symbol_context`.

Answer skeleton:

> As of {target_observation.as_of, local time}, daily regime stage of {market}'s {n} stock sectors:
> {…} bullish, {…} bearish, the rest neutral. These are slow relative positions, not returns.
> Confirmed changes in the last 72 hours: {entity from → to, or "none"}. {disclaimer}

## W5 — Macro backdrop (1–2 calls)

```json
{"macro": "vix"}          // or bonds / forex / credit / liquidity / inflation / commodities / energy,
                          // or ^VIX, HYG, DX-Y.NYB, 금리, 달러, 유가
{"market": "us_stock"}
```

`get_macro_context` → `get_market_context` (skip the second if the user only asked about the factor).
Macro regime labels describe the instrument's own direction, not the risk-asset direction;
`risk_implication` (and per interval in `per_interval`) is the engine's mapping, `null` where the
instruments have no single one (`risk_implication_reason`). `upstream` links in `get_market_context`
are tuned priors (`evidence.kind: hypothesis`) — label them as priors, not findings; one marked
`stale` is an old prior. An instrument passed as `macro` (`^VIX`, `HG=F`) selects its whole category;
to narrow the symbol links to that one instrument, pass it as `instrument` too (W5b).

For forex, bonds and commodities, `self.composition` tallies the instruments' last confirmed session
moves (`tallies[].counts`: `along_axis` / `against_axis` / `flat`, with `scope` for what was received).
That is an observed one-session move; the regime stage is a slow relative position. Keep them in
separate sentences.

**"Why is the global backdrop risk-off?"** — one call: `fetch` with
`{"id": "resource:market://global/summary"}` (or a read of the resource `market://global/summary`);
parse `text`. The verdict is `full_data.overall` (`regime`, and `score`, a strength, not a
probability). Stamp it with `full_data.updated_at`, when the summary was computed.
`full_data.overall_basis` restores the verdict's inputs from the stored summary:

- `status: "restored"` — quote `mean_stage` (the categories' regime stages averaged; 7 stages, 4 =
  middle), `mean_sentiment` and `against` (categories leaning the other way). Categories with
  `axis.impact_sign: -1` count in reverse (8 − stage, −sentiment): in the engine's mapping their rise
  points toward risk-off. The thresholds and the `score` formula are not served, so do not derive
  either from these means.
- `status: "not_available"` or `"inconsistent"` — FELPRA could not restore inputs that reproduce the
  verdict; give its `reason` and do not rebuild them from the categories.
- No `overall_basis` — it is optional and is left out (after its `inputs`, then its `as_of`) when the
  response nears its 32 KB budget. Say the basis was not included.

The per-category states are in the same response (`full_data.categories.<category>`: `regime_avg`,
`sentiment_avg`, `axis.impact_sign`) — say which lean toward risk-off and which do not. An average
you compute from them yourself is your arithmetic, not a FELPRA figure: label it so, or leave it
out. Call `get_macro_context` for one category only if the user asks about that category.

Answer skeleton, when `overall_basis.status` is `"restored"`:

> As of {full_data.updated_at, local time}: the engine's global macro regime is {overall.regime}
> (score {overall.score}, a strength, not a probability). Its inputs, restored by FELPRA: average
> regime stage {mean_stage} (4 = middle), average sentiment {mean_sentiment}; leaning the other way:
> {against}. {disclaimer}

With any other status, or no `overall_basis`, quote no inputs and build none:

> As of {full_data.updated_at, local time}: the engine's global macro regime is {overall.regime}
> (score {overall.score}, a strength, not a probability). FELPRA did not show the inputs behind it:
> {its reason in plain words, or "the response left them out"}. {disclaimer}

## W5b — One stock and one macro instrument (1 call, +1 on request)

```json
{"symbol": "005930", "market_id": "kr_stock"}      // get_symbol_context, full view
{"macro": "commodities", "instrument": "HG=F"}      // get_macro_context, only on request (step 3)
```

A question about a commodity or other macro instrument can hold two parts; answer them apart. Its
quote: FELPRA serves none (SKILL.md rule 1) — look it up separately and label it, or name a source.
Its statistical links: the steps below, or step 3 alone, in the full view, when the question starts
from the instrument ("what moves with it?"). Pass an `id` (or its exact `name`) from
`self.instruments` as `instrument`; another spelling returns `not_a_member`, and that response still
lists `self.instruments`, so one more call with the listed id is enough. Either way the links are
associations of past returns, not causes.

1. `get_symbol_context` in the default full view. In `upstream`, a link with `target.type:
   "macro_instrument"` and `target.id: "HG=F"` reads "005930 lags HG=F": copper's daily return led
   the stock's by `lag_days` day(s). That link already answers "is copper linked to Samsung?": quote
   `evidence.value` (ρ of the lagged daily returns), `n`, `lag_days`, `window` and `as_of`, and stop
   there if that was the question.
2. If the instrument is not among the links returned, say exactly that
   (`meta.sections.upstream.truncated`), not that no link exists. A larger `limit` lengthens every
   section, news included, and past 32 KB the response trims the link lists
   (`payload_budget.trimmed`; `meta.sections` counts are taken before that trim).
3. Only if the user asks what else copper leads: `get_macro_context` with the arguments in the link's
   `target.call`, full view. `self.instrument_scope.status: scoped` narrows the symbol links in
   `downstream` to that instrument, strongest first, before `limit`; `self`, `upstream`, `peers`,
   the market priors and news stay category-wide. Any other status returns no instrument links —
   relay its `reason` (and its `call` or `candidates`), not the whole category in their place. The
   stock you started from may not be among the first `limit` links there; you already hold its link.

How to say it:

- One stored link, two readings: the stock side says `lags`, the instrument side `leads`, with the
  same `value`, `n`, `lag_days`, `window` and `validation`. Quote it once.
- It is an association of past returns, not a cause: say copper has moved first, not that it moves
  or drives the stock — a shared driver can produce the same pattern.
- `validation.scope` says what was tested: all stable cross-layer links in that market together,
  not this link. `verdict: SIGNIFICANT` is about that pool; with `NOT_SIGNIFICANT`, present no link
  as predictive.
- Other sections can be empty for the same stock — `peers`, for example, with a `stale` gap. Report
  the gap; do not fill it.
- FELPRA serves no copper price.

Answer skeleton:

> Over {window} of daily returns, {stock} has lagged copper by {lag_days} day(s) at ρ={value}
> (n={n}, as of {as_of}) — an association of past returns, not a cause. FELPRA's forward test
> covers all such links in {market} together ({verdict}), not this one link. {disclaimer}

## W6 — News, disclosures and events (1–2 calls)

```json
{"news": "FOMC", "days": 7}                  // get_news_context: keyword, 2–60 chars, matched against titles
{"news": "news:73c8daaf1e3f93ee633e"}        // get_news_context: a news id taken from another response
{"market": "kr_stock", "news_minutes": 60}   // get_market_context: one market's news of the last hour
```

`get_news_context` is the tool for news, disclosures and event or topic keywords. `search` finds
tickers, companies, tools and resources; it does not look in news, so its empty result says nothing
about news coverage. Read `self.matches` (titles with the keyword in `self.window_days`; `news[]`
lists a few, counted in `meta.sections.news`), `downstream` (market, topic and symbol tags) and
`gaps`. "No matched item is tagged with an individual symbol…" is common and means no symbol tag,
not that no stock is affected. When the user asks which stocks are touched, use the full view:
compact keeps three downstream links, and market tags come first. An English keyword matches whole
words and a Korean one any part of a title, so an abbreviation and the full name find different
items — say which you searched. `impact_level` is a keyword rule, not measured impact;
`sentiment_policy`, when present, explains withheld non-English items. Second call only if the user
asks how a specific market is positioned — then `get_market_context`.

For "what's the latest news on the Korean market?", `get_market_context` with `news_minutes` (5–1440)
returns only that market's confirmed items in the window, high impact level first and then newest; it
leaves out the regime and the position map. `self.news_window` gives the window and the ordering rule.

Quote only what an item carries: `title`, `source`, `published_at` and, on feed items,
`sentiment_label` and `impact_level`. Some items also carry `url` (with `outlet`): link those. Items
without one — keyword matches and Korean or US stock news usually have none — get title, source and
time only; say FELPRA served no link. No article text is served. Add no text, link or other news from
elsewhere as FELPRA's. An item with `target.item_origin: raw_tap` has no id this tool can open. When
the keyword names a company FELPRA links news to, `self.entity_link` says so and `_next_actions` points
to `get_symbol_context`.

A keyword count is not an event calendar. It cannot say whether or when a scheduled event happens:
give the window and `self.last_match_at`, and infer no date from headlines. Few or no matches for an
upcoming event mean the titles in the window did not use the term — not that the event is off, and
not a coverage gap unless `gaps` says so.

## W7 — Can the record be trusted? (1–3 calls)

```json
{"days": 30}                                                        // get_ledger_integrity
{"resolved_day": "YYYY-MM-DD", "limit": 20}                         // get_resolved_predictions: the rows
{"day": "YYYY-MM-DD", "format": "canonical", "limit": 500}          // to recompute one day (+ resolved_day)
```

The question usually holds two parts; answer them apart, the first one first:

1. **"How accurate are you?"** On the free plan FELPRA publishes no hit rate — not for the position map
   (none exists yet on any plan) and not for the macro predictions (their measured tables are a Pro
   feature). Say so plainly; do not replace it with a tally of your own, a figure from this skill or
   an old answer. The rows show single outcomes, wrong ones included: point to those.
2. **"Was it edited afterwards?"** That is what the ledger answers.

One call describes the evidence, a second shows rows. Report from `get_ledger_integrity`:

- `chain_length`, `first_day`, `last_day`, `self_verification{ok, rows, link_mismatch, day_gaps,
  recomputed_days, verified_at}` — FELPRA's own last re-walk of its daily SHA-256 chain: `rows` links
  checked, and the prediction rows themselves hashed again only for `recomputed_days` (the latest
  week). It runs once a day, so the newest entry can be missing from it. It shows internal consistency
  only.
- `external_anchors.layers[]`, each with its `visibility` label and, except for the blog layer, its
  `since` date. The operator-owned git replication is labelled *not third-party verifiable*; the
  public anchor (`latest_public_anchor`: `day`, `url`, `verified_against_ledger`; the OpenTimestamps
  proof file is on that page) is the third-party-visible one. Say which is which and from which date
  the dated layers hold; do not call the whole thing "publicly anchored".
- `scope` — the chain covers the macro regime predictions only; `scope.not_chained` lists what it does
  not cover.

If the user asks for proof rather than a description and you can run code, recomputing is worth the
extra spend: the chain links need no further call (rebuild each `chain_hash` from the `entries[]` you
already hold), and one day's row hashes need two `get_resolved_predictions` calls with
`format: "canonical"` — one with `day`, one with `resolved_day`. The `get_ledger_integrity` response
carries both in `_next_actions` for the latest day; a day above 500 rows needs one more page
(`calibration-and-integrity.md`, "How to verify"). Say exactly what you recomputed — links only, or
one day's rows — and what you did not open (the anchor page, the `.ots` proof). Hash the `lines` with
code that reads the tool result as returned; retyping hundreds of lines will not reproduce the bytes.
Without code execution, offer the check as the one follow-up.

Answer skeleton: "FELPRA does not publish a hit rate on the free plan, so I can't tell you how often it
is right; each prediction and its outcome is listed, misses included. What can be checked is whether
the record was changed later: it is a {chain_length}-day SHA-256 chain, FELPRA's own last check of its
{self_verification.rows} links found {no mismatch}, and its latest public anchor is dated
{latest_public_anchor.day}. That shows
history was not rewritten after the anchor dates — it does not show the forecasts are right or
profitable. It covers the macro regime predictions, not the position map or the paper trades."

If the tool list includes the Pro tables (`get_prediction_accuracy`, `get_signal_calibration`,
`get_structure_calibration`, `get_strategy_leaderboard`), the user's key serves them: quote each rate
with the baseline, sample size and window in the same response, and state a below-baseline result
first.

## W8 — Past paper trades (1 call)

```json
{"market_id": "crypto", "limit": 20}                        // get_trade_history
{"market_id": "crypto", "outcome": "loss", "limit": 20}     // where it lost
```

`meta.engine_status` says which engine these trades came from: `retired`, with `retired_at` and
`last_engine_data_at`. They are the stopped engine's closed trades, a finished record — introduce them
with that date, and do not present them as results of the position map. No current paper result is
served on the free plan; a short `hours_back` returns zero rows for that reason, so leave it out.

- `stats` is computed over the scanned set (`stats_scope`, at most the latest 1,000 matching trades),
  not over the rows you were shown and not over the whole history
  (`total_available_is_lower_bound`). It follows your filter: with `outcome: "loss"` the win rate is 0
  by construction — do not quote it.
- `win_rate` is the share of simulated trades that closed with a gain, before fees. It has no baseline
  and is not a hit rate of forecasts. `sum_of_trade_pct` is a plain sum of per-trade percents, not a
  portfolio return (`stats.aggregation`).
- For losses, group the rows by `signal_pattern`, `action` or `symbol`, and say how many rows that is.
- `costs_included: false`; `paper_trading_notice` — simulated fills, not real money.

Answer skeleton:

> These are simulated trades of FELPRA's earlier engine, which was stopped on {retired_at}. Over its
> latest {total_trades} closed {market} trades: {win_rate}% closed with a gain, average {avg_pnl}% per
> trade before fees. No current paper results are served on the free plan. {disclaimer}

## W9 — Open predictions (1 call)

`get_active_predictions` (`target_market`, `limit`). Macro regime forecasts recorded before their
outcome: `source_category`, `regime_change`, `target_market`, `predicted_shift`, `lag_hours`,
`created_at`, and `full_data.meta.total_active`. `confidence` is a heuristic weight, not a hit rate —
leave it out or gloss it. Outcomes appear later in `get_resolved_predictions`.

## W10 — Connector / Deep Research clients (2 calls)

```json
{"query": "bitcoin signal"}                        // search
{"id": "signal:crypto:BTC"}                        // fetch
```

`search` returns `{id,title,url}`; `fetch` returns `{id,title,text,url,metadata}` with `text` as a
JSON string — parse it before quoting. For a `signal:` id the text holds `current_basis` and
`position_map.roles[]`.
`fetch("resource:market://global/summary")` is the one-call macro overview for clients without MCP
resource support. Do not chain more than one `fetch` per question unless the user asked for several
documents.

## W11 — Boundaries (1 call, or none)

- **"What's BTC trading at?"** — no FELPRA call. FELPRA serves no absolute prices; say so. The user
  still asked a question, so if you have a web or quote tool, look the price up separately and label
  it as not from FELPRA, with its source and time; with no such tool, name a quote source. Never
  derive a price from `change_pct`.
- **"Should I buy X?"** — 1 call (`get_symbol_context`), then hand over the four roles with their
  intervals, the regime, the statement that no hit rate is published for them, and the disclaimer. No
  recommendation, no entry, no target, no position sizing, no stop-loss and no advice to split a
  purchase.
- **"Will X go up?"** — FELPRA does not say. Give the current reading and what it is: where indicators
  stand on each interval, by fixed rules whose accuracy has not been published.
- **"Place an order"** — FELPRA has no trading capability at all; say it cannot, and stop.
- **Prediction guarantees** — never promise accuracy, and never present the hash chain as evidence of
  it.

## W12 — What changed (1 call, +1 to explain one change)

```json
{"hours_back": 24}                       // first visit in this conversation
{"since": "<next_cursor from before>"}   // a return visit: continue exactly where the last call stopped
```

`get_regime_changes` lists **confirmed** regime state changes only: the global macro regime, the
8 macro categories, each market's structure regime, structure groups, and — with a Pro key and
`symbols` — named symbols' daily regime labels. Each event gives `from`, `to`, `first_seen_at`,
`confirmed_at`, `prior_state_days` and `base_rate` (how often the same change held for 3 days
before — a state-persistence rate, **not** a hit rate; `insufficient_sample` under 10 cases).
Position map roles are not in this feed.

- An empty `events` list is a normal answer: say nothing changed, with `checked_through`.
- A change is confirmed after it holds for 2 daily snapshots (3 for groups), so the feed lags
  intraday moves by design. `include_provisional: true` adds changes not yet confirmed — label them
  as unconfirmed.
- To explain one change, call the matching context tool once (`get_macro_context`,
  `get_group_context`, `get_market_context` or `get_symbol_context`) — `_next_actions` names it.
- Describe what changed from what to what. Do not turn a change into an outlook or a trade idea.
- The free plan looks back 72 hours and has no symbol level; `gaps` says what the feed does not track.

Answer skeleton: "{n} confirmed change(s) since {window.from}: {entity} {variable} {from} → {to}
(confirmed {confirmed_at}, held before {prior_state_days} days; base rate {base_rate.value})."

---

## Cross-cutting checks before you send an answer

1. Does each block of numbers carry its data time (or decision time) and `basis`? Add them once per
   block.
2. Did I state or imply a hit rate, accuracy or probability for a position map reading? Remove it.
3. Did I turn a role or a regime into buy/sell/long/short/entry/target, or the four roles into one
   verdict? Remove it.
4. Did I report an `INSUFFICIENT` role as neutral, or a count without its insufficient share? Fix it.
5. Did anything come from the stopped engine (`bias`, `signal_score`, `included.*`, trades up to its
   `retired_at`)? Drop it, or date it as history.
6. Is the market closed (`basis: last_session`)? Then write "as of the {date} session".
7. Is the disclaimer present in one line at the end?
8. Did I fill an empty section with outside data? Remove it; report the gap instead.
9. Is the answer in the user's language, with enum labels glossed rather than pasted?
10. Did any figure come from this skill's files instead of a live response? Replace it or drop it.
