# Tool catalog — FELPRA Trading Intelligence `2.0.0`

The 17 tools the free plan lists, verified by `tools/list` and live `tools/call` on the public server
on 2026-12-22. All are read-only (`readOnlyHint: true`,
`destructiveHint: false`, `openWorldHint: false`). Only `get_account_status` needs a connected
account; everything else works without sign-in.

- Markets: `crypto`, `kr_stock`, `us_stock` (`coin`, `kr`, `us` and any letter case are accepted
  wherever a market is expected).
- Bars: crypto `15m / 30m / 240m / 1d`; KR and US `5m / 15m / 30m / 1d`.
- Position map roles by interval: `timing`, `trend`, `swing`, `regime` = crypto `15m`, `30m`, `240m`,
  `1d`; KR and US `5m`, `15m`, `30m`, `1d`.
- No tool returns an absolute price. Price-derived values are percent moves.
- The signal engine that produced `bias`, `signal_score` and `confidence` was stopped on
  2026-12-11 (`engine_status.retired_at`). Where a field below belonged to it, it is empty or its
  last record. Some tool descriptions on the server still mention those fields.

Contents: Shared response envelope · 1. Discovery and entry (`get_system_card`, `get_daily_brief`,
`get_regime_changes`, `search`, `fetch`) · 2. Entity context (symbol, group, market, macro, news) ·
3. Position map readings (`get_signals`, `explain_decision`) · 4. Predictions, ledger, paper trades
and account · Plan and auth matrix · Cost notes

## Shared response envelope

The "report" tools (`get_system_card`, `get_daily_brief`, `get_regime_changes`, `get_signals`,
`explain_decision`, `get_trade_history` and the prediction and ledger tools) return:

