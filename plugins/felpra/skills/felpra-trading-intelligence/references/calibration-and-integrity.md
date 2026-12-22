# What FELPRA measures, and how to verify its record

Read this file when the user asks how a reading is made, how good it is, or whether the record can be
trusted. A quick brief or a single-symbol answer does not need it.

Figures in this file are dated examples (2026-12-22, server `2.0.0`) that show what the fields look
like. Never quote them; quote the live response.

## How a position map reading is made

Each role reads only its own interval's candle indicators and applies one fixed rule
(`rule_version: candle-roles/1`). The response shows the conditions that held
(`position_map.roles[].conditions`) and the values read (`evidence`).

| Role | Interval (crypto / KR·US) | Reads | `UP` | `DOWN` | otherwise `NEUTRAL` |
|---|---|---|---|---|---|
| `timing` | 15m / 5m | MACD against its signal line, RSI | `macd>=signal` and `rsi>55` | `macd<signal` and `rsi<45` | the two do not agree (`WEAK`) |
| `trend` | 30m / 15m | close against its 20-bar average, 10-bar change, ADX | `close>ma20`, `momentum10>0`, `adx>=20` | `close<ma20`, `momentum10<0`, `adx>=20` | `adx<20` = no trend (`FLAT_EVIDENCE`); mixed (`WEAK`) |
| `swing` | 240m / 30m | a combined indicator label, `integrated=…` | `Bullish`, `Strong Bullish` | `Bearish`, `Strong Bearish` | `Neutral` (`FLAT_EVIDENCE`); a `… Reversal` label (`WEAK`) |
| `regime` | 1d / 1d | the 7-stage regime label, `regime=…` | `bullish`, `extreme_bullish` | `bearish`, `extreme_bearish` | `neutral`, `sideways_bullish`, `sideways_bearish` (`FLAT_EVIDENCE`) |

- `INSUFFICIENT` (`evidence_state`) means the rule was not applied: the current bar has not arrived
  (`forming_not_received`), the data is too old, a close is not confirmed or an indicator is missing.
  `path_reason` says which. In `get_symbol_context` such a role still shows `direction: "NEUTRAL"`.
- While a market is open the newest bar is still forming (`bar.state: forming`, `bar.progress` between
  0 and 1), so a reading can change before that bar closes. While it is closed the roles use the last
  session's confirmed bars.
- Evidence names that need a gloss: `ma20` = the 20-bar average divided by the close (below 1 = the close
  is above it); `ax_dir` = the timing rule's own result (1, 0, −1); `macd_hist` = MACD minus its signal
  line; `regime_confidence_c` = how settled the daily label is, not the chance that it is right.
- The roles are independent. FELPRA serves no score that combines them, and news, macro links and paper
  trades play no part in them.
- `horizon_bars` is the span, in bars of the role's interval, that the role is about. It is not a
  forecast window with a known hit rate.

## What is measured, and where it is served

| Output | Is there a measured hit rate? | Free plan |
|---|---|---|
| Position map roles | not published yet, on any plan | the reading, its conditions and evidence |
| Macro regime predictions | yes, against baselines | every prediction with its outcome, and the hash chain; the hit-rate tables are Pro |
| Structure (group) direction | yes, against the majority class | `reliability{verdict, n}` on a group; the rate is Pro |
| Lead-lag links | a forward test per pool of links | `evidence.validation{status, scope, verdict, n_resolved}` |
| Tuned macro priors (`evidence.kind: hypothesis`) | tracked separately | not shown |
| Paper trades of the stopped engine | realized results, no baseline | closed trades (`get_trade_history`) |

Consequences to work with, not around:

- "How accurate is it?" has an honest short answer on the free plan: no hit rate is published there.
  Do not estimate one from ledger rows, paper trades, or an older version of this skill.
- `reliability.verdict` on a group: `below_baseline` = past calls of that kind did worse than always
  guessing the more common outcome; `near_baseline` = no better; `skill` = better beyond its error
  bound; `insufficient` = too few judged calls. Quote the verdict in words with `n`, which counts
  overlapping, correlated trials.
- `validation.verdict: SIGNIFICANT` is about the pool in `validation.scope`. `not_forward_tested` means
  just that. Neither turns a correlation into a cause.
- `get_system_card().signal_preregistration` is a skill test whose method was committed before any
  result (`commit`, `committed_at_utc`, `document`). It serves no result on the card, and it names the
  engine version it tests. Do not present it as evidence that readings work.

**With a Pro key** the tool list also has measured tables (`get_prediction_accuracy`,
`get_signal_calibration`, `get_structure_calibration`, `get_strategy_leaderboard`). Read their own
descriptions, and quote a rate only as "{hit rate} vs baseline {baseline}, n={n}, {window}". Regimes
are sticky, so always guessing the common outcome already scores high: a rate without its baseline
says nothing. State a below-baseline result first.

## The stopped signal engine

FELPRA's earlier signal engine was stopped on purpose at `engine_status.retired_at`
(2026-12-11T08:55:53Z). Its scores were not carried over to the position map. Where its values still
appear, they are last records:

