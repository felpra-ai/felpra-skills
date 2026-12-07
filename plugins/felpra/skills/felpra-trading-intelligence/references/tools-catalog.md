# Tool catalog — FELPRA Trading Intelligence `2.0.0`

Verified by `tools/list` and live `tools/call` against `https://api.felpra.ai/mcp` on 2026-11-29.
The server update of 2026-11-30 (new parameters `resolved_day`, `format` and `bias_filter`, and the
response fields noted below) was checked the same day; the update of 2026-12-01 (track-record
windows, `get_regime_changes`, the pre-registered skill test and the skill-cell bounds) against live
responses on 2026-12-01; the update of 2026-12-03 (the signal judgment horizon, the confidence
definitions and frozen-input labels) against live responses on 2026-12-04, as was the update of
2026-12-04 (`get_macro_context` `instrument`, the global summary's `overall_basis`,
`validation.scope` in compact views).
22 tools, all read-only (`readOnlyHint: true`, `destructiveHint: false`, `openWorldHint: false`).
Only `get_account_status` needs a connected account; everything else works unauthenticated on the
free tier.

- Markets: `crypto`, `kr_stock`, `us_stock` (aliases `coin`, `kr`, `us`, any letter case are accepted
  wherever a market is expected — except `get_signals.market_id`, whose enum lists only the three ids).
- Bars: crypto `15m / 30m / 240m / 1d`; KR and US `5m / 15m / 30m / 1d`; every market also has a
  `combined` roll-up. `get_signals` returns an error for an interval the market does not have.
- No tool returns an absolute price. Price-derived values: `change_pct` (context tools) and
  `profit_loss_pct` (trades, performance).

Contents: Shared response envelope · 1. Discovery and entry (`get_system_card`, `get_daily_brief`,
`get_regime_changes`, `search`, `fetch`) · 2. Entity context (symbol, group, market, macro, news) · 3. Signals
(`get_signals`, `explain_decision`) · 4. Track record, calibration and the ledger · Plan and auth
matrix · Cost notes

## Shared response envelope

Most "report" tools (`get_signals`, `get_daily_brief`, `explain_decision`, `get_trade_history`,
`get_prediction_accuracy`, ledger/calibration/leaderboard/performance tools) return:

| Key | Content |
|---|---|
| `ai_summary`, `summary_for_user` | one-paragraph summary, already time-stamped: `ai_summary` in English for the model, `summary_for_user` in Korean for quoting (the system card's `field_definitions.languages` states the rule) |
| `ai_summary_generated_at`, `ai_summary_ttl_seconds` | when the summary was built and how long it may be reused (900 s system card, 300 s brief, 60 s signals, 30 s trade history) |
| `full_data` | the structured payload described below |
| `_llm_summary` | same text as `ai_summary`, for models that read underscore keys |
| `_value_signals` | `tier_default`, `tier_default_limits{daily,minute}`, `data_freshness_seconds`, `what_pro_unlocks`, `pricing_url`, `key_signup_url`, `schema_version` |
| `disclaimer`, `is_investment_advice: false`, `is_real_money`, `data_classification: "research_information_only"` | fixed envelope; pass the disclaimer on |
| `request_id`, `timestamp`, `_source{origin,data_source}` | traceability |
| `_next_actions[]` | suggested next tool with ready arguments — a hint, not an order to follow |
| `_followup_questions_for_user[]` | optional suggested questions (predictions tools) |
| `meta` | `data_type`, `execution`, `market_data`, `served_at`, `computed_at`, `computed_at_basis`, `data_as_of` (`data_as_of_by_market` on multi-market responses), `data_age_seconds`, `session_state`, `basis`, `cache`, `interpretation` |
| `corrections[]`, `gaps[]` | on some report tools (system card, prediction accuracy): published methodology corrections and known data-quality gaps — read them before quoting older figures |
| `score_interpretation`, `frozen_inputs` | beside signal values: the definitions of `confidence` (an indicator-quality heuristic) and `learned_confidence` (data sufficiency, marked `learned_data_sufficiency`); `frozen_inputs` (response top level, e.g. `explain_decision`) defines each input marked `frozen_old_definition` that the response contains (`state_prior_lift`, `position_prior`, state-cell tags in decision reasons) — recorded for comparison, they do not change the score |

`meta.computed_at_basis` says what `computed_at` is: `response_assembled` on most tools (the serve
time, not the data time), `latest signal bar`, or a `full_data` field. The data time is
`meta.data_as_of` (`meta.data_as_of_by_market` per market on a multi-market brief), a headline's
`as_of`, or a section's own `as_of`. `meta.basis` values seen live: `intraday`, `last_session`,
`delayed`, `always_open`, `per_market` (with `basis_by_market`), `not_applicable`,
`intraday_unverified`. A crypto response that knows its data time reads `intraday`, or `delayed`
once the data is more than 30 minutes old; `always_open` is left for crypto responses without a data
time. `bar_state: forming` means the bar is still open and its score can still be recomputed.

The five entity-context tools (`get_symbol_context`, `get_group_context`, `get_market_context`,
`get_macro_context` and `get_news_context`) return `entity_context.v2` instead:

`headline[]` (self-contained claims with `as_of`, `basis`, `horizon`, `calibration`), `meta`
(+ `schema_version`, `sections.*` counts), `entity`, `resolution`, `self`, `upstream[]`, `peers[]`,
`downstream[]`, `news[]`, `gaps[]`, `disclaimer`, `_next_actions`, plus tool-specific blocks
(`skill`, `structure_reliability`, `score_interpretation`, `score_exposure_policy` on group context;
`sentiment_policy` on news context). A headline's `calibration` quotes a confidence ECE only for a
cell with n ≥ 200 and quality `ok`, the rule the system card uses; for any other cell it says the
calibration is not quotable and why (for example `cell status non_monotone`).

Every link in `upstream / peers / downstream / news` reads `<entity> <relation> <target>` and carries
`relation`, `scope` (`direct` / `market_wide`), `evidence{kind: statistical|definitional|tag|hypothesis,
metric, value, n, lag_hours, as_of, source_table}` and often `target_observation`. `evidence.n` is the
sample size for `statistical` links; `definitional` links are basket definitions with no sample;
`hypothesis` links are tuned priors, not measurements.

---

## 1. Discovery and entry

### `get_system_card`
No parameters. One page about the service: identity, `status{stage,operator,sla}`, `coverage.markets`
(intervals, symbol counts), `freshness.pipeline` + ~20 named `components` (each
`ok|on_time|pending|market_closed|stale|late|empty|unknown`), `freshness.last_signal_cycle_at` per
market, `track_record.signal_24h` (cells with `n`, `days`, `hit_rate`, `baseline`, `edge`,
`edge_ci_low`, `edge_ci_high`, `anti`, `status`; `bounds` defines them; `cell_grain` = market × interval with all regimes pooled; each market's
cells come from its own latest snapshot, named in `snapshot_day_by_market`),
`track_record.signal_calibration_30m` (`ece`, quality `status`, `judgment` — when rows are graded),
`track_record.structure`, `track_record.windows_summary` (below), `track_record.signal_skill_prereg`
(the pre-registered skill test: `prereg_id`, `commit`, `committed_at_utc`,
`engine_version_under_test`, `checkpoints_valid_days`, `note`, `status`, `cells[]{family, market,
status, valid_days, evaluation_start, checkpoints[], next_checkpoint_valid_days}` —
`calibration-and-integrity.md`, "The pre-registered test"), `track_record.weak_spots[]` (worst
first, nothing filtered), `track_record.total`, `start_here[]`, `plans{your_plan, free_includes,
pro_adds[], how_to_get_pro}`, `field_definitions` (`meta`, `languages`, `confidence`,
`learned_confidence`, `track_windows`), and `corrections[]` when a methodology correction applies.
`track_record.windows_summary{window_policy, as_of, signal_24h, structure, paper, methodology_epochs}`
holds the fixed track-record windows (`calibration-and-integrity.md`, "Track-record windows"):
`signal_24h` (market × `combined`) and `structure` (market, 1d/1w/1M pooled) each carry `grain`,
`boundary_tz`, `attribution`, `min_n` (`signal_24h` also `min_days`), `columns`, `rows{market: [[…]]}` (arrays in `columns` order)
and `epochs_inside`; `signal_24h` adds `not_yet_available{windows, reason}`, `structure` its
`definition`; `paper` points to `get_performance_metrics` `full_data.windows`.
Served from a server cache of about 15 minutes (`meta.cache.age_sec`); summary TTL 900 s, the same
span, so a re-call inside it returns the same card. The server's instructions say
"Start here: call `get_system_card` first": make it the first FELPRA call of a conversation, then
reuse the card rather than calling it per answer (SKILL.md, "Before the first call").

### `get_daily_brief`
| Param | Type | Default | Notes |
|---|---|---|---|
| `market` | enum `all`·`crypto`·`kr_stock`·`us_stock` | `all` | aliases and any case accepted |
| `view` | enum `full`·`compact` | `full` | `compact` leaves out methodology text — see below |

Returns `narrative` (time-stamped prose), `market`, `brief_mode` (`weekend`, `kr_session`,
`us_session`, `pre_open_*`, `post_close_*`), `next_session_open_at{market: ISO}`, `macro_regime`
(`regime` `risk_on|neutral|risk_off`, `regime_score` 0.5–1 strength — not a probability, `regime_signed`
−1..1, `as_of`, `stale`, `unavailable_reason`, `categories[{category,sample_count}]`, `total`, `basis`),
`top_ranked_signals[]`, `last_session_signals[]` **plus** `top_ranked_signals_filter` /
`last_session_signals_filter` (`by`, `removed_count`, `removed_by{stablecoin_fiat, skill_gate,
session_split}`, `cell_status`, `see_instead`, `note`), `market_breadth{market:{symbols, by_bias{
positive,neutral,negative}, basis}}`, `yesterday_trades{total,winning,losing}`, `winning_count`,
`losing_count`, `active_predictions_count`, `primary_market`, `meta{data_window,
top_ranked_signals_criteria, skill_cells, signal_edge_evidence_note, windows, source, interpretation}`.
On `market: "all"`, `meta.data_as_of_by_market` gives each market's data time.

Only `skill_proven` cells may appear in the rankings, so both ranking lists are empty while
`skill_proven` is 0 — the filter block gives the removed counts and says what to use instead.
One call replaces a three-market sweep.

The two `*_filter` blocks sit at the top level of the response, beside `full_data`.
`yesterday_trades` also carries `by_market{market: {total, winning, losing, avg_pnl, session_date,
window, market_status}}`. For KR and US, `market_status` has `session_state`, `calendar_date` (the
local date its flags such as `early_close` refer to) and, while the market is closed,
`last_session{date, close_local}` with `early_close` (US) or `special_session` (KR, when that session
ran on special hours), so a closed market's last session — a US early close included — is named
directly. `meta.skill_cells` states its `cell_grain` (market × interval ×
regime), `meta.skill_cells.distribution_by_market` gives skill-status counts per market and
`meta.signal_edge_evidence` the per-score-bucket 24 h hit rates against the market base rate. The
tool description states the skill gate too.

In `summary_for_user` (Korean) and the English `ai_summary`, the paper win rate is followed by one
sentence that separates it from skill cells: the win rate counts simulated trades that closed with a
gain (fees not included) and runs high when the whole market rose; skill cells test 24 h direction
calls against the majority-class baseline. There is no such sentence when the session had no trades.

`view: "compact"` keeps the summaries, `market_breadth`, `yesterday_trades` (each `market_status`
without its `basis` and `holiday_calendar`), `meta.data_window`, `meta.skill_cells`, the two filter
blocks (without `session_split_rule`) and the response `meta`. It leaves out the rest of
`full_data.meta` (ranking criteria, `signal_edge_evidence` and its note, `windows`, `source`; the
`interpretation` text becomes a pointer), `macro_regime.basis` and `categories` (`total` stays) and
`_llm_summary`; `full_data.narrative` becomes a pointer to `summary_for_user`.
`response_view{view, omitted[], full_view}` lists what was left out.

### `get_regime_changes`
`since` (a `next_cursor` from an earlier response), `hours_back` (24; max 72 free, 720 Pro),
`market` (`all`/`crypto`/`kr_stock`/`us_stock` — global and macro changes are always included),
`symbols` (up to 10, Pro), `include_provisional` (false), `limit` (20, max 50).
`full_data{window{from,to}, checked_through, next_cursor, total, returned, truncated,
events[{event_id, level, entity{id,type,market,name}, interval, kind:"state_change", variable, from,
to, status, first_seen_at, confirmed_at, as_of, basis, prior_state_days, base_rate{value,n}}], gaps[],
rules, scope, feed_status{last_run, stale}}`. Confirmed = held for 2 daily snapshots (3 for groups); events are observed label
changes, not forecasts. With `since`, events come in `event_id` order and `next_cursor` continues
without gaps or repeats. `meta.next_update_at` hints when to poll again.

### `search`
`query` (string, required). ChatGPT-connector discovery over the live surface: returns
`results[{id,title,url}]` where `id` is `signal:{market}:{symbol}`, `tool:{name}` or `resource:{uri}`.
Corpus rebuilt at most every 10 minutes; ticker/company names resolve to `signal:…` first. Every
returned id is fetchable. Empty results carry a `note` about coverage, not an error. The corpus
holds no news: for a topic or event, use `get_news_context`.

### `fetch`
`id` (string, required) — `tool:{name}` (its full documentation), `resource:{uri}` (live data;
`resource:market://global/summary` is the macro overview: `full_data.overall{regime, score}`,
`full_data.categories`, `full_data.updated_at` and, when it fits the response budget,
`full_data.overall_basis` — W5 in `workflows.md`), or `signal:{market}:{symbol}`. Returns
`id, title, text` (JSON string for resource/signal ids), `url`, `metadata{kind,uri,source}`. Use it in
clients without MCP resource support (e.g. Gemini) instead of a resource read.

---

## 2. Entity context (`entity_context.v2`)

All five take a `question` string (optional) used only for service analytics — never put personal
information in it; it does not change the response.

All five also take `view` (`full` default | `compact`; any case). `compact` keeps `headline`, `meta`,
`entity`, `resolution`, `self` (with `conflicts`), `gaps`, `skill` and `score_exposure_policy`, and at
most 3 links per section in server order (`meta.sections` `returned` and `truncated` count this cut),
with each link's `evidence.validation` reduced to `status`, `verdict`, `scope` and `tool`. It leaves out
`reliability_definition`, `sentiment_policy`, `self.change_basis_note`, `self.event_proximity_note`,
news `target.impact_method` and the methodology notes in `meta.interpretation`; the reading notes
stay (score is not a probability, `confidence_calibrated` is not P(up), regime stage, how to read a
link, association is not cause, `market_wide`, `impact_level`, `gaps`). A `conflicts[].note` repeated
across intervals or links keeps its text once; later copies point to the first.
`response_view{view, links_per_section, omitted[], full_view}` lists what was left out. Any other value
returns `invalid_parameter` with `allowed_values`.

The 32 KB response budget is applied after the view, to full and compact responses alike. When it
shortens arrays it adds `payload_budget{truncated, over_budget, limit_bytes, bytes_before,
bytes_after, trimmed[{path, returned, total_available}], truncated_note}`. `meta.sections` is not
updated for that cut — it still counts the links from before it — so take the delivered count from
`payload_budget.trimmed`.

### `get_symbol_context` — one stock or coin
| Param | Type | Default |
|---|---|---|
| `symbol` | string (**required**) — ticker, KRX 6-digit code, or name | — |
| `market_id` | enum `crypto`·`kr_stock`·`us_stock` | `null` |
| `limit` | int, links per section (max 50) | `8` |
| `view` | enum `full`·`compact` | `full` |

`resolution.status` is `resolved`, `ambiguous` (with `candidates[]` each carrying a ready `call`
string) or `not_covered` (with `note` listing supported markets/entity types). For a resolved symbol:
`self.signal.{combined,1d,5m,…}` each with `bias`, `regime_label` (7-stage relative position),
`confidence_calibrated`, `skill_status`, `bar_state`, `conflicts[]`, `reliability{bucket, hit_rate_24h,
baseline_24h, baseline_kind, n, ci95, verdict, as_of}` and `detail.signal_score`;
`self.change{change_pct, change_basis, as_of, interval, prev_bar_date, close_basis, change_since,
change_window_minutes}` (in the first 60 minutes after the crypto KST day boundary also `change_note`
and `prev_day_change_pct`, the last completed day's change);
`self.change_basis_note`; `self.event_proximity{event_type, event_at, time_precision, days_to_event,
window, signal_as_of, pre_event_signal, source, …}` (only while a scheduled earnings or ex-dividend
date is inside its volatility window; `self.event_proximity_note` explains it);
`self.market_regime{regime, score, as_of}`;
`self.global_macro_regime{regime, score, as_of}`; `upstream` (its group, macro/ETF/basket instruments,
symbols that move before it; a `macro_instrument` link's `target.call` is the `get_macro_context`
call scoped to that instrument), `peers` (symbols that follow it), `news` (the same headline within
30 minutes is one row, its copies counted in `evidence.same_title_n`); `gaps[]` (what is untracked,
stale or not applicable — `peers`/`downstream` are often empty for a single symbol by design);
`skill{definition, cells}` with `edge_ci_low`; `reliability_definition`; `score_exposure_policy`.

### `get_group_context` — sector, theme, ETF or index basket
`group` (**required**: group id such as `kr_semiconductor`, `technology`, `broad_index`,
`dominance`; a sector word such as `반도체`, `energy`; or an ETF ticker like `QQQ`), `market_id`,
`limit` (8; members default 10), `question`.
`self` carries `group_id`, `market`, `members`, `regime_dominant`, `regime_avg` (0–6 stage average),
`direction_basis` (volume-weighted member regime stage — **not** a price return), and
`per_interval{1d,1w,…}{role, direction, regime_avg, symbol_count, reliability{verdict,…}}`.
Also returns `skill`, `structure_reliability`, `score_interpretation`, `score_exposure_policy`.

### `get_market_context` — a whole market
`market` (**required**: `crypto`/`kr_stock`/`us_stock` or a word such as `KR`, `국장`, `코스피`,
`US`, `미장`, `나스닥`, `코인`), `limit` (8), `question`.
`self{structure_regime{regime,score,as_of}, groups_tracked, global_macro_regime{regime,score,as_of}}`;
`upstream` = macro categories with tuned `prior_sensitivity` (`evidence.kind: hypothesis`,
`lag_hours`, `tuned_at`); `downstream` = its groups ordered by distance from the middle regime stage;
`gaps` explains anything withheld (e.g. cross-market co-occurrence scores withheld as count ramps).

### `get_macro_context` — one macro factor
`macro` (**required**: `bonds`, `commodities`, `credit`, `energy`, `forex`, `inflation`, `liquidity`,
`vix`, a word such as `금리`, `달러`, `유가`, `변동성`, or an instrument such as `^VIX`, `HYG`,
`DX-Y.NYB` — an instrument here selects its whole category), `limit` (8), `question`, `view`,
`instrument` (optional: an id from `self.instruments`, such as `HG=F`, or its exact name as listed
there, such as `구리`; narrows only the downstream symbol lead-lag links to that instrument, before
`limit`).
`self{category, regime_avg, regime_dominant, instruments_tracked, instruments[{id, name}],
per_interval{1M,1d,1w,…}{role, direction, regime_avg, regime_dominant, instruments,
indicator_direction, risk_implication}}`; with `instrument`, also `self.instrument_scope{input,
status, applies_to, instrument, name, category, reason, call, candidates}` — `status` is `scoped`,
`other_category` (with the right `call`), `ambiguous` (`candidates[]`, each with a `call`),
`not_a_member` or `unavailable`, and anything but `scoped` returns no instrument links (a `gaps` row
says so); `downstream` = the markets the engine assumes it affects (tuned priors, listed first) and
the symbols its instruments lead, each symbol link with `target.call` — without `instrument`, one
link per leading instrument (`evidence.lead_symbol`), so a stock can appear more than once;
`upstream` = macro categories linked to it. The compact view keeps three downstream links and the
market priors come first, so read instrument links in the full view.

### `get_news_context` — a news item or keyword
`news` (**required**: an id from `news[].target.id` in another response, or a 2–60 character keyword
matched against titles and English titles — an English keyword as whole words, a Korean one as any
part of a title), `days` (7, max 14; ignored for an id), `limit` (8), `question`, `view`.
For a keyword: `self{keyword, match_fields, window_days, matches, last_match_at}` (+ `entity_link`
when the keyword names a company FELPRA links news to); for an id: `self{id, title, title_original,
published_at, source, item_kind, sentiment_label, impact_level, event_type}`. `downstream` =
market/symbol/topic tags with counts, market tags first; `news[]` = matching items (5 at the default
`limit`, up to 30), each `target{id, type, item_kind, title, source, published_at}` with
`sentiment_label` and `impact_level` on feed items — an item marked `item_origin: raw_tap` has
neither, and no id this tool can open. No article text or URL is served. `sentiment_policy`, when
present, reports withheld items whose language the English FinBERT model cannot judge. Tags are
pipeline rules, not measured market impact.

---

## 3. Signals

### `get_signals`
| Param | Type | Default | Notes |
|---|---|---|---|
| `market_id` | enum `crypto`·`kr_stock`·`us_stock` | — (**required**) | |
| `symbol` | string | `null` | preferred; omit to scan the market |
| `coin` | string | `null` | legacy alias of `symbol` |
| `interval` | enum `5m`·`15m`·`30m`·`240m`·`1d`·`combined` | `null` | per market: crypto `15m`/`30m`/`240m`/`1d`, KR and US `5m`/`15m`/`30m`/`1d`, plus `combined`; any other returns `invalid_interval` |
| `bias_filter` | enum `positive`·`neutral`·`negative` | `null` | filters on `bias`, the score sign by the ±0.1 rule; combines with the other filters |
| `action_filter` | enum `buy`·`sell`·`hold` | `null` | legacy: the engine's internal action label, which responses do not show — use `bias_filter` |
| `min_score` / `min_confidence` | number | `null` | filters on `detail.signal_score` / `confidence` |
| `limit` | int | `50` | max 500, clamped; the 32 KB payload budget trims before that |
| `hours_back` | int | `24` | |

`signals[]` rows: `symbol`, `interval`, `confidence` (raw — an indicator-quality heuristic,
defined in `score_interpretation.confidence`), `confidence_calibrated`,
`indicators{rsi, macd, mfi, atr, adx}`, `wave_phase`, `pattern_type`, `volatility`, `strength`,
`strategy_match`, `reason` (Korean; a win-rate or confidence fragment left in it is an uncalibrated
strategy internal — `reason_uncalibrated_note` says so when one is present), `timestamp`, `timestamp_str`, `bias`, `skill_status`,
`reliability{bucket, verdict, n}`, `warnings{}` (only flags that are true), `detail{signal_score,
integrated_components}`. Plus `stats{total, positive_count, neutral_count, negative_count, db_count,
detail{avg_score}}`, `returned`, `limit`, `truncated`, `total_available`,
`total_available_is_lower_bound`, `truncated_note`, `latest_by_interval{iv:{confidence_calibrated,
timestamp, timestamp_str, age_minutes, bias, skill_status, reliability, detail}}`,
`common{currency, risk_level}` + `common_note` (row values win), `signals_order` ("newest first, then
symbol — not by score"). For one symbol prefer `latest_by_interval` over the row list.

### `explain_decision`
`market_id` (**required**), `symbol` (**required** — a ticker or KRX code such as `BTC`, `eth`,
`005930`, in any letter case; responses use upper case; pass a code, not a company name),
`include` (`["history","feedback","roles"]`, optional).
Returns `signal{…, confidence, reason, pattern_type, market_condition, bias, skill_status,
reliability, detail}`, `signal_narrative`, `recent_decisions[]` + `recent_decisions_meta{count, reason,
interpretation}`, `recent_news_causality[]` (`anticipation_ratio`, `lead_time_minutes`,
`precursor_score`, `confidence`) with `recent_news_causality_scope` and
`recent_news_causality_verification: "UNVERIFIED"`, `news_narrative`,
`decision_fingerprint{signal_id, interval, role_hint, match_grade, role_match_count,
mtf_pass_count, first_emission_at, detail.first_emission_score}`, `historical_pattern{role_hint,
regime, match_grade, interval, sample_count, hit_count, miss_count, hit_rate, avg_profit_pct,
median_profit_pct, avg_confidence, is_trustable, hit_rate_status}` + `historical_pattern_scope`
(pooled across symbols sharing the combo — not this symbol's own record), `overall_assessment{bias,
text, evidence_basis{…}, detail{score}}`, `decision_time_basis`, `session`. `overall_assessment` is
descriptive by design: it replaced the old verdict object on 2026-10-18.
With `include`, an `included` block is added: `included.history{interval, latest_signal,
recent_history}` and/or `included.roles{roles{timing, trend, swing, regime — each with interval,
confidence, strength, indicators, bias, role_direction, role_direction_score, skill_status,
reliability, detail}, role_intervals, role_intervals_note, hierarchy, combined, gaps, meta}`.
`roles.roles.timing` uses the shortest interval (15m for crypto), `regime` the 1d interval, and
`combined` is the multi-interval synthesis. Only the combined interval carries 24 h reliability.
`historical_pattern.hit_rate` is served as `null` with `hit_rate_status: no_baseline`
(`accuracy_policy`: no hit rate without a baseline). `included.roles.hierarchy` carries
`alignment_score` / `alignment_type` / `position_key` on the engine basis and the same three with a
`_stage1` suffix on the final blended role scores, plus `engine_regime` and an `interpretation` text;
`roles[*].bias` (score sign) and `roles[*].role_direction` (learned role direction) are different
quantities. A state-cell tag in a decision reason (`상태셀L{n}+x`) is a frozen legacy adjustment of
at most ±0.05 to the paper-trading threshold, crypto only since 2026-11-19; `frozen_inputs` defines it.

---

## 4. Track record, calibration and the ledger

### `get_performance_metrics`
`market` (**required**: `coin|kr|us|all`, aliases accepted; `all` = fixed 1/3 across three books),
`account_type` (**required**: `paper` | `live`; `live` returns an explicit no-data error until
real-money records exist), `window_start` (default `2026-06-16`, the public anchor), `window_end`
(default today KST), `include_daily_curve` (false), `book` (`exploit` | `explore` | `legacy` | `all`).
`full_data{market, account_type, window{start,end}, capital_model{type: synthetic_fixed_book,
book_slots: 400, position_notional, daily_return_formula, public_anchor, note}, metrics{trading_days,
cumulative_return_pct, annualized_return_pct, mdd_pct, sharpe, sortino, calmar, annualization_factor,
equity_end}, monthly_returns, totals{closed_count, win_count, win_rate_pct}, windows[],
reference_all_time, methodology_epochs}`. `windows[]` holds the fixed windows (`all_time` from the
anchor or the book's first trade, calendar years, `trailing_90d`, `trailing_30d`), each rebased to
100 at its own start on KST close dates, with `metrics{cumulative_return_pct, mdd_pct, closed_count,
win_rate_pct}` (`null` rates below 30 closed trades or 5 trading days) and `epochs_inside`; a
`window_start` other than the anchor adds a `custom` row, and any non-default window adds
`reference_all_time`, the latest all-time row. Fixed window → same inputs reproduce the same numbers,
except `reference_all_time`. The external summaries give `all_time` first, then `trailing_90d`.
`costs_included: false`, `paper_trading_notice` present.

### `get_account_status`
No parameters. **Requires a connected account or API key**; without one the HTTP call returns
`401` with `{"error": true, "error_code": "account_required", "action": "connect_account",
"retryable": true, "reason": "This tool needs a connected FELPRA account. …"}`. With an account:
`full_data{principal: oauth|api_key, plan, usage{daily_limit, daily_used, minute_limit, …},
account_id, connected_app}`. Use only when the user asks about their own plan or remaining quota.

### `get_prediction_accuracy`
`category` (bonds, forex, vix, commodities, credit, liquidity, inflation, energy), `target_market`
(enum, aliases), `compact` (true), `forecast_only` (false), `limit` (0–200), `granularity`
(`cell` | `monthly`; `monthly` ignores compact/forecast_only/limit).
`summary` (per category/market in compact=false), `edge_cells[]`, `anti_predictive_cells{count,
omitted_in_compact_view}`, `edge_cells_total`, `anti_predictive_cells_total`,
`edge_cells_beating_majority_total`, `cells{total, returned, truncated, forecast_only, limit}`,
`accuracy_metric_common{window: "since_2026-10-01", baseline{primary: "max", persistence_window:
"cumulative"}}`, `accuracy_definition`, `meta{total_category_target_lag_cells, total_samples,
sample_count_filter, baseline_accuracy, primary_baseline: "persistence_accuracy", label_definition_
change_at: "2026-09-30T15:55:00+00:00", target_market_id_map, interpretation}`, plus
`signal_gauge_v2`, `known_biases`, `ledger_health` (omitted in the compact view — set
`compact: false` to read them).
Per-cell: hit rate, `persistence_accuracy` (the null model), `skill_score` with `skill_ci_95`,
`n_nominal` vs `n_effective`, `accuracy_v2_only`, `horizon_type`, `lifecycle_state` — the compact view
leaves out `skill_ci_95`, `n_effective` and `accuracy_v2_only`, so an audit that cites them uses
`compact: false`. `meta.schema_version` is this tool's payload version and
`_value_signals.schema_version` the shared envelope's; the two can differ.

### `get_active_predictions`
`target_market`, `limit` (20). `predictions[{source_category, regime_change, target_market,
predicted_shift, lag_hours, confidence, created_at}]`, `meta{total_active, returned, limit, source_table,
interpretation}`. `confidence` is a heuristic weight (category confidence × sensitivity), not a
measured hit rate. These are forecasts recorded before their outcome is known.

### `get_resolved_predictions`
`target_market`, `source_category`, `day` (`YYYY-MM-DD`, UTC prefix of `created_at`),
`resolved_day` (`YYYY-MM-DD`, UTC prefix of `resolved_at` — includes rows created on earlier days),
`status` (`all`|`resolved`|`open`), `format` (`rows` by default, or `canonical`), `cursor` (0),
`limit` (100, max 500). A malformed `day`, `resolved_day` or `status` returns an error rather than an
empty page. Cursor-paginated (`next_cursor`, `has_more`); the next-page action in `_next_actions`
keeps the same filters. With a day filter, `day_totals{basis, day, rows, limit, pages_at_limit}`
counts the whole day (with `resolved_day`, also `created_day_min` / `created_day_max`).

- `format: "rows"` returns `predictions[]{id, source_category, source_regime_change, target_market,
  target_market_id, predicted_regime_shift, lag_hours, confidence, created_at, resolved_at, outcome,
  actual_regime_shift, lifecycle_state_at_creation, judge_version}`. `target_market` keeps the stored
  value (`coin_market` / `kr_market` / `us_market`), which is the value the hash covers;
  `target_market_id` names the same market as `crypto` / `kr_stock` / `us_stock`.
- `format: "canonical"` returns `lines[]` — each row as its recipe line, the created form for `day`
  and the resolved form for `resolved_day` — with `canonical_form` and `meta.hash_rule` (join the lines
  of every page in id order with `\n`, SHA-256 the UTF-8 bytes, compare with that day's entry). It
  needs exactly one of `day` / `resolved_day` and no other filter. Two such calls recompute one day
  (`calibration-and-integrity.md`).

This is the raw evidence a third party recomputes the daily hashes from; each page costs one call.

### `get_ledger_integrity`
`days` (30, max 400 → up to 400 chain entries). `recipe_version` (`v1`), `recipe` (exact canonical
recipe text), `scope` (the chained table, hashed and unhashed columns, what is not chained, and how
aggregate rules relate to the hash), `time_resolution` (`unit: utc_day`, what a match shows and does
not show), `chain_length`, `first_day` (`2026-03-22`), `last_day`, `entries[]{day, created_count,
resolved_count, created_hash, resolved_hash, prev_chain_hash, chain_hash, computed_at}`,
`external_anchors{layers[]{type, since, cadence, what, visibility}, latest_anchor{day, chain_hash},
latest_public_anchor{day, chain_hash, url, published_at, url_en, wayback[], verified_against_ledger,
anchor_age_days, publish_rule, next_publish_check_kst, overdue_after_days}, honesty_note}`,
`self_verification{verified_at, recomputed_days[], recomputed_mismatch[], rows, link_mismatch,
day_gaps, bad_genesis, ok}`, `verification_hint`. Hashes are computed once per UTC day close and are
append-only at the serving-role level. `_next_actions` carries the two canonical
`get_resolved_predictions` calls for the latest day, ready to run.

### `get_signal_calibration`
`market_id`, `interval`, `variant` (`v1` raw heuristic confidence, default; `v2` outcome-based shadow
confidence accumulating since 2026-07-21). `snapshot_day`, `variant`,
`markets{market: {snapshot_day, stale, intervals{iv: {buckets[{bucket, n, hits, observed_accuracy,
baseline{method: "stated_confidence_midpoint", value}}], n_total, ece, quality{status, max_drop, note}}},
all_intervals, all_intervals_excluding_withheld, withheld_intervals, observation_window_utc}}`,
`meta{variant_note, realized_hit_definition, judgment_horizon, confidence_definition,
confidence_source, cell_quality_rule, aggregation_note, ece_method, sample_caveat, interpretation,
policy_version}`. `verify_at` is 30 minutes after every signal, but 240m and 1d rows wait for a later
bar of their own interval and expire 6.5 hours after the signal, so a `1d` cell measures a change over
30 minutes to 6.5 hours, not a day-ahead outcome (`meta.judgment_horizon` has the full rule).
`meta.confidence_source` says which raw confidence the v1 buckets use: the value recorded when the
prediction was logged (from 2026-10-27), else the signal row's latest value.

### `get_structure_calibration`
`market_id`, `group_name` (e.g. `layer1`, `defi`, `sector`, `broad_index`), `limit` (50, max 500),
`include_history` (false), `days` (90). `calibration[]{market_id, group_name, interval,
regime_bucket, hit_rate_ema, avg_return_ema, sample_count, updated_at, baseline{method, value,
window}}`, `returned`, `limit`, `truncated`, `total_available`, `baseline{metric:
"majority_class_baseline", note, by_market}`, `meta{total_entries, total_samples}`,
`history[]` when requested. Level 2 (group direction) — measurement, not a claim of edge.

### `get_strategy_leaderboard`
`market_id` (`crypto` default), `target_market` (alias), `top_n` (20), `limit` (alias of `top_n`),
`min_trades` (10 — but the served `metric_gate.min_trades` is **30**, and `meta.min_trades_filter`
shows the value actually applied), `include_per_symbol` (true).
`leaderboard[]` (GLOBAL pool, `strategy_id`, `win_rate`, `profit_factor`, … — may include synthesized
win rates), `per_symbol_leaderboard[]` (the primary measured-edge surface),
`leaderboard_excluded_insufficient_sample`, `leaderboard_filter`, `metric_gate{min_trades, note}`.
Empty `leaderboard` with `meta.total_entries: 0` means nothing cleared the gate — report that.
These rows
are strategy-search backtest and self-play results on historical bars, not paper trading
(`meta.data_type: backtest_research`; top-level `performance_basis: backtest_selfplay`), and each row is the
best of many tried strategies: state that selection bias next to any win rate or profit factor you
quote. Realized paper results are `get_performance_metrics`. Strategies on stablecoins are removed
(`per_symbol_leaderboard_filter.removed_by.stablecoin_fiat`, inside `full_data`).

### `get_trade_history`
`market_id` (**required**), `outcome` (`all`|`win`|`loss`), `limit` (50, max 1000), `action_filter`
(`all`|`buy` (opens)|`sell` (closes)), `min_pnl`, `max_pnl`, `hours_back`, `symbol`, `book`
(`exploit`|`explore`|`legacy`|`all`).
`trades[]{symbol, action, profit_loss_pct, entry_timestamp, exit_timestamp, holding_duration,
holding_time_str, exit_time_str, time, signal_pattern, created_at, entry_confidence, fractal_score,
mtf_score, cross_score}` — **no entry or exit price**, returns only in percent. `stats{total_trades,
wins, losses, win_rate, avg_pnl, sum_of_trade_pct, mean_trade_pct, aggregation}` with `stats_scope`
(stats are computed over the scanned set, up to a 1000-row scan cap, not over the returned rows),
`returned`, `truncated`, `total_available`, `common{confidence_level, ai_score, ai_reason}`.
Free plan serves **closed** trades only, published 24 hours after the close; Pro adds live positions
and real-time history.

---

## Plan and auth matrix

| Surface | Free (no key) | Pro (`X-API-Key`) |
|---|---|---|
| Core context tools, all verification tools (accuracy, predictions, ledger, calibration, leaderboard) | yes | yes |
| `get_trade_history` | closed trades, 24 h delay | real-time, plus live positions and decision logs |
| Entity context links | links touching the requested entity | full correlation / lead-lag maps, bulk export |
| Limits | 1,500 calls/day per IP, 60/min | 50,000/day per key, 200/min |

Source: `/pricing` and `get_system_card().full_data.plans`. Pro is request-only at
`https://api.felpra.ai/keys`; billing starts after the operator's public SLA gate, and no price is
published today.

## Cost notes

- `initialize` and `tools/list` were observed **not** to decrement the daily quota; every
  `tools/call` decrements by 1 (verified 2026-11-29 via `X-RateLimit-Daily-Remaining`).
- Heaviest calls: `get_signals` without `symbol` (whole-market scan), `get_resolved_predictions`
  with `limit: 500` in the default `rows` format (the `canonical` format is a fraction of that size),
  `get_ledger_integrity` with `days: 400`, `get_prediction_accuracy` with
  `compact: false`. None is expensive in quota — one call each — but they return large payloads that
  cost context window, and `get_signals` trims at ~32 KB regardless of `limit`.
- Cheapest high-value calls: `get_system_card`, `get_daily_brief`, `get_symbol_context`.
  `view: "compact"` cuts the brief and the link-heavy context responses to about half; light ones,
  such as a coin with few stored links, shrink less.