| Key | Content |
|---|---|
| `ai_summary`, `summary_for_user` | one-paragraph summary, already time-stamped: `ai_summary` in English for the model, `summary_for_user` in Korean for quoting (the system card's `field_definitions.languages` states the rule) |
| `ai_summary_generated_at`, `ai_summary_ttl_seconds` | when the summary was built and how long it may be reused (`x402-and-limits.md` lists the values) |
| `full_data` | the structured payload described below |
| `_value_signals` | `tier_default`, `tier_default_limits{daily,minute}`, `data_freshness_seconds`, `what_pro_unlocks`, `pricing_url`, `key_signup_url`, `schema_version` |
| `disclaimer`, `is_investment_advice: false`, `data_classification: "research_information_only"` | fixed envelope; pass the disclaimer on |
| `request_id`, `timestamp`, `_source` | traceability |
| `_next_actions[]` | suggested next tool with ready arguments — a hint, not an order to follow |
| `_followup_questions_for_user[]` | optional suggested questions |
| `meta` | `data_type`, `served_at`, `computed_at`, `computed_at_basis`, `data_as_of`, `data_age_seconds`, `session_state`, `basis`, `market_data`, `cache`, `interpretation`; plus the blocks below |
| `gaps[]` | `section`, `reason`, `detail` — read them before quoting (in `full_data` on report tools) |

Time and source blocks in `meta`:

- `current_basis` (`current_basis_by_market` on the brief) — `engine: "position_map"`, `status`
  (`current` · `last_session` · `unavailable`), `basis`, `decision_at` (when the cycle ran),
  `data_as_of` (newest bar the roles used; `null` for market-level counts, with
  `data_as_of_basis` saying why) and, when the market is closed, `reason`. Present on
  `get_symbol_context`, `get_signals`, `get_daily_brief`, `explain_decision` and in the text of a
  fetched `signal:` id. `get_market_context` gives the cycle time in `position_map.meta.as_of`.
- `data_as_of_by_section`, `basis_by_section`, `decision_at_by_section` — the time of a section that
  has its own (`position_map`, `full_data.position_map`). Cite these for that section.
- `engine_status` / `engine_status_by_market` — `state: "retired"`, `retired_at`,
  `last_engine_data_at`, `successor`, for responses that hold or would hold the old engine's values.
- `computed_at_basis: response_assembled` means `computed_at` is the serve time, not a data time.
- `basis` values: `intraday`, `last_session`, `delayed`, `always_open`, `per_market`,
  `not_applicable`, `intraday_unverified`.

The five entity-context tools (`get_symbol_context`, `get_group_context`, `get_market_context`,
`get_macro_context` and `get_news_context`) return `entity_context.v2` instead:

`headline[]` (self-contained claims with `as_of`, `basis`, `horizon`, `calibration`), `meta`
(+ `schema_version`, `sections.*` counts), `entity`, `resolution`, `self`, `upstream[]`, `peers[]`,
`downstream[]`, `news[]`, `gaps[]`, `disclaimer`, `_next_actions`, plus tool-specific blocks
(`position_map` on symbol and market context, `sentiment_policy` where news items were withheld).

Every link in `upstream / peers / downstream / news` reads "entity, relation, target" and carries
`relation`, `scope` (`direct` / `market_wide`), `evidence{kind: statistical / definitional / tag / hypothesis,
metric, value, n, as_of, source_table}` and often `target_observation`. `evidence.n` is the sample
size for `statistical` links; `definitional` links are basket definitions with no sample;
`hypothesis` links are tuned priors, not measurements.

---

## 1. Discovery and entry

### `get_system_card`
No parameters. One page about the service: `identity`, `status{stage,operator,sla}`,
`coverage.markets` (intervals, symbol counts, `universe_updated_at`), `coverage.macro_categories`,
`coverage.signal_recalculation`, `freshness{pipeline, degraded_components, components,
last_signal_cycle_at, status_vocabulary, retired_components}`, `start_here[]`,
`signal_preregistration` (below), `field_definitions`, `plans{your_plan, free_includes, pro_adds[],
how_to_get_pro}`. It holds no performance results.

- A component reads `ok`, `on_time`, `pending` or `market_closed` (healthy), `stale`, `late`, `empty`
  or `unknown` (degraded), or `retired` (stopped on purpose). `retired_components.<name>{retired_at,
  boundary_id, successor{name, last_cycle_at, state}}` names what replaced it: a retired component is
  not an outage.
- `signal_preregistration{prereg_id, document, commit, committed_at_utc, engine_version_under_test,
  checkpoints_valid_days, note, status}` records a skill test whose method was committed before any
  result. It carries no result; do not infer one.

Served from a server cache of about 15 minutes; summary TTL 900 s, the same span, so a re-call inside
it returns the same card. Make it the first FELPRA call of a conversation, then reuse it (SKILL.md,
"Before the first call").

### `get_daily_brief`
| Param | Type | Default | Notes |
|---|---|---|---|
| `market` | enum `all`·`crypto`·`kr_stock`·`us_stock` | `all` | short names and any case accepted |
| `view` | enum `full`·`compact` | `full` | `compact` leaves out methodology text |

`full_data` holds:

- `macro_regime{regime` (`risk_on`, `neutral`, `risk_off`)`, regime_score` (0.5–1 strength of label
  agreement, not a probability)`, regime_signed` (−1..1)`, as_of, stale, unavailable_reason, total}`,
  with `categories` and `basis` in the full view.
- `position_map_by_market.<market>{meta{as_of` (cycle time)`, basis, role_intervals, rule_version,
  symbols}, breadth{timing, trend, swing, regime: {UP, DOWN, NEUTRAL, INSUFFICIENT}}, note}`.
- `active_predictions_count`, `brief_mode`, `next_session_open_at`, `current_session_close_at`,
  `primary_market`, `narrative` (Korean; a pointer in the compact view).
- Sections of the stopped engine: `top_ranked_signals`, `last_session_signals` and `market_breadth`
  are empty, each with a `gaps[]` row (`engine_retired`); `yesterday_trades.by_market.<market>` reads
  zeros with `status: "not_served"` and `unavailable_reason` ("missing data, not zero").

`meta.basis_by_market` and `meta.current_basis_by_market` give each market's time basis. One call
replaces a three-market sweep. `response_view{view, omitted[], full_view}` lists what the compact view
left out.

### `get_regime_changes`
`since` (a `next_cursor` from an earlier response), `hours_back` (24; max 72 free, 720 Pro),
`market` (`all`/`crypto`/`kr_stock`/`us_stock` — global and macro changes are always included),
`symbols` (up to 10, Pro), `include_provisional` (false), `limit` (20, max 50).
`full_data{window{from,to}, checked_through, next_cursor, total, returned, truncated,
events[{event_id, level, entity{id,type,market,name}, interval, kind:"state_change", variable, from,
to, status, first_seen_at, confirmed_at, as_of, basis, prior_state_days, base_rate{value,n,
definition}}], gaps[], rules, scope, feed_status}`. Levels: `global_macro`, `macro_category`, `market`,
`group` (and symbols with a Pro key). Confirmed = held for 2 daily snapshots (3 for groups); events
are observed label changes, not forecasts. With `since`, events come in `event_id` order and
`next_cursor` continues without gaps or repeats. Position map roles are not in this feed.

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
`full_data.overall_basis` — W5 in `workflows.md`), or `signal:{market}:{symbol}` (the symbol's
`current_basis` and `position_map`). Returns `id, title, text` (JSON string for resource/signal ids),
`url`, `metadata`. Use it in clients without MCP resource support (for example Gemini) instead of a resource
read.

