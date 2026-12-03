# Calibration and integrity — how to read FELPRA's own numbers

FELPRA's value is not a claim of edge; it is published measurement plus a tamper-evident record.
Read this file before quoting a hit rate, a confidence, a skill status or a ledger hash.

**The figures in this file are a dated snapshot (2026-11-29, server `2.0.0`).** They show what the
fields look like and how large the gaps were that day; several moved within hours. Never quote them.
Quote the live response, and use these only to check that you are reading the right field.

## Six measurement surfaces

| Layer | Tool / field | Unit of measurement | Baseline it is judged against |
|---|---|---|---|
| L1 signal confidence | `get_signal_calibration`, `confidence_calibrated` | (market, interval, confidence bucket) | the stated confidence (calibration), and the majority class (skill) |
| L1 signal skill | `get_system_card().track_record.signal_24h`, `skill_status` | (market, interval, regime) | majority class of the realized 24 h sign |
| L2 structure | `get_structure_calibration`, `structure_reliability` | (market, group, interval, regime bucket) | majority class of the realized direction (3 classes) |
| Macro predictions | `get_prediction_accuracy` | (category, target market, lag bucket) | `persistence_accuracy` (null model) and majority class |
| L-E strategies | `get_strategy_leaderboard` (backtest / self-play, not paper) | strategy id | 50% win rate, profit factor 1 |
| Paper trading | `get_performance_metrics`, `get_trade_history` | trade / book | nothing — realized results, costs excluded |

Each surface has its own horizon. Do not mix them: a signal confidence is judged 30 minutes to
6.5 hours after the signal (below), a signal's skill after 24 hours, a macro prediction after its
`lag_hours`, a structure call after its interval.

## Track-record windows

