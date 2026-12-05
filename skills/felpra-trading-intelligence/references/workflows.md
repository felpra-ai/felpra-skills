# Workflows — minimum tool chains per question

Each recipe is the smallest chain that answers the question well. Budgets are calls, not effort:
a second call that re-serves the same cache costs quota, latency and context without changing the
answer. Everything below assumes the free tier (1,500 calls/day) unless noted.

Budgets count the calls a recipe needs. They exclude the conversation's opening `get_system_card`
call: make it once, before the first recipe, and reuse the card rather than calling it per question
(SKILL.md, "Before the first call"). Braces in the answer skeletons are slots to fill from the live
response — this file carries no figures to quote.

| Question | Recipe | Calls |
|---|---|---|
| "How's the market today?" / "오늘 장 어때" | W1 | 1 |
| "What about X / what's the signal on X?" | W2 | 1 |
| "Why is X bullish / bearish?" | W3 | 2–3 |
| "Which sectors are rotating?" | W4 | 2 |
| "Is the macro backdrop risk-on?" | W5 | 1–2 |
| "Why is the global backdrop risk-off?" | W5 | 1 |
| "Does copper lead X?" / "구리가 삼성전자에 영향 줘?" | W5b | 1 (+1) |
| "What does that news mean for markets?" | W6 | 1–2 |
| "Is your track record real / tamper-proof?" | W7 | 2–3 |
| "How did the paper book do?" | W8 | 2 |
| "Where did it lose?" | W9 | 2 |
| ChatGPT connector / Deep Research | W10 | 2 |
| "Should I buy X?" / "What's X trading at?" | W11 | 1 (or 0) |
| "What changed since yesterday?" / "어제랑 뭐가 달라졌어?" | W12 | 1 (+1) |

Rule of thumb per extra call: the next call may answer *why* or *how reliable*, never *what*.

---

## W1 — Market briefing (1 call)

```json
{"market": "all", "view": "compact"}          // or "crypto" / "kr_stock" / "us_stock"
```
`get_daily_brief`. Everything read below is in the compact view; use `view: "full"` only when the
user asks how a figure is computed.

Read in this order:

1. `meta.basis_by_market`, `meta.data_as_of_by_market` and `meta.session_state` — `last_session` +
   `closed` means that market's numbers describe its last session
   (`yesterday_trades.by_market.*.session_date`, and `market_status.last_session` with its local close
   time and any early close), not now. Say which, with that market's data time.
2. `full_data.macro_regime` — `regime`, `regime_signed`, `as_of`, `stale`. `regime_score` is a 0.5–1
   strength of label agreement, not a probability; a `null` regime with `unavailable_reason` means the
   macro layer is older than 6 h — say so.
3. `full_data.market_breadth[*].by_bias` — the honest "what the cross-section looks like" number.
4. `full_data.top_ranked_signals_filter` and `full_data.last_session_signals_filter` (beside the lists
   they filter) — `removed_by.skill_gate` is why the ranking lists are empty. The tool description
   states the gate as well; when the lists are empty, the gate is the answer. Do **not** build a
   ranking of your own.
5. `full_data.yesterday_trades.by_market` — paper results per market. The markets can point in
   opposite directions, so a blended win rate hides the split; give the per-market line when they
   differ.
6. `active_predictions_count` — forecasts on record before their outcome.

`summary_for_user` holds the same content as templated Korean prose (the full view repeats it as
`narrative`): a cross-check, not text to paste. Its win-rate sentence says what the win rate is not —
when it sits next to "no skill cell", tell the user in one line that the two answer different
questions. The brief does not carry a market's structure regime; that is `get_market_context`, and only
if asked.

Answer skeleton:

> As of {macro_regime.as_of, local time}: engine global macro regime {regime} ({regime_signed}).
> Breadth, latest combined signal per symbol — crypto {positive}/{neutral}/{negative} of {symbols};
> KR and US as of the {session_date} session: {…}. FELPRA publishes no ranked list right now:
> {removed_by.skill_gate} candidates sit in cells that have not beaten their baseline. Last completed
> session, paper trades — crypto {winning}/{total}, KR {…}, US {…} (simulated, no fees) — a win rate
> that follows the session's market move, not a measure of skill.
> {active_predictions_count} forecasts are on record. {disclaimer}

## W2 — One symbol (1 call)

```json
{"symbol": "BTC", "market_id": "crypto", "view": "compact"}
```

`get_symbol_context`. Prefer tickers or KRX codes over names (`삼성` → 8 candidates). Read
`headline[0].claim` first — it is a complete sentence with time basis; then `self.signal.combined`
(`bias`, `regime_label`, `confidence_calibrated`, `skill_status`, `reliability.verdict` and `n`),
`self.change.change_pct` (+ `change_basis`), `self.market_regime`, `self.global_macro_regime`, and
`gaps` for what is missing.