---

## 2. Entity context (`entity_context.v2`)

All five take `limit` (links per section, 8, max 50) and `view` (`full` default | `compact`; any
case). `compact` keeps `headline`, `meta`, `entity`, `resolution`, `self`, `position_map` with its
evidence, `gaps`, and at most 3 links per section in server order (`meta.sections` `returned` and
`truncated` count this reduction), with each link's `evidence.validation` reduced to `status`, `verdict`,
`scope` and `tool`. It leaves out `sentiment_policy`, `self.change_basis_note` and part of the
methodology notes in `meta.interpretation`. `response_view{view, links_per_section, omitted[],
full_view}` lists what was left out. Any other value returns `error_code: invalid_parameter`, with the
allowed values in `reason`.

The 32 KB response budget is applied after the view. When it shortens arrays it adds
`payload_budget{truncated, over_budget, limit_bytes, bytes_before, bytes_after, trimmed[{path,
returned, total_available}], truncated_note}`. `meta.sections` is not updated for that trim, so take
the delivered count from `payload_budget.trimmed`.

### `get_symbol_context` — one stock or coin
| Param | Type | Default |
|---|---|---|
| `symbol` | string (**required**) — ticker, KRX 6-digit code, or name | — |
| `market_id` | enum `crypto`·`kr_stock`·`us_stock` | `null` |
| `limit` | int, links per section (max 50) | `8` |
| `view` | enum `full`·`compact` | `full` |

`resolution.status` is `resolved`, `ambiguous` (with `candidates[]` each carrying a ready `call`
string) or `not_covered` (with `note` listing supported markets/entity types). For a resolved symbol:

- `position_map.roles[]` — one row per role: `role`, `interval`, `direction` (`UP`, `DOWN`, `NEUTRAL`),
  `evidence_state` (`DIRECTIONAL`, `NEUTRAL`, `INSUFFICIENT` — read it first; an insufficient role still
  shows `direction: "NEUTRAL"`), `conditions[]`, `evidence[{name, value}]`, `reason`
  (`WEAK`, `FLAT_EVIDENCE`, `NO_EVIDENCE`, `null`), `path_reason`, `flags[]`, `bar{state, progress,
  bar_start_ts, bar_end_ts, …}`, `horizon_bars`, `rule_id`, `rule_version`, `as_of` and `decision_ts`
  (epoch seconds). `position_map.limits[]` states in Korean what a reading is not;
  `position_map.meta{decision_ts, data_as_of_by_role, basis, latest_cycle}`.
