---
title: Product Brief Distillate — Sale Radar (v5)
purpose: Token-efficient downstream input for /bmad-create-prd and /bmad-create-architecture
source: planning-artifacts/product-brief.md (v5, 2026-05-18)
status: authoritative for downstream BMAD phases
v5_change_summary: Empirically grounded by Camoufox+Docker trial. Pipeline collapsed 3→2 stages. Burner Lifecycle FSM. LLM post-type classifier (step 0.5). Dropped invalidated assumptions (sale_post_id classifier, CHRONOLOGICAL_LISTINGS, DOM post-IDs).
---

# Sale Radar — Distillate (v5)

## Identity

Self-hosted personal FB-secondhand-electronics deal radar. Single user (Thuan). Telegram + Next.js dashboard. Operator buys broadly across hobby/maker hardware — opportunistic, not narrow. v1 answers: *do FB groups produce alertable deals consistently enough to invest further?*

**Status: Camoufox + Docker scrape pipeline working end-to-end as of 2026-05-18.** Trial captures: `components/scraper-trial/captures/20260518T035813Z/`.

## Domain model

```
Category (system-grown taxonomy)
  └── Model (operator-curated watchlist entries via Telegram + dashboard)
        └── Listing (FB post; 1-to-N items)
              └── Observation (immutable time-series; slow_verified OR fast_provisional with 24h TTL)
              └── Photo (downloaded JPEG; local_path)
              └── Comment (top-level; FB-curated subset by default)
```

Full schemas: `planning-artifacts/domain-model.md`.

## v1 pipeline (2 stages + background catalog)

### Stage 1 — Capture + fast-extract (sub-60s)

Camoufox headless probe in Docker, burner cookies, `?sorting_setting=CHRONOLOGICAL`.

1. **Page navigate** → group feed.
2. **GraphQL response interceptor** filters `/api/graphql/` POSTs; persists `GroupsCometFeedRegularStoriesPaginationQuery` responses.
3. **NDJSON merge** — split-on-newline + merge by `@defer`/`@stream` `path` field.
4. **Walk `data.node.group_feed.edges[].node`** — extract `post_id`, author, body, attachments, feedback, top-level comments. (Field paths in `fb-scrape-empirical-findings.md` §3.)
5. **Image download inline** — Playwright `BrowserContext.request` (inherits cookies + UA); save to `images/<post_id>/<seq>-<media_id>.jpg`. FB CDN URIs expire 24-48h.
6. **Post-type classifier (step 0.5)** — cheap LLM call, 8 categories (`sale | buying_looking_for | give_away | trade | service_request | discussion | question | review`). Only `sale` advances; `give_away` → separate digest; rest dropped.
7. **VN normalizer** (token-set + numeric-attr + diacritic + abbreviation) → match against `models.aliases[]`.
8. **Price-gap check** + Telegram alert "🔍 verifying…" tagged with `first_observed_at` + listed price + fair-value range + thumbnail.

### Stage 2 — Slow-enrich (conditional, ≤5min p95)

Only when stage 1 returns low-confidence fields. Three sub-paths:
- **Image OCR via VLM** (MiniMax `API-vlm`) — when price/condition not in `body_text` but might be in image.
- **Comments pagination** (`CommentsListPaginationQuery`) — when `feedback.comment_count > 5` AND post is candidate alert.
- **Body-text VLM cleanup** — rare, emoji-heavy / screenshot-text posts.

Only `slow_verified` rows enter `listing-observation`. `fast_provisional` rows TTL after 24h.

### Catalog-grow (background, Option B with hardened back-pressure)

LLM verifier decides alias / variant / new-model / pending_review:
- **Calibration:** weekly KS-test of `p(operator_accept | agent_confidence)`; fails → tighten threshold.
- **Queue back-pressure:** `pending_review` >30 → 0.7→0.85; <10 → relax.
- **Per-category thresholds:** sensor/component=0.85, console/drone=0.7, maker=0.75, default=0.8.
- **Hard daily LLM-spend cap:** $0.50/day env-configurable; hit → all routes to pending_review until midnight.

## Burner Lifecycle FSM (PRD-binding — NEW in v5)

```
joining → pending [send join request to group]
pending → approved [GroupsCometVisitMutation succeeds AND pagination query fires]
approved → active [run >24h without flagged signals]
active → flagged [pseudoblocked_probe_count > 5 per visit OR captcha shown]
flagged → active [recovery: 48h cool-down + reduced cadence]
* → burned [manual op OR 3× flagged in 14d]
```