- `bias` is the sign of the score: `positive` / `neutral` / `negative` — never "buy".
- `skill_status: no_skill` means the same-cell 24 h hit rate did not beat its baseline. Say that
  before quoting any hit-rate figure.
- `regime_label: sideways_bearish` is a 7-stage relative position, not a trend call. Quote it as
  "regime stage", not "trend".
- Time-stamp from `headline[*].as_of` / `meta.data_as_of` (the signal bar). `meta.computed_at` here is
  when the response was assembled (`computed_at_basis`).
- `conflicts[]` and `gaps[]` arrive in the same response — read them before describing the bias
  (SKILL.md, "Check the other side").
- `self.change.change_pct` is measured against the previous daily close, so just after a day boundary
  (crypto: the KST day boundary, `close_basis`) it sits near zero by construction.
  `change_window_minutes` says how many minutes it covers. In the first hour after the crypto
  boundary the response adds `change_note` and `prev_day_change_pct`, the last completed day's change:
  give that figure under its own label rather than a near-zero one. Always give the change with its
  `as_of` and `change_basis`, and do not read a flat number as "nothing happened".

If `resolution.status` is `ambiguous`, either call once more with the candidate whose `call` string
matches the user's intent, or ask which of the named candidates was meant. If `not_covered`, say the
symbol is not tracked; do not fall back to a web price inside a FELPRA answer.

## W3 — Why a signal reads that way (2–3 calls)

```json
{"market_id": "crypto", "symbol": "BTC", "include": ["roles"]}
```
`explain_decision`, after `get_symbol_context` if you do not hold it yet (that is call 1; this is
call 2). Pass a ticker or KRX code in any letter case; responses use upper case. For a company name,
resolve it with `get_symbol_context` first.

- `signal_narrative` + `overall_assessment.text` give the layer-by-layer reason. The assessment is
  descriptive (it replaced a verdict object); keep it that way.
- `historical_pattern` is **pooled across all symbols** sharing role/regime/grade/interval
  (`historical_pattern_scope`). Report it as pooled, with `sample_count`, `avg_profit_pct` and
  `evidence_basis.historical_class`. Its `hit_rate` is `null` with `hit_rate_status: no_baseline`:
  a hit rate without a baseline is withheld on purpose, so do not compute one from `hit_count`.
- `recent_news_causality` is `UNVERIFIED`, market-scoped and not used in the assessment. Never present
  it as the cause.
- `include: ["roles"]` adds `included.roles`: `roles{timing, trend, swing, regime}`, `role_intervals`,
  `hierarchy`, `combined`, `gaps`. Three pairs in it look alike and are not:
  - `roles[*].bias` is the sign of that interval's current score (±0.1 rule);
    `roles[*].role_direction` is the engine's learned role direction (±0.05, on a different
    quantity). They can disagree for the same role — say which one you are reporting.
  - `hierarchy.alignment_score` / `alignment_type` use the engine's own basis; the `*_stage1` pair
    applies the same rule to the final blended role scores, and the two can differ a lot (one live
    response read `partial_divergent` on the first and `fully_opposed` on the second). For "is it
    aligned across timeframes", give both or name the basis. Alignment is agreement among roles — not
    strength, persistence, or agreement with the combined score.
  - `hierarchy.engine_regime` is not `regime_label` and not the market structure regime (SKILL.md,
    "Four things called regime").
- `detail.score_trace` is the engine's internal arithmetic. Use it to say in words which stage moved
  the score; do not relay learned weights or priors as if they were probabilities. Inputs marked
  `frozen_old_definition` (`position_prior`, `state_prior_lift`; defined in `frozen_inputs`) are
  legacy inputs recorded for comparison — they did not move the score, so do not cite them as a
  reason. `stage2_combined.confidence` is learned confidence (data sufficiency), not certainty.
- `include: ["history"]` adds `included.history{latest_signal, recent_history}`.
- Add `get_group_context` (its sector) or `get_market_context` only if the user asks how the whole
  sector or market looks; that is the third call.

## W4 — Sector / group rotation (2 calls)

```json
{"group": "kr_semiconductor", "market_id": "kr_stock"}   // or "반도체", "QQQ", "defi"
{"market": "kr_stock"}                                   // when the user asks about the market too
```

`get_group_context` → `get_market_context`.

`self.regime_dominant` / `per_interval[*].direction` are **regime stages**, and `direction_basis`
says so: a volume-weighted average of members' 7-stage position, not a price return. Compare groups
with `downstream` in `get_market_context` (ordered by distance from the middle stage) rather than by
your own ranking of member signals. `structure_reliability` and `headline[*].calibration` carry the
structure hit rate vs its majority baseline — quote it with the number and its sign.