Windows are fixed in advance and come in one order wherever they are served: `all_time` (from each
ledger's own start), calendar years (`year_2026` stays `is_partial` until it closes on 2027-01-01),
`trailing_90d`, `trailing_30d`. They are never chosen or sorted by result, and method changes are
named inside them, not cut out (`window_policy`).

- Row fields: `window_id`, `kind` (`all_time` · `calendar_year` · `calendar_month` · `trailing` ·
  `custom`), `start` / `end` (inclusive, in `boundary_tz`), `is_partial`, `attribution` (the
  timestamp that dates an item), `n`, `days`, `status`, `metrics`, `epochs_inside`.
- `status`: `ok`; `insufficient_sample` — rates are `null` and `n` stays; `not_yet_available` — not
  computed yet. Say which; never leave the row out.
- Paper (`get_performance_metrics`, `full_data.windows`): KST close dates, each window rebased to 100
  at its own start, rates `null` below 30 closed trades or 5 trading days. A `window_start` other than
  the anchor adds a `custom` row, and any non-default window adds `reference_all_time` — quote it
  next to the custom figure.
- Signal 24 h and structure (`get_system_card`, `track_record.windows_summary`): UTC dates, per
  market, rows as arrays in the order of `columns`. Signal windows other than `trailing_30d` are
  listed under `not_yet_available` until day-grain snapshots exist. Structure windows exclude
  NaN-scored rows and 1w/1M calls before 2026-07-28 (`definition`), which the 30-day cells include,
  so the two need not match.
- `epochs_inside` names method changes inside a window. The legend (`methodology_epochs`) gives each
  change's date, `retroactive` when it was declared after the fact, its market when limited to one,
  and a one-line summary. Mention the ones that touch the figure you quote.

## L1 — `confidence` vs `confidence_calibrated`

- **`confidence`** (v1, the value on every signal row and what `min_confidence` filters on) is an
  **indicator-quality heuristic** between 0 and 1: a fixed formula over the RSI zone, MACD, volume,
  structure and pattern scores, momentum and volatility (`field_definitions.confidence` on the system
  card; `score_interpretation.confidence` beside the values). It is not a probability, not a hit rate
  and not a count of matched strategies, and it measured flat ~50% for crypto/KR. A v2 outcome-based
  shadow confidence exists (`get_signal_calibration(variant="v2")`, accumulating since 2026-07-21,
  promoted 2026-08-20 to drive an internal wait-gate) but it is not what `get_signals` serves.
- **Learned confidence** is a different number: data sufficiency, min(1, matched strategies / 10),
  or / 5 when only one of the two strategy sets matched. Combined rows carry it as
  `score_trace.stage2_combined.confidence`; interval rows as `strategy_scores.confidence`,
  `strategy_object_summary.confidence` and `confidence_breakdown.learned_confidence`, each marked
  `learned_data_sufficiency` (`confidence_kind` / `learned_confidence_kind`). It is saturated near
  1.0, so a 1.0 there says enough strategies matched — not that the call is certain.
- **`confidence_calibrated`** is the **realized hit rate of signals in the same raw-confidence
  bucket**, isotonic (PAV) mapped from the daily calibration snapshot, with a market-level fallback
  when an interval lacks 200+ judged samples. `null` means "no measured mapping" — never fabricated,
  and it is `null` for intervals whose judgments are withheld as an artifact. Read it as "the past hit
  rate of that bucket", **not** as a forecast for this signal.
- **Judgment horizon**: `verify_at` is signal time + 30 minutes for every interval, but a row is
  graded only once the latest bar of its own interval (combined rows: the timing interval) has started
  after the signal, and a row still waiting 6.5 hours after the signal expires as undecidable and is
  not counted. Intraday and combined rows are typically graded 30–46 minutes after the signal; crypto
  `240m` rows wait for the next 240m bar (up to about 4 hours); `1d` rows are graded only if a new
  daily bar began within 6.5 hours, so most `1d` rows expire. A `240m` or `1d` cell therefore measures
  the change from the signal to a moment 30 minutes to 6.5 hours later — not that bar's close and not
  the next day. Bands: the static per-interval table applies (e.g. `1d` = 1.0%); NEUTRAL hits iff
  |change| < band, UP/DOWN are undecidable below the band, otherwise a hit iff direction matches.
- Where a response states its own horizon (`meta.judgment_horizon`, `headline[*].horizon`,
  `track_record.signal_calibration_30m.judgment`, `score_interpretation.confidence_calibrated`),
  quote that string rather than this summary.
- Worked example (BTC `combined`, snapshot): raw `confidence` 0.754 → `confidence_calibrated` 0.4301,
  i.e. 43% of past signals in the same raw-confidence bucket were right at the calibration horizon.
  Separately, `reliability` — cut on `signal_score`, not on confidence (`bucket_basis`) — read
  `below_baseline`: 24 h hit 37.1% vs baseline 63.3%, n=48,443 for that score bucket. These are two
  measurements with two horizons and two bucketings; keep them in separate sentences. Hours later the
  same symbol sat in another score bucket with another n, which is why none of this is quotable. The
  honest sentence is: "high raw confidence here historically landed below a coin flip and below the
  majority-class baseline."

## ECE and bucket quality

- `ece = Σ_b (n_b/N) · |observed_accuracy_b − bucket_midpoint_b|` — a **bucket-midpoint
  approximation**, not exact. **Brier is not computed** (no source); do not cite one.
- `intervals[*].quality.status`: `ok`; `withheld` (a bucket with n ≥ 30 realized exactly 100% — judged
  an artifact, whole interval removed, listed in `withheld_intervals`); `degenerate` (one bucket holds
  ≥ 95% of the sample — no ranking information); `non_monotone` (a higher bucket realizes > 5 pp below
  a lower one, buckets with n ≥ 100); `no_data`.
- Cite `all_intervals_excluding_withheld`, never `all_intervals` (the latter keeps withheld intervals
  by design). `markets[*].stale` marks a market whose snapshot lags the top-level `snapshot_day`;
  read the real span in `markets[*].observation_window_utc` (default lookback 30 days).
- `n` is **nominal**: same-symbol/same-cycle signals are correlated trials. Never present an n as
  independent observations.
- Live examples (2026-11-29): crypto `all_intervals_excluding_withheld` ECE 0.3232 (n=6,417,688);
  the [0.9, 1.0] bucket realizes 42.2% (n=27,676) against a stated ≥ 0.9 — i.e. high confidence is
  badly overconfident. US 30m ECE 0.2318 is the least bad cell; KR 5m ECE 0.4753 the worst.

## The skill gate — `skill_proven`

- Cell = (market, interval, regime). `skill.status` compares that cell's 24 h hit rate with the
  **majority-class baseline** (always guessing the more common realized direction) over 30 days, using
  a **day-clustered bootstrap (one-sided 95%)**. `skill_proven` requires beating baseline with
  n ≥ 200 and ≥ 15 distinct days; `no_skill` = it does not; `insufficient_sample` = too few judged
  signals. `edge = hit_rate − baseline`; `edge_ci_low` is the lower bound of that difference.
- Since 2026-12-01 each system-card cell also carries `edge_ci_high` (the upper bound, same
  bootstrap) and `anti` (`true` when `edge_ci_high < 0`): `no_skill` with `anti: true` means the cell
  is reliably worse than its baseline, not just undetected — say so. Both are `null` on snapshots
  computed before 2026-12-02. `signal_24h.bounds` states the definitions.
- This baseline cannot separate a score that leans one way in a trending month from real skill, and
  the cell definitions were not fixed before results were seen (the 2026-12-01 entry in
  `corrections[]`). Treat cell statuses as descriptive; the pre-registered test below is the test.
- Live state (2026-11-29): **0 of 15** signal-24 h cells are `skill_proven`; every market and interval
  is `no_skill`, with `edge` from −0.03 (US 1d) to −0.31 (crypto 15m). `get_system_card()` says this
  in its first sentence and lists all 21 weak spots worst-first.
- Consequences you must work with, not around:
  - **Score exposure policy B** — `signal_score` is served only inside `detail`; headlines, summaries,
    rankings and `_next_actions` do not use scores. Do not go digging for it to build your own ranking.
  - **Rankings are gated** — `top_ranked_signals` / `last_session_signals` list only `skill_proven`
    cells, so they are empty while the count is 0. The `*_filter` blocks report what was withheld
    (`skill_gate`, `stablecoin_fiat`, `session_split`) and point to `get_market_context` instead.
  - **`get_strategy_leaderboard`** applies a served `metric_gate.min_trades = 30` (not the parameter's
    default 10) and withholds profit factors above 100 as unbounded; an empty `leaderboard` with
    `meta.total_entries: 0` is a result. Its rows are backtest / self-play results
    (`meta.data_type: backtest_research`), the best of many tried strategies — not paper trading.

## The pre-registered test — `signal_skill_prereg`

`get_system_card().track_record.signal_skill_prereg` is a skill test whose definitions, statistics
and decision points were committed before any evaluation result existed (`commit`,
`committed_at_utc`, `document`).

- Family A = daily cross-sectional rank IC of the combined score against the next-day return.
  Family B = Peirce skill score of UP/DOWN calls. One cell per (family, market).
- It tests `engine_version_under_test` (the corrected signal engine). Until that engine is serving
  and its evaluation window has begun, every cell is `not_started` with `evaluation_start: null` —
  this is the expected state, not an outage.
- Statistics appear only at the checkpoints in `checkpoints_valid_days` (60 and 120 valid days),
  inside `cells[*].checkpoints[]` (`statistic`, `ci_low`, `ci_high`, `final`). Between them the status
  is `monitoring` and no number is served — by design, to avoid testing again and again until a good
  day shows up. Do not estimate one from other tools.
- Status after a checkpoint: `proven` (beat the bar), `not_detected` (did not), `anti` (reliably
  worse). `final: true` = decided with the correction across all three markets.
- How to say it: "Pre-registered test: {family} {market} — `{status}`, {valid_days} valid days, next
  checkpoint at {next_checkpoint_valid_days}." Never present the descriptive 24 h cells as the
  result of this test.

## `reliability` — same-bucket, 24 h

`reliability` = how often signals in the same `signal_score` bucket were right 24 hours later
(combined interval, up-side scores, last 30 days) against `baseline_24h`. `verdict`: `skill`
(ci95 above baseline), `near_baseline`, `below_baseline` (ci95 below baseline), `insufficient`
(n below the minimum sample or not measured). The `ci95` is a **Wilson interval on overlapping
24-hour windows, so it is optimistic**; a bucket is never called `skill` unless the market-level cell
is `skill_proven`. `bucket_basis` says whether the bucket was cut on raw `confidence` or on
`signal_score` — with policy B it is `signal_score`.

## L2 — structure calibration

`get_structure_calibration` returns `hit_rate_ema` per (market, group, interval, regime bucket) with
`sample_count` and a per-row `baseline{method: majority_class, value, window}`, plus a whole-set
`baseline.by_market` and the rule `skill_pp = accuracy − majority_class_baseline` (rows with NaN
scores and pre-2026-07-26 rows excluded). As of the tool's own note (2026-09-18) measured skill is
**negative in all three markets**; the system card's structure cells agree (crypto 1w edge −0.68,
KR 1d −0.14, US 1d −0.07). Rows are paginated: read `total_available`, not `len(calibration)`.
`statistics` here is measurement, not a claim of edge.