- `bias`, `regime_label`, `detail.signal_score`, `confidence` — for example a group
  member's `target_observation` marked `legacy_combined_signal_snapshot`.
- Everything `explain_decision` returns under `included`.
- All rows of `get_trade_history` that closed before the stop.

A user who asks "what did it say in November?" or "how did the old book do?" can have them, dated.
Otherwise leave them out.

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

One entry per UTC day from `first_day` (2026-03-22), with `created_count`, `resolved_count`, both day
hashes, `prev_chain_hash`, `chain_hash` and `computed_at`. Hashes are computed once a day closes and
are append-only at the serving role.

`self_verification` reports FELPRA's own daily re-walk: `ok`, `rows` (links checked), `link_mismatch`,
`day_gaps`, `bad_genesis`, `recomputed_days[]` (days whose rows were hashed again: the latest week),
`recomputed_mismatch[]`, `verified_at`. The newest entry can be later than `verified_at`. It proves
internal consistency only — a
chain the operator rewrites end-to-end would still self-verify.

### External anchors, with the honesty labels

| Layer | Since | Cadence | Visibility (as published) |
|---|---|---|---|
| `dual_machine_git` | 2026-07-20 | daily | operator-owned machines — *"honest: not third-party verifiable"*; rewriting needs forging both git logs |
| `opentimestamps` | 2026-08-18 | daily stamp, weekly Bitcoin upgrade | attestation public on Bitcoin; `.ots` proofs published with each anchor post |
| `public_blog` | — | weekly | public, web-archivable; embeds the latest `chain_hash` (JSON-LD) + dated `.ots` files |

`latest_public_anchor` carries `day`, `chain_hash`, `url` (`https://blog.felpra.ai/anchors/<date>/`),
`url_en`, `wayback[]` (may be empty), `verified_against_ledger`, `anchor_age_days`, `publish_rule`
(an anchor age of 3–7 days is normal) and `overdue_after_days`. `honesty_note`: anchors prove
immutability **from their own start date forward**; history before the first public anchor is
reproducible but unproven. Never compress that into "publicly anchored since inception".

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
   is incomplete, not that the ledger failed. (Checked for 2026-12-20: 345 and 345 lines, one page
   each; all three hashes matched.)
4. Rebuild `chain_hash` from the two hashes, the counts and the entry's `prev_chain_hash` with the
   recipe, and compare. A mismatch on a complete row set shows post-hoc edits; each entry commits to
   the previous one, so one archived hash anchors all earlier history.
5. For a first-time visit, compare against `latest_public_anchor` (its page, and the `.ots` proof)
   instead of your own archive. The `chain_hash` inside the page is what you compare.

### What the chain does not show

Say these when someone asks whether the record can be trusted; leaving them out overstates the proof.

- **Accuracy.** It shows that rows were not changed afterwards. It says nothing about how often the
  predictions were right.
- **Scope.** It covers the macro regime prediction table only (`scope.chained_table`).
  `scope.not_chained` lists the signal judgment ledger, the structure ledger and the paper trades; the
  position map readings are not in it either.
- **Granularity.** One hash per UTC day, computed after the day closes (`time_resolution`). It does not
  show the order of creation and resolution within the same day, and it cannot show predictions that
  were never recorded.
- **Reach of the anchors.** Each external layer holds only from its own `since` date.

## Phrasing templates

Slots in braces come from the live response.

- Reading: "{interval} {role} reads {UP|DOWN|NEUTRAL} because {conditions in words}, as of {data_as_of}
  ({basis}). That is a fixed indicator rule; FELPRA has not published a hit rate for it."
- Accuracy question, free plan: "FELPRA doesn't publish hit rates on the free plan, and none exists yet
  for the position map. What you can check yourself is the ledger of macro predictions: each one with
  its outcome, misses included."
- Integrity: "A {chain_length}-day SHA-256 chain; FELPRA's own last check of {rows} links found
  {no mismatch}; latest public anchor
  {latest_public_anchor.day}. Bitcoin timestamps fix history from {opentimestamps since} forward;
  earlier rows are reproducible but not externally timestamped."

## Red flags (do not do these)

| Temptation | Why it is wrong |
|---|---|
| "3 of 4 roles are up, so it is bullish" | the roles are separate rules on separate intervals; FELPRA serves no total |
| "NEUTRAL, so sideways" for a role with `evidence_state: INSUFFICIENT` | the rule was not applied; there is no reading |
| "Timing is up, so it should rise in the next hours" | a rule classification, with no published hit rate |
| "Most of the rows I read say correct, so it is accurate" | a sample without a baseline; sticky regimes make a common-outcome guess score high |
| "The chain proves the forecasts work" | it proves they were not edited after the anchor dates |
| "Publicly anchored since March" | git 2026-07-20, OpenTimestamps 2026-08-18; earlier history is reproducible-only |
| "The trades sum to −300%, so the book lost 300%" | that is a sum of per-trade percent returns, not a portfolio return |
| Quoting `signal_score` or `bias` as today's state | the engine that made them stopped on 2026-12-11 |