## W5 — Macro backdrop (1–2 calls)

```json
{"macro": "vix"}          // or bonds / forex / credit / liquidity / inflation / commodities / energy,
                          // or ^VIX, HYG, DX-Y.NYB, 금리, 달러, 유가
{"market": "us_stock"}
```

`get_macro_context` → `get_market_context` (skip the second if the user only asked about the factor).
Macro regime labels describe the instrument's own direction, not the risk-asset direction;
`risk_implication` in `per_interval` is the engine's mapping. `upstream` links in
`get_market_context` are tuned priors (`evidence.kind: hypothesis`, `value_source: backtest_tuning`) —
label them as priors, not findings. An instrument passed as `macro` (`^VIX`, `HG=F`) selects its whole
category; to narrow the symbol links to that one instrument, pass it as `instrument` too (W5b).

**"Why is the global backdrop risk-off?"** — one call: `fetch` with
`{"id": "resource:market://global/summary"}` (or a read of the resource `market://global/summary`);
parse `text`. The verdict is `full_data.overall` (`regime`, and `score`, a strength, not a
probability). Stamp it with `full_data.updated_at`, when the summary was computed — `meta.data_as_of`
is null here. `full_data.overall_basis` restores the verdict's inputs from the stored summary:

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
{"news": "FOMC", "days": 7}          // keyword, 2–60 chars, matched against titles
{"news": "news:73c8daaf1e3f93ee633e"} // a news id taken from another response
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

Quote only what an item carries: `title`, `source`, `published_at` and, on feed items,
`sentiment_label` and `impact_level`. There is no article text and no URL — cite title, source and
time, and add no text, URL or other news from elsewhere as FELPRA's. An item with
`target.item_origin: raw_tap` has no id this tool can open. When the keyword names a company FELPRA
links news to, `self.entity_link` says so and `_next_actions` points to `get_symbol_context`.

A keyword count is not an event calendar. It cannot say whether or when a scheduled event happens:
give the window and `self.last_match_at`, and infer no date from headlines. Few or no matches for an
upcoming event mean the titles in the window did not use the term — not that the event is off, and
not a coverage gap unless `gaps` says so. A symbol's own earnings or ex-dividend date is served
separately: `self.event_proximity` in `get_symbol_context`, present only while the date is inside
its volatility window.

## W7 — Trust audit (2–3 calls)

```json
{}             // get_prediction_accuracy
{"days": 30}   // get_ledger_integrity
```

Two or three calls describe the evidence. If the user asks for proof rather than a description and you
can run code, recomputing is worth the extra spend: the chain links need no further call (rebuild each
`chain_hash` from the `entries[]` you already hold), and one day's row hashes need two
`get_resolved_predictions` calls with `format: "canonical"` — one with `day`, one with
`resolved_day`. The `get_ledger_integrity` response carries both in `_next_actions` for the latest
day; a day above 500 rows needs one more page (`calibration-and-integrity.md`, steps 2–4). Say exactly
what you recomputed — links only, or one day's rows — and what you did not open (the anchor page, the
`.ots` proof). Hash the `lines` with code that reads the tool result as returned; retyping hundreds of
lines will not reproduce the bytes. Without code execution, offer the check as the one follow-up.

Report in this order — bad news first, because it is the evidence:

1. `get_prediction_accuracy`: forecast cells, average hit vs `persistence_accuracy` (the null model)
   and vs the majority-class baseline; `edge_cells_total`; `anti_predictive_cells_total` (the total,
   not the compact-view `count`); `meta.label_definition_change_at`.
2. `corrections[]` **in that same response** — judge-version and scoring-window corrections for macro
   predictions are published here, not in the system card. If one touches the period you cite, say
   what changed. The correction texts quote older hit rates without baselines; give the direction
   of the change and leave those bare figures out, or say plainly that they carry no baseline. (`get_system_card().corrections` covers signal calibration and skill figures; you
   need it only when quoting those.)
3. `get_ledger_integrity`: `self_verification.ok`, `chain_length`, `first_day`, `link_mismatch`,
   `day_gaps`, `recipe_version` + `recipe` so the chain can be recomputed, and `scope.not_chained` for
   what the chain does not cover.
4. `external_anchors`: each layer with its `visibility` label and `since` date — the operator-owned
   git replication is labelled *not third-party verifiable*; the public anchor
   (`latest_public_anchor.url`, `verified_against_ledger`, Wayback copies, `.ots` proof) is the
   third-party-visible one. Say which is which and from which date each holds; do not call the whole
   thing "publicly anchored".