## Macro predictions

- `get_prediction_accuracy` judges each (category, target market, lag bucket) cell against
  `persistence_accuracy` — the null model that exploits regime stickiness. A 99% raw accuracy cell can
  be pure persistence (the tool cites a measured +0.05 pp over null in 2026-07).
- Judge by `skill_score` with `skill_ci_95`, and filter `horizon_type = "forecast"` (nowcasts are
  excluded via `forecast_only`). `n_nominal` counts correlated trials — use `n_effective`
  (autocorrelation-corrected). `accuracy_v2_only` isolates post-cutover rows.
- `edge_cells` / `anti_predictive_cells` are judged on **persistence-skill** (criteria v2) over
  forecast cells. Live: `edge_cells_total 0`, `edge_cells_beating_majority_total 0`,
  `anti_predictive_cells_total 18` (10 shown in compact view), 24 forecast cells, avg hit 42.6% vs
  avg persistence null 69.1%, and since the 2026-10-01 label change avg hit 30.4% vs majority baseline
  46.7% with 1 of 24 cells beating it.
- **Label definition changed 2026-09-30T15:55Z** (`meta.label_definition_change_at`). Cells are
  windowed `since_2026-10-01`; anything you compare across that boundary is invalid. Monthly
  granularity (`granularity: "monthly"`) mostly tracks market stickiness, not model improvement.