- `self.signal` — `null` (`gaps`: `engine_retired`).
- `self.change{change_pct, change_basis, as_of, interval, prev_bar_date, close_basis, change_since,
  change_window_minutes, bar_finality}`, and just after the crypto KST day boundary `change_note` and
  `prev_day_change_pct`; `self.change_basis_note`; `self.event_proximity` only while a scheduled
  earnings or ex-dividend date is inside its volatility window.
- `self.market_regime{regime, score, as_of}`; `self.global_macro_regime{regime, score, as_of}`.
- `upstream` (its group, macro/ETF/basket instruments, symbols that move before it; a
  `macro_instrument` link's `target.call` is the `get_macro_context` call scoped to that instrument),
  `peers` (symbols that follow it, often empty with a `stale` or `not_linked` gap), `news`.

Lead-lag `evidence`: `value` (ρ of lagged returns), `lag_days` or `lag_minutes`, `n`, `window`, `bar`,
`p_value`, `stable`, `validation{status, scope, verdict, t, n_resolved}` — the scope is a pool of
links, not the single link.

### `get_group_context` — sector, theme, ETF or index basket
`group` (**required**: group id such as `kr_semiconductor`, `technology`, `broad_index`; a sector word
such as `반도체`, `energy`; or an ETF ticker like `QQQ`), `market_id`, `limit` (8; members default 10),
`view`. `self{group_id, market, group_kind, name_ko, members, regime_dominant, regime_avg` (7-stage
average, 4 = middle)`, direction_basis` (how `direction` is weighted — **not** a price return)`,
per_interval{1d,1w,1M}{role, direction, regime_avg, symbol_count, reliability{verdict, n}},
interval_conflict` (its intervals point different ways)`, price_change{price_change_pct, bar_date,
price_basis, covered_weight, members_priced, members_total, source_note}, reliability{verdict, n},
as_of}`. An interval no member has reads `direction: null` with a `note`, and counts as a neutral 4.0
in the group's `regime_avg`. The `role` names here (`1d` = `timing`) are the group analyzer's, not the
position map's. `reliability` gives the verdict only; the rate is not on the free plan. `downstream` =
member symbols; a member's `target_observation` with `observation_basis:
"legacy_combined_signal_snapshot"` is the stopped engine's last reading, not a current one.
`score_interpretation` and `score_exposure_policy` describe that engine too.

### `get_market_context` — a whole market
`market` (**required**: `crypto`/`kr_stock`/`us_stock` or a word such as `KR`, `국장`, `코스피`, `US`,
`미장`, `나스닥`, `코인`), `limit` (8), `view`, `news_minutes` (5–1440, optional).
`self{structure_regime{regime, score` (1–7 stage scale)`, as_of}, groups_tracked,
global_macro_regime{regime,score,as_of}}` (+ `index_spread` for Korea); `position_map{meta, breadth,
note}` as in the brief; `upstream` = macro categories with tuned `prior_sensitivity` (`evidence.kind:
hypothesis`); `downstream` = its groups ordered by distance of `regime_avg` from the middle stage,
each with `target.group_kind` (`sector_members`, `etf_basket`, `asset_basket`) and
`target_observation{regime_dominant, regime_avg, direction_1d, as_of}`; `news` = market-tagged items,
one row per event. The default call returns 10 groups and 5 news items; pass `limit: 25` for all
groups.

With `news_minutes` the response is news only: this market's confirmed items of the last N minutes,
high impact level first, then newest, same titles folded (`evidence.same_title_n` where that
happened), up to `limit`. `self.news_window{minutes, from, to, items_in_window, by_impact[],
same_title_folded, order_by, criteria}` describes the window; regime, position map and links are left
out.

### `get_macro_context` — one macro factor
`macro` (**required**: `bonds`, `commodities`, `credit`, `energy`, `forex`, `inflation`, `liquidity`,
`vix`, a word such as `금리`, `달러`, `유가`, `변동성`, or an instrument such as `^VIX`, `HYG`,
`DX-Y.NYB` — an instrument here selects its whole category), `limit` (8), `view`,
`instrument` (optional: an id from `self.instruments`, such as `HG=F`, or its exact name as listed
there, such as `구리`; narrows only the downstream symbol lead-lag links to that instrument, before
`limit`).
`self{category, regime_avg, regime_dominant, indicator_stage, indicator_direction, risk_implication,
risk_implication_reason, axis, label_interpretation, instruments_tracked, instruments[{id, name}],
per_interval{1d,1w,1M}{role, direction, regime_avg, regime_dominant, instruments, indicator_direction,
risk_implication}, as_of}`. For forex, bonds and commodities also `self.composition{measure, axis,
scope, tallies[{session_date, n, counts{along_axis, against_axis, flat}, ids, net}]}`: the
instruments' last confirmed session moves, observed, not regime stages.
With `instrument`, also `self.instrument_scope{input, status, applies_to, instrument, name,
observation, reason, call, candidates}` — `status` is `scoped`, `other_category` (with the right
`call`), `ambiguous` (`candidates[]`, each with a `call`), `not_a_member` or `unavailable`, and
anything but `scoped` returns no instrument links (a `gaps` row says so).
`downstream` = the markets the engine assumes it affects (tuned priors, listed first) and the symbols
its instruments lead, each symbol link with `target.call`; `upstream` = macro categories linked to it.
The compact view keeps three downstream links and the market priors come first, so read instrument
links in the full view.

### `get_news_context` — a news item or keyword
`news` (**required**: an id from `news[].target.id` in another response, or a 2–60 character keyword
matched against titles and English titles — an English keyword as whole words, a Korean one as any
part of a title), `days` (7, max 14; ignored for an id), `limit` (8), `view`.
For a keyword: `self{keyword, match_fields, window_days, matches, last_match_at}` (+ `entity_link`
when the keyword names a company FELPRA links news to); for an id: `self{id, title, title_original,
published_at, source, item_kind, sentiment_label, impact_level, event_type, quality_flags}` and its
title-similarity cluster in `peers`. `downstream` = market/symbol/topic tags, market tags first;
`news[]` = matching items, each `target{id, type, item_kind, title, source, published_at}` with
`sentiment_label` and `impact_level` on feed items — an item marked `item_origin: raw_tap` has
neither, and no id this tool can open.

**Links to articles.** Market, macro and crypto-symbol news rows usually carry `target.url` and often
`target.outlet`; keyword matches, `news_minutes` rows and Korean or US stock rows usually do not
(checked 2026-12-22). Use the `url` that is there; supply none where it is missing. No article text is
served anywhere. `sentiment_policy`, when present, reports withheld items whose language the English
FinBERT model cannot judge. Tags and `impact_level` are pipeline rules, not measured market impact.

---

## 3. Position map readings

### `get_signals`
| Param | Type | Default | Notes |
|---|---|---|---|
| `market_id` | enum `crypto`·`kr_stock`·`us_stock` | — (**required**) | |
| `symbol` | string | `null` | one symbol's four roles; omit for the whole market |
| `interval` | enum `5m`·`15m`·`30m`·`240m`·`1d`·`combined` | `null` | names a role by its interval in that market; an interval the market does not have returns `invalid_interval`; `combined` belonged to the stopped engine |
| `bias_filter` | enum `positive`·`neutral`·`negative` | `null` | with `interval`: keeps rows whose role reads `UP` / `NEUTRAL` / `DOWN` |
| `limit` | int | `50` | rows returned, max 500; the 32 KB budget may trim before that |
| `coin` | string | `null` | older name for `symbol` |
| `action_filter` | enum `buy`·`sell`·`hold` | `null` | acts on the stopped engine's rows only |
| `min_score` / `min_confidence` | number | `null` | act on the stopped engine's rows only |
| `hours_back` | int | `24` | acts on the stopped engine's rows only |

With `symbol`: `full_data.position_map{symbol, meta, roles[{role, interval, state, evidence_state,
reason, bar_state, as_of, horizon_bars, rule_id}], note}` — the readings without conditions or
evidence, which `get_symbol_context` has. Without it: `full_data.position_map{meta, breadth, filters,
rows[{symbol, timing, trend, swing, regime}], total_available, returned, truncated, order}`; the order
is alphabetical, not a ranking. `signals[]` is empty and `latest_by_interval` is `null`
(`gaps`: `engine_retired`).

### `explain_decision`
`market_id` (**required**, `crypto`/`kr_stock`/`us_stock`), `symbol` (**required**, a ticker or KRX
code in any letter case), `include` (list of `history`, `feedback`, `roles`; optional).
It described the stopped engine's decisions. `signal` is `null`, `recent_decisions` is empty,
`meta.current_basis.status` is `unavailable`, and `included.history`, `included.feedback` and
`included.roles` return that engine's last records with their dates. For why a symbol reads as it does
now, use `get_symbol_context` (`position_map.roles[].conditions` and `evidence`). Call this one only
for a question about the past engine.

---

## 4. Predictions, ledger, paper trades and account

### `get_active_predictions`
`target_market` (`crypto`/`kr_stock`/`us_stock`, optional), `limit` (20).
`full_data.predictions[{source_category, regime_change, target_market, predicted_shift, lag_hours,
confidence, created_at}]`, `full_data.meta{total_active, returned, limit, interpretation}`.
`confidence` is a heuristic weight (category confidence × sensitivity), not a measured hit rate.
These are macro regime forecasts recorded before their outcome is known.

### `get_resolved_predictions`
`target_market`, `source_category`, `day` (`YYYY-MM-DD`, UTC prefix of `created_at`),
`resolved_day` (`YYYY-MM-DD`, UTC prefix of `resolved_at` — includes rows created on earlier days),
`status` (`all`|`resolved`|`open`), `format` (`rows` by default, or `canonical`), `cursor` (0),
`limit` (100, max 500). A malformed `day`, `resolved_day` or `status` returns an error rather than an
empty page. Rows come in id order from the oldest, so pass a day filter for recent ones.
Cursor-paginated (`next_cursor`, `has_more`); the next-page action in `_next_actions` keeps the same
filters. With a day filter, `day_totals{basis, day, rows, limit, pages_at_limit}` counts the whole day.

- `format: "rows"` returns `predictions[]{id, source_category, source_regime_change, target_market,
  target_market_id, predicted_regime_shift, lag_hours, confidence, created_at, resolved_at, outcome,
  actual_regime_shift, lifecycle_state_at_creation, judge_version}`. `target_market` keeps the stored
  value (`coin_market` / `kr_market` / `us_market`), which is the value the hash covers;
  `target_market_id` names the same market as `crypto` / `kr_stock` / `us_stock`.
- `format: "canonical"` returns `lines[]` — each row as its recipe line, the created form for `day`
  and the resolved form for `resolved_day` — with `canonical_form` and `meta.hash_rule`. It needs
  exactly one of `day` / `resolved_day` and no other filter. Two such calls recompute one day
  (`calibration-and-integrity.md`).

This is the raw evidence a third party recomputes the daily hashes from; each page costs one call.

### `get_ledger_integrity`
`days` (30, max 400). `recipe_version`, `recipe` (exact canonical recipe text), `scope{chained_table,
covers, hashed_columns, not_hashed_columns, not_chained}`, `time_resolution{unit: utc_day, shows,
does_not_show}`, `chain_length`, `first_day`, `last_day`, `entries[]{day, created_count,
resolved_count, created_hash, resolved_hash, prev_chain_hash, chain_hash, computed_at}`,
`external_anchors{layers[]{type, since, cadence, what, visibility}, latest_anchor,
latest_public_anchor{day, chain_hash, url, url_en, published_at, wayback[], verified_against_ledger,
anchor_age_days, publish_rule, overdue_after_days}, honesty_note}`, `self_verification{verified_at,
recomputed_days[], recomputed_mismatch[], rows, link_mismatch, day_gaps, bad_genesis, ok}`,
`verification_hint`. `_next_actions` carries the two canonical `get_resolved_predictions` calls for
the latest day, ready to run.

### `get_trade_history`
`market_id` (**required**, `crypto`/`kr_stock`/`us_stock`), `outcome` (`all`|`win`|`loss`), `limit`
(50, max 1000), `action_filter` (`all`|`buy`|`sell`), `min_pnl`, `max_pnl`, `hours_back`, `symbol`,
`book` (`exploit`|`explore`|`legacy`|`all`).
Closed simulated trades of the engine that stopped on 2026-12-11 (`meta.engine_status`); the free plan
publishes a trade 24 hours after its close (`_meta.applied_limits`).
`trades[]{symbol, action, profit_loss_pct, entry_timestamp, exit_timestamp, holding_duration,
holding_time_str, exit_time_str, signal_pattern, …}` — **no price at which a trade opened or closed**, returns only in
percent. `stats{total_trades, wins, losses, win_rate, avg_pnl, sum_of_trade_pct, mean_trade_pct,
aggregation}` with `stats_scope`: computed over the scanned set (latest 1,000 matching trades at most)
after your filters, not over the returned rows. `total_available_is_lower_bound`. Beside `full_data`:
`costs_included: false`, `paper_trading_notice`.

### `get_account_status`
No parameters. **Requires a connected account or API key**; without one the call returns HTTP `401`
with `{"error": true, "error_code": "account_required", "action": "connect_account",
"retryable": true, …}`. With an account: `full_data{principal: oauth / api_key, plan, usage{daily_limit,
daily_used, minute_limit, …}, account_id, connected_app}`. Use only when the user asks about their own
plan or remaining quota.

---

## Plan and auth matrix

| Surface | Free (no key) | Pro (`X-API-Key`) |
|---|---|---|
| Context tools, position map, news, regime changes | yes | yes |
| Prediction ledger: open predictions, resolved rows, hash chain | yes | yes |
| Measured hit-rate tables: macro prediction accuracy, signal and sector calibration, strategy leaderboard | no | yes |
| `get_trade_history` | closed trades, 24 h delay | real-time, plus live positions and decision logs |
| Entity context links | links touching the requested entity | full correlation / lead-lag maps, bulk export |
| `get_regime_changes` | 72 hours, no symbol level | 720 hours, up to 10 named symbols |
| Limits | 1,500 calls/day per IP, 60/min | 50,000/day per key, 200/min |

Source: `/pricing` and `get_system_card().full_data.plans`. Pro is request-only at
`https://api.felpra.ai/keys`. The Pro tools (`get_prediction_accuracy`, `get_signal_calibration`,
`get_structure_calibration`, `get_strategy_leaderboard` and others) are not listed on the free plan,
and calling one returns HTTP 403 with `error_code: tier_blocked_pro`. A few tools are operator-only
and answer `tier_blocked_internal` on any public plan. This catalog does not describe tools the free
plan does not list; with a Pro key, read their own descriptions.

## Cost notes

- `initialize` and `tools/list` do not decrement the daily quota; every `tools/call` decrements it by
  1.
- Heaviest responses: `get_resolved_predictions` with `limit: 500` (about 35 KB for one canonical
  day), `get_symbol_context` and `get_macro_context` in the full view (up to the 32 KB budget),
  `get_ledger_integrity` with a large `days`. Each is one call, but it costs context window.
- `view` = `compact` shortens the brief by a quarter and a market context to about half; a symbol with few
  stored links shrinks little.