Answer skeleton: "{edge_cells_total} of {N} forecast cells beat their baseline; the values are
published with baselines, sample sizes and the losses included. The ledger is a {chain_length}-day
SHA-256 chain; it re-verifies internally ({self_verification.ok}) and its latest public anchor
({latest_public_anchor.day}) is archived publicly. That shows history was not rewritten after the
anchor dates — it does not show the forecasts are profitable."

## W8 — Track record / risk review (2 calls)

```json
{"market": "all", "account_type": "paper"}      // get_performance_metrics
{"market_id": "crypto", "outcome": "loss", "limit": 20}   // get_trade_history
```

Quote `full_data.windows` in its order: the `all_time` row first, then `trailing_90d` —
`cumulative_return_pct`, `mdd_pct`, `closed_count` and `win_rate_pct` with each row's `start`–`end`
— and name any method change in their `epochs_inside`. For "this year" use the `year_YYYY` row and
say it is still running (`is_partial`). `metrics.sharpe` and the other ratios cover the requested
window only. Give `capital_model.type: synthetic_fixed_book` with `costs_included: false`: the
synthetic 400-slot book is a modelling choice, not capital — say so. A row with `status:
insufficient_sample` is reported as too few trades, not left out. `account_type: "live"` returns an
explicit no-data error; there is no real-money track record.

## W9 — Loss post-mortem (2 calls)

`get_trade_history` with `outcome: "loss"` (and `symbol` to narrow) → `explain_decision` for one
symbol from that list (`include: ["feedback"]`). Group by `signal_pattern` and `book`
(`exploit` = entries a live runner would also have taken; `explore` = paper-only). Keep `stats_scope`
in mind: `win_rate` / `avg_pnl` cover the scanned set, not the rows you were shown.

## W10 — Connector / Deep Research clients (2 calls)

```json
{"query": "bitcoin signal"}                        // search
{"id": "signal:crypto:BTC"}                        // fetch
```

`search` returns `{id,title,url}`; `fetch` returns `{id,title,text,url,metadata}` with `text` as a
JSON string — parse it before quoting. `fetch("resource:market://global/summary")` is the one-call
macro overview for clients without MCP resource support. Do not chain more than one `fetch` per
question unless the user asked for several documents.

## W11 — Boundaries (1 call, or none)

- **"What's BTC trading at?"** — no FELPRA call. FELPRA serves no absolute prices; say so. The user
  still asked a question, so if you have a web or quote tool, look the price up separately and label
  it as not from FELPRA, with its source and time; with no such tool, name a quote source. Never
  derive a price from `change_pct`.
- **"Should I buy X?"** — 1 call (`get_symbol_context`), then hand over regime, bias, reliability,
  the measured hit rate with its baseline, and the disclaimer. No recommendation, no entry, no target,
  no position sizing, no stop-loss and no advice to split a purchase.
- **"Place an order"** — FELPRA has no trading capability at all; say it cannot, and stop.
- **"Will X go up?"** — the only defensible answer is the measured past: same-bucket 24 h hit rate vs
  baseline, with `n`, and the statement that it is below/near baseline when it is.
- **Prediction guarantees** — never promise accuracy; say how many cells are `skill_proven` right now
  (`get_system_card`, or `meta.skill_cells` in the brief) and let that number speak.

---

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

- An empty `events` list is a normal answer: say nothing changed, with `checked_through`.
- A change is confirmed after it holds for 2 daily snapshots (3 for groups), so the feed lags
  intraday moves by design. `include_provisional: true` adds changes not yet confirmed — label them
  as unconfirmed.
- To explain one change, call the matching context tool once (`get_macro_context`,
  `get_group_context`, `get_market_context` or `get_symbol_context`) — `_next_actions` names it.
- Describe what changed from what to what. Do not turn a change into an outlook or a trade idea.
- Free keys see 72 hours and no symbol level; `gaps` says what the feed does not track (link
  changes, the 1d macro risk reading).

Answer skeleton: "{n} confirmed change(s) since {window.from}: {entity} {variable} {from} → {to}
(confirmed {confirmed_at}, held before {prior_state_days} days; base rate {base_rate.value})."

---

## Cross-cutting checks before you send an answer

1. Does each block of numbers carry its data time (`as_of` / `data_as_of`) and `basis`? Add them once
   per block.
2. Did I quote a hit rate without its baseline and `n`? Add them or drop the number.
3. Did I turn a bias/regime into buy/sell/long/short/entry/target? Remove it.
4. Did the response say `market_closed` / `last_session_close`? Then write "as of the {date} session".
5. Is the disclaimer present in one line at the end?
6. Did I fill an empty section with outside data? Remove it; report the gap instead.
7. Is the answer in the user's language, with enum labels glossed rather than pasted?
8. Did any figure come from this skill's files instead of a live response? Replace it or drop it.