- **Judge versions changed too.** `corrections[]` in the `get_prediction_accuracy` response records
  them (snapshot: judge v4 adopted 2026-10-22; judge v5 on 2026-11-19 fixed the scoring window and
  excluded not-testable rows, which roughly halves KR/US samples). Resolved rows carry
  `judge_version`. Read `corrections[]` on every audit and mention any entry that overlaps the period
  you cite.
- `get_active_predictions.confidence` is a heuristic weight (category confidence × sensitivity), not a
  hit rate.

## Paper trading

`get_performance_metrics` runs on a **synthetic fixed book**: 400 slots, public anchor 2026-06-16,
position notional = capital/400 × sizing multiplier (0.25–2.0), daily return = Σ(pnl × multiplier)/400,
unused slots held as cash. `costs_included: false` (no fees, taxes, slippage), `account_type: "live"`
returns an explicit no-data error. `market: "all"` is a fixed 1/3 allocation across three books.
`totals.win_rate_pct` is over all closed trades; `get_trade_history.stats.sum_of_trade_pct` is a plain
sum of per-trade percent returns and is **not** a portfolio return (`stats.aggregation` says so).
Live 2026-11-29 `all` book: cumulative −25.3%, annualized −47.2%, MDD −25.7%, Sharpe −8.05,
41.8% win rate over 228,316 closed trades. `full_data.windows` gives the same book in the fixed
windows above, `all_time` first. Report it as it is; do not cherry-pick a book or a window.

## Ledger integrity — the hash chain

`get_ledger_integrity` exposes the exact published recipe, so verification needs no trust in FELPRA.
Recipe v1 (verbatim from the response):

> For UTC day D (= first 10 chars of stored ISO-8601 timestamp): created_hash = SHA256 of '\n'-joined
> canonical CREATED rows sorted by id, where each row is
> 'id|source_category|source_regime_change|target_market|predicted_regime_shift|lag_hours(%.10g)|confidence(%.10g, empty if null)|created_at'
> for rows with created_at day = D. resolved_hash = SHA256 of '\n'-joined
> 'id|resolved_at|outcome|actual_regime_shift' sorted by id, for rows with resolved_at day = D. Empty
> set hashes to SHA256 of empty string. chain_hash = SHA256 of
> 'prev_chain_hash|D|created_count|created_hash|resolved_count|resolved_hash' (genesis prev_chain_hash
> = 'GENESIS'). All strings UTF-8.