Per-group `join_state` is independent. Validation experiment #3 (30-day pilot) starts timer only when burner is `approved` on ≥2 of 3 target groups.

## v1 scope (in)

- Camoufox burner on `cloverlabs-camoufox 0.6.0`, headless, `humanize=True`, `os="windows"`, `locale="vi-VN"`, `geoip=True`, `window=(1920,1080)`.
- 3 electronics groups: `muabannintendovn` (157K), `436786680541005` (RPi VN 10K), `ArduinoVietNam1` (59K).
- `?sorting_setting=CHRONOLOGICAL` (NOT `_LISTINGS` — that's a filter, not a classifier; produces false-positive sale flags).
- Burner Lifecycle FSM in Temporal.
- 8-category LLM post-type classifier as step 0.5.
- Inline image download.
- Top-level comments via `interesting_top_level_comments`; conditional pagination via `CommentsListPaginationQuery`.
- `_data/category_depreciation_curves.yaml` operator-owned versioned curves.
- k-NN comp median when ≥5 obs; else MSRP × depreciation curve using `original_creation_time`.
- Conservative threshold (listed < p25); scam floor <30%.
- Force-tag (next alert queued until previous tagged).
- Outcome capture via decision-tree prompt with tightened semantics.
- Hard cap 5 alerts/day.
- Weekly digest: residuals, pending_review queue, untagged-alert reminders.
- Tailscale-only.
- **No Kafka** in v1; EventBus only.

## v1 explicit non-goals

Vector Search (v0.5 if VN normalizer fails) · local Qwen VLM (v0.5) · personalized ranker (v0.5) · DeepAgents cataloging (v0.5 if Option B fails) · browser extension on main (v0.5) · Marketplace ingestion (v0.5) · full-comment pagination on every post (v0.5) · VN-location structured parser (v0.5) · multi-burner clusters · resell pricing (v2) · arbitrage scanner (v2) · auto-negotiation (v2) · group-discovery (v2) · public hosting · auth beyond Tailscale.

## Bounded contexts (4)

| Module | Owns |
|---|---|
| `ingestion-pipeline` | Burner FSM, Camoufox bridge, **GraphQL response interception**, NDJSON merge, post-type classifier, structured extraction, image download, VN normalizer, fast-match |
| `catalog` | `categories`, `models`, `pending_review`, **`watchlist`**, Option-B agent, public-DB lookup |
| `valuation` | Fair-value, confidence bands, price-history queries, drift detection, depreciation-curve cold-start |
| `alert-outcome` | Alert generation, force-tag, decision-tree outcome prompts, Telegram bot, comment-pagination for negotiation-floor signal |

Pattern 3 at 4 seams only. Inside a context: direct `@Injectable` DI.

## MongoDB collections (see `domain-model.md` for full schemas)

- `categories` — system-grown taxonomy.
- `models` — `aliases[]`, `variant_axes`, `public_db_refs`, `expected_accessories[]`.
- `pending_review` — agent-proposed entities; operator approve/reject.
- `listings` — mutable; **`model_matches[]` is 1-to-N** for multi-item posts.
- `listing-observation` — **time-series**, immutable. `extraction_source: "slow_verified" | "fast_provisional"`.
- `comments` — top-level; FB-curated subset by default; full pagination conditional.
- `watchlist` — operator-curated.
- `burners` — Lifecycle FSM state per burner + per-group join state.
- `sellers` — built from `actors[0]` extraction; stable FB user IDs.
- `groups` — monitored group metadata + rolling post-type distribution.
- `outcomes`, `alerts`.

## GraphQL interception (PRD-binding from trial)

`ingestion-pipeline` Camoufox worker MUST:
1. `page.on("response")` filter on `/api/graphql/`.
2. Extract `fb_api_req_friendly_name` from request POST data; persist `GroupsCometFeedRegularStoriesPaginationQuery` + `GroupsCometEndOfFeedQuery`.
3. NDJSON split + merge by `@defer`/`@stream` `path`.
4. Walk `data.node.group_feed.edges[].node`.
5. Drain in-flight responses with `page.wait_for_load_state("networkidle")` before close.

Schema-validated payloads only.

## Time-series immutability (PRD-binding, unchanged from v4)

- Observations & alerts immutable.
- `gap_at_alert` frozen using `fair_value_at_alert_time`; never recomputed.
- Rejected/merged models → `model_quarantined` excludes from comp queries.
- `fast_provisional` rows TTL after 24h if not slow-verified.

## Slow-tier outage handling (PRD-binding, unchanged from v4)

- SLO breach (`slow_verified_within_5min < 70%` over 2h) → Telegram alert + auto-disable fast-alert firing until recovery.

## Stack (locked)

- **Backend:** NestJS on `components/api-server` boilerplate.
- **Workflow:** Temporal — `BurnerSessionWorkflow` (FSM) + `BurnerRotationSaga` only. Not per-post/per-item.
- **DB:** MongoDB.
- **Browser:** `cloverlabs-camoufox 0.6.0` (active fork). Pin specific build. Patchright = Plan B.
- **LLM/VLM:** MiniMax PAYG (M2.7 text + `API-vlm` 3× cost per image + Option-B verifier + post-type classifier).
- **Notification:** Telegram bot.
- **Dashboard:** Next.js (in v1).
- **Hosting:** Proxmox Docker Compose. M5 reserved for v0.5 local-VLM.
- **Kafka:** disabled in v1; EventBus only.
- **Trial reference:** `components/scraper-trial/` — production parser borrows directly from `src/extractor.py`, `src/images.py`, `src/interceptor.py`.

## Design patterns (v1)

- **Factory** — `ingestion-pipeline/parsers/`: `FacebookGraphQLParser`, `MarketplaceGraphQLParser` (v0.5), `ImageOnlyPostParser`, `DefaultPostParser` (mandatory fallback).
- **Factory + Explorer** — `alert-outcome/evaluators/` (`@AlertEvaluatorRule`).
- **Chain of Responsibility** — NOT used in v1.
- **Activity-result-to-Presenter boundary** — `ingestion-pipeline/activities/`.

## Standards alignment (unchanged from v4)

- Error codes `-400xxx`, `SUBJECT_REASON`. Claims: `ingestion-pipeline` 061-100, `catalog` 101-140, `valuation` 141-180, `alert-outcome` 181-220.
- Use case returns: GET→Presenter; POST/PUT/DELETE→ResponseModel; cross-module command→Presenter; `valuation` internal callers→Presenter; `pending_review` mutations→ResponseModel.
- Controllers wrap in `HttpApiResponse.success()`.
- Logging: critical events + external failures + rollbacks + cataloging decisions + force-tag pileups + **burner state transitions**.
- Validation: every DTO field has `ErrorCode` context.
- Testing: ≥80% unit with `mongodb-memory-server`; E2E replicates `main.ts` + `--runInBand`.
- Comments: zero what-comments.
- Security: secrets `.env` only; mask in logs; sanitize Camoufox output.
- Telemetry: framework only.

## VN normalizer spec (PRD-binding)

- Token-set ratio (Jaccard over normalized tokens) ≥0.7 against `models.aliases[]`.
- Numeric-attribute normalization ("8gb"≡"8 GB"≡"8 giga"≡"bản 8GB").
- Diacritic folding ("thế hệ"→"the he"; "bản"→"ban").
- Abbreviation expansion via operator-curated `_data/abbreviation_expansion.yaml`.
- VN price notation: handle `Nk`, `Ntr`, `NtrM`, `củ`, `m` (informal millions), per-unit (`/Board`, `/con`), bulk-discount mentions. Reference cases in `fb-scrape-empirical-findings.md` §10.
- VN transaction-mode abbreviations: `gdtt`, `ship cod`, `ship toàn quốc`, `cọc`, `ib`.
- **Risk:** matching quality unverified on VN corpus; v0.5 escalation to Vector Search if M2/M12/M13/M6 fail.

## Depreciation curves (PRD-binding)

- `_data/category_depreciation_curves.yaml` operator-owned, versioned.
- Seed: laptops -30%/yr, consoles -15%/yr, maker hardware ~flat, drones -25%/yr, cameras -20%/yr, components -25%/yr, sensors ~flat.
- Validation #5 tests both math AND curve source.
- v0.5: learned curves once comp volume permits.

## Watchlist `/watch` flow (PRD-binding)

**Happy path:** resolve model → cold-start lookup if miss → MSRP capture → accessories prompt → persist.

**Unhappy paths specified:**
- Public-DB miss → manual MSRP or skip (cold-start uses category curve).
- Agent timeout → retry/cancel; half-created entries TTL 1h.
- Mid-flow abandonment → `status=incomplete`; surface in dashboard.
- Multiple candidates → inline keyboard with up to 5 + create-new + cancel.
- Nonsense input → example + retry.

## Success metrics (14 metrics; staged gates)

| # | Metric | Definition | Target | Type | Gate |
|---|---|---|---|---|---|
| 1 | Alert precision | `acted/(acted+passed+scam)`; `not_my_segment` REMOVED; excludes `no_outcome_logged` | ≥65% | Lagging | Wk6, 3mo |
| 2 | SLA p95 e2e | `alert_sent_at − first_observed_at` (NOT `original_creation_time` — we don't control FB's serving lag) | ≤5min | Leading | Wk1 |
| 3 | Outcome compliance | Decision-tree completed within 24h | ≥80% | Leading | Wk2 |
| 4 | Underpriced buys | `gap_at_alert ≥20%`; fair_value frozen at alert | ≥1 by wk6, ≥3 in 3mo | Lagging | Wk6, 3mo |
| 5 | Engaged-day rate | Weighted: outcome=1.0, watchlist-add=1.0, pending-review-batch(≥5)=0.5 | ≥4.0/wk | Leading | Wk2 |
| 6 | Extraction F1 | Schema-F1 macro on weekly 50-post hand-label | ≥0.80 | Leading | Wk1 |
| 7 | Valuation calibration | Median `|fv − tx|/tx` on buys + weekly hand-priced | ≤15% | Leading | Wk2 |
| 8 | Cost / actioned alert | N/A guard if actioned <4/mo; else ≤$3/alert OR ≤$15/mo | conditional | Leading | Mo1 |
| 9 | Per-group sale-yield | Actioned alerts / 1k **sale_candidate_posts** ingested (post-classifier output, not raw posts) | ≥1 per group | Leading | Mo1 |
| 10 | Catalog quality | Operator rejection rate; valid if ≥10 decisions/wk; staged | Wk2 ≤50%, Wk6 ≤30%, 3mo ≤20% | Leading | Wk2, Wk6, 3mo |
| 11 | Segment precision | `1 − not_my_segment / total_alerts` | ≥85% | Leading | Wk6 |
| 12 | Alert internal latency | `telegram_delivered_at − fast_match_at` p95 | ≤10s | Leading | Wk1 |
| 13 | Slow-tier confirmation rate | `slow_verified / fast_alerted` within 5min | ≥85% | Leading | Wk2 |
| **14 NEW** | **Burner health probe count** | `usePseudoBlockedUserInterstitialF3Query` fires per visit (p95 rolling 24h) | ≤2 | Leading | Wk1 |

**Gates:**
- Wk2: M2, M3, M6, M7, M10, M12, M13, M14 must hit.
- Wk6: M1≥60%, M4≥1, M5 holding, M11≥85%. Two of four fail → pause.
- 3mo: ≥70% of metrics hit = success.

## Anti-metrics

- Main FB banned (kill switch).
- Burner state `flagged` >2× in 14d (auto-suspend scraping).
- `fair_value_drift >15% w/w` on a model without comp support (auto-quarantine).
- `scam_almost_bought / alerts ≥5%`.
- **Catalog explosion (time-decaying):** Wk1-2 ≤150/wk; Wk3-6 ≤75/wk; steady ≤30/wk. OR rejection >40% Wk2 / >25% steady.

## Outcome decision-tree (unchanged from v4)

```
Did you buy it?
├── Yes → BOUGHT (record tx_price)
└── No → Contacted seller?
    ├── Yes, sold within 24h → LOST_TO_OTHER_BUYER (timestamp)
    ├── Yes, changed mind → ATTEMPTED_CONTACT (screenshot or override)
    └── No →
        ├── ≥2 scam indicators → SCAM
        ├── Almost engaged before noticing → ALMOST_SCAM
        ├── Model right, not my segment → NOT_MY_SEGMENT (prompt: suppress similar?)
        └── Else → PASSED
```

## Validation experiments (BEFORE architecture lock)

| Order | Experiment | Cost | Go/no-go |
|---|---|---|---|
| 1 | Add 10 watchlist models — brand + identifier + max-price, ≤20min | $0 | Can't reach 10 → stop |
| 2 | 7-day manual deal-log on 3 groups | $0 | <2 acts/wk → value too low |
| 3 | 30-day Camoufox burner pilot. **Starts only when burner is `approved` on ≥2 of 3 groups.** Adaptive cadences. | $0 | Captcha >5% sustained OR M14 >5/visit sustained → re-evaluate |
| 4 | 300-post stratified VLM eval + post-type classifier eval + 50-post cataloging accuracy | ~$10-20 | F1 <0.80 OR classifier <85% OR cataloging <70% → rework |
| 5 | Valuation math + curve-source: k-NN on extracted + cold-start curve on 10 reference items | $0 | Median err >25% → switch strategy |

## Cost ceiling

- MiniMax PAYG: $5-7/mo (post-type classifier + extraction + conditional VLM + Option-B verifier within $0.50/day cap).
- Self-hosted: $0.
- Backblaze B2 (images): ~$0.50/mo.
- Telegram + Tailscale + cert + domain: $0.
- **Total: $5-8/mo cash.** Dev time not constrained (AI-assisted).

## Top risks for PRD/architecture

1. **Burner state degrades unpredictably** — trial showed inconsistent burner behavior across 3 runs. FSM + M14 + auto-rotate.
2. **FB renames GraphQL query** — shadow-mode capture of all op names; monthly review.
3. **Camoufox stealth regressions** — pin build; pilot validates; Patchright Plan B.
4. **MiniMax VN extraction quality unverified** — 300-post stratified eval gates.
5. **Catalog explosion / Option B overreach** — hardening PRD-binding.
6. **VN matching quality with custom normalizer** — M2/M12/M13/M6 surface fail-fast; v0.5 escalation defined.
7. **Post-type classifier accuracy** — Wk1 hand-label validation; regex belt-and-braces.
8. **Discount-curve maintenance** — quarterly review; M7 leading indicator.

## Operator overrides (transparency, carried from v4)

| Decision | Reviewers said | Operator chose | Risk mitigation |
|---|---|---|---|
| Cataloging | Option C (no LLM) | **Option B (hardened)** | Hardening PRD-binding |
| VN matching | Atlas Vector Search | **Custom normalizer** | M2/M12/M13/M6 surface fail-fast; v0.5 escalation |
| Dashboard timing | v0.5 | **v1** | Scope tightly bounded; no analytics/theming |

## Roadmap

- **v1:** This brief.
- **v0.5 (3-6mo):** Personalized ranker. Local Qwen if needed. Atlas Vector Search if VN normalizer fails. DeepAgents cataloging if Option B fails. Browser extension fallback. Marketplace ingestion. Learned depreciation curves. Full comment-list pagination. VN-location structured parser.
- **v2 (6-12mo):** Resell pricing. Arbitrage scanner. Group-discovery. Auto-negotiation (human-in-loop).
- v1 fails Wk6 gate → diagnose-and-fix; no v0.5 features.

## v5 decisions log (changes from v4)

**Invalidated by trial — removed:**
- "sale_post_id as post-type classifier" — false positive on rentals, services. LLM classifier mandatory.
- "?sorting_setting=CHRONOLOGICAL_LISTINGS" — filters out non-sale post types; switched to plain `CHRONOLOGICAL`.
- "Post IDs extractable from DOM" — DOM has zero post permalinks. GraphQL interception only.

**Validated by trial — locked in:**
- cloverlabs-camoufox 0.6.0 + headless + humanize=True + 1920x1080 viewport works against 3 production groups with no captcha.
- `GroupsCometFeedRegularStoriesPaginationQuery` is the production target.
- NDJSON `@defer`/`@stream` chunk merge is the parser shape.
- Single GraphQL response has body + attachments + author + feedback + curated comments. Pipeline 3→2 stages.
- Multi-item posts ~25-30%; `listings.model_matches[]` is 1-to-N.

**New concepts in v5:**
- **Burner Lifecycle FSM** (joining → pending → approved → active → flagged → burned) — Temporal-managed; gates validation experiment #3.
- **Post-type classifier** as fast-match step 0.5 — LLM-driven, 8 categories.
- **Inline image download** — FB CDN expires 24-48h; download during scrape.
- **`original_creation_time` vs `first_observed_at`** — distinct fields, distinct semantics. M2 measured from `first_observed_at`.
- **M14 (NEW): Burner health probe count** — `usePseudoBlockedUserInterstitialF3Query` count per visit.
- **M9 denominator changed** to `sale_candidate_posts` (post-classifier output, not raw posts).

**Pre-v4 decisions still valid:**
- 4 bounded contexts.
- Pattern 3 at 4 seams.
- Force-tag (block next alert until prev tagged).
- Fair-value frozen at alert time.
- Time-series immutability + `model_quarantined` event.
- Slow-tier outage handling (`fast_provisional` 24h TTL + SLO breach alert).
- Kafka disabled in v1; EventBus only.
- 13 (now 14) metrics + staged gates.
- Outcome decision-tree (not flat buttons).
- Validation experiments #1-5 with refined go/no-go signals.
- Operator overrides log: Option B (hardened), custom VN normalizer, dashboard v1.