Live state: `chain_length` 252 days (`2026-03-22` … `2026-11-28`), one entry per UTC day with
`created_count`, `resolved_count`, both day hashes, `prev_chain_hash`, `chain_hash`, `computed_at`.
Hashes are computed once a day closes and are append-only at the serving role.

`self_verification` reports FELPRA's own re-walk: `ok: true`, `rows`, `link_mismatch: 0`,
`day_gaps: 0`, `bad_genesis: 0`, `recomputed_days[]`, `recomputed_mismatch[]`. It proves internal
consistency only — a chain the operator rewrites end-to-end would still self-verify.

### External anchors, with the honesty labels

| Layer | Since | Cadence | Visibility (as published) |
|---|---|---|---|
| `dual_machine_git` | 2026-07-20 | daily | operator-owned machines — *"honest: not third-party verifiable"*; rewriting needs forging both git logs |
| `opentimestamps` | 2026-08-18 | daily stamp, weekly Bitcoin upgrade | attestation public on Bitcoin; `.ots` proofs published with each anchor post |
| `public_blog` | — | weekly | public, web-archivable; embeds the latest `chain_hash` (JSON-LD) + dated `.ots` files |

`latest_public_anchor` carries `chain_hash`, `url` (`https://blog.felpra.ai/anchors/<date>/`), `url_en`,
`wayback[]`, `verified_against_ledger`, `anchor_age_days`, `publish_rule` (published by a 06:30 KST job
only when the last anchor is ≥ 7 days old; anchor age 3–7 days is normal; `overdue_after_days: 8`).
`honesty_note`: anchors prove immutability **from their own start date forward**; history before the
first public anchor is reproducible-but-unproven. So: ledger inception 2026-03-22, git 2026-07-20,
OpenTimestamps 2026-08-18. Never compress that into "publicly anchored since inception".

### How to verify (5 steps to give the user)

1. Take today's head: `latest_anchor{day, chain_hash}` (or any entry's `chain_hash`) and archive it
   outside FELPRA (a note, a repo commit, a Wayback save).
2. Fetch day D's two row sets as recipe lines: `get_resolved_predictions(day: "D", format:
   "canonical", limit: 500)` for the rows created on D, and `get_resolved_predictions(resolved_day:
   "D", format: "canonical", limit: 500)` for the rows resolved on D, which include rows created on
   earlier days. `get_ledger_integrity()._next_actions` carries both calls for the latest day. Follow
   `next_cursor` while `has_more` is true; only a day above 500 rows needs a second page. The two
   calls' `day_totals.rows` must equal the entry's `created_count` and `resolved_count` respectively.
3. Join each set's `lines` in id order with `\n`, take SHA-256 of the UTF-8 bytes (`meta.hash_rule`)
   and compare with `created_hash` and `resolved_hash`. The lines come from the function the server
   hashes with, so number formatting cannot drift. If a count does not match, say the recomputation
   is incomplete, not that the ledger failed. (2026-11-29: 360 and 355 lines, one page each, about
   38k and 25k characters; all three hashes matched.)
4. Rebuild `chain_hash` from the two hashes, the counts and the entry's `prev_chain_hash` with the
   recipe, and compare. A mismatch on a complete row set shows post-hoc edits; each entry commits to
   the previous one, so one archived hash anchors all earlier history.
5. For a first-time visit, compare against `latest_public_anchor` (plus its `wayback` copy and the
   `.ots` proof) instead of your own archive. Wayback copies may be filed under an earlier hostname
   of the same blog; the `chain_hash` inside the page is what you compare.

### What the chain does not show

Say these when someone asks whether the record can be trusted; leaving them out overstates the proof.

- **Scope.** The response's `scope` says it: the chain covers the macro regime prediction table only
  (`scope.chained_table`), and `scope.not_chained` lists the signal judgment ledger, the structure
  ledger and the paper trades. Their hit rates rest on the operator's reporting.
- **Granularity.** One hash per UTC day, computed after the day closes (`time_resolution`). It shows a
  day was not changed afterwards; it does not show the order of creation and resolution within the
  same day, and it cannot show predictions that were never recorded.
- **Aggregation.** Which rows count toward the public hit rates (not-testable rows, placeholder rows,
  judge versions) is the operator's published rule, described in `corrections[]`; `scope.aggregate_rules`
  notes that those rules read columns outside the hash. The rows are hashed; the choice of which rows
  to count is not.
- **Reach of the anchors.** Each external layer holds only from its own `since` date.

## Corrections, versions, and what not to hide

- `get_system_card().corrections[]` — e.g. the 2026-11-20 correction: interval calls computed while a
  bar had prices but no indicators used placeholder confidences (`confidence_at_signal = 0.45`); rows
  from 2026-11-12..18 (≥ 23,186 KR, ≥ 51,688 US interval rows plus inherited combined rows) are in
  public calibration figures before that date, and figures from 2026-11-20 exclude identified
  placeholders (`placeholder_excluded_n`). Mention it whenever the cited window overlaps.
- The 2026-12-03 correction changed descriptions, not numbers: 240m and 1d calibration cells had been
  described as 30-minute outcomes, the two confidences were served without definitions, and
  `state_prior_lift`, `position_prior` and the state-cell tags in decision reasons were shown without
  saying their inputs are frozen. Those inputs now carry `frozen_old_definition`, defined once in the
  response's `frozen_inputs`; they are recorded for comparison and do not change `signal_score`.
- Version stamps worth quoting: `_value_signals.schema_version` (1.3), `get_prediction_accuracy.meta.
  schema_version` (1.2), `entity_context.v2`, `get_signals.policy_version` (2026-11-19-r1),
  `get_signal_calibration.full_data.meta.policy_version` (2026-11-19-r1), `recipe_version v1`.
- `explain_decision`: the verdict object was replaced by the descriptive `overall_assessment` on
  2026-10-18 — do not report a "verdict".

## Phrasing templates

Slots in braces come from the live response.

- Signal: "…bias {bias} (score in `detail`, policy B), regime stage {regime_label}; the same-cell 24 h
  hit rate is {hit_rate} vs a {baseline} majority baseline (n={n}, {window_days} days) —
  `{skill_status}`, so read this as context, not a forecast. Signal bar {data_as_of}, {basis} data."
- Track record: "Across {N} forecast cells, {edge_cells_total} beat their persistence null;
  {anti_predictive_cells_total} are anti-predictive; average hit {x} vs a {y} persistence baseline.
  Losses are published alongside wins."
- Paper windows: "Simulated paper book, fees and taxes not included: since {all_time.start}
  {cumulative_return_pct}% (MDD {mdd_pct}%, {closed_count} closed trades); last 90 days
  ({trailing_90d.start}–{trailing_90d.end}) {cumulative_return_pct}%. {A method change on {date} falls
  inside the 90-day window.}"
- Integrity: "A {chain_length}-day SHA-256 chain, self-verified (`ok`), latest public anchor
  {latest_public_anchor.day} with a Wayback copy and an OpenTimestamps proof. Bitcoin timestamps fix
  history from {opentimestamps since} forward; earlier rows are reproducible but not externally
  timestamped."

## Red flags (do not do these)

| Temptation | Why it is wrong |
|---|---|
| "Confidence 0.75 → 75% chance" | raw confidence is flat ~50%; `confidence_calibrated` is the bucket's past hit rate, and 0.43 there |
| "Accuracy 65%" without a baseline | regimes are sticky; 65% can be below the majority class |
| Quoting a skill figure for `signal_skill_prereg` between checkpoints | the test serves numbers only at 60 and 120 valid days; give `status` and `valid_days` |
| Ranking symbols by `detail.signal_score` | policy B; no cell is `skill_proven`, so score order carries no measured meaning |
| "1d signal, so next-day direction" | a 1d cell measures the change 30 minutes to 6.5 hours after the signal, and most 1d rows expire ungraded; quote the response's own horizon |
| "Learned confidence 1.0, so the engine is certain" | it is data sufficiency — enough strategies matched — and sits near 1.0 on most rows |
| Quoting only the window that looks best | windows are fixed in advance; give `all_time` first, then a recent window, each with dates and n |
| "Publicly anchored since March" | git 2026-07-20, OpenTimestamps 2026-08-18; earlier history is reproducible-only |
| "The book returned −958%" | that is a sum of per-trade percent returns, not a portfolio return |
| Quoting a hit rate from before 2026-10-01 next to a current one | the macro label definition changed 2026-09-30 |
