---
title: Product Brief — Facebook Sale Tracking ("Sale Radar")
author: Thuan
date: 2026-05-18
status: v5 — empirically grounded by Camoufox+Docker trial
sources:
  - _bmad-output/intend.md (verbatim brief — source of truth)
  - _bmad-output/brainstorming/brainstorming-session-2026-05-17-1100.md
  - _bmad-output/planning-artifacts/fb-scrape-empirical-findings.md (trial-validated reality)
  - _bmad-output/planning-artifacts/domain-model.md (collection schemas)
  - components/scraper-trial/captures/20260518T035813Z/ (the working evidence)
v5_changes_from_v4:
  invalidated_by_trial:
    - "FB classifies sales server-side via sale_post_id" → Wrong. sale_post_id only appears under ?CHRONOLOGICAL_LISTINGS filter, with high false-positive rate. LLM post-type classifier (step 0.5) is non-negotiable.
    - "Use ?sorting_setting=CHRONOLOGICAL_LISTINGS for the poller" → Replaced with ?sorting_setting=CHRONOLOGICAL.
    - "Post IDs from DOM scraping" → DOM has zero post permalinks. GraphQL response interception is the only path.
  validated_by_trial:
    - cloverlabs-camoufox 0.6.0 + headless + humanize=True + burner cookies + 1920x1080 = no captcha across multiple runs.
    - GroupsCometFeedRegularStoriesPaginationQuery is the production target for response interception.
    - Single GraphQL response carries body text + attachments + author + feedback + top-level comments. Pipeline collapses from 3 stages to 2 in the common path.
    - Multi-item posts are ~25-30% of sale-flagged posts. listings.model_matches[] is 1-to-N.
  new_architectural_concepts:
    - Burner Lifecycle FSM (joining → pending → approved → active → flagged → burned) as Temporal-managed state, gating validation experiment #3.
    - Image download is inline-during-scrape (FB CDN URIs expire 24-48h), not deferred.
    - original_creation_time vs first_observed_at: separate fields, separate semantics.
    - M14 (NEW): burner-health probe count metric.
---

# Product Brief: Sale Radar (v5)

## Executive Summary

**Sale Radar is a self-hosted personal deal-detection system for Vietnamese FB secondhand-electronics groups.** It runs Camoufox in Docker on a burner account, intercepts FB's GroupsCometFeedRegularStoriesPaginationQuery GraphQL responses, classifies post types via a cheap LLM, extracts the structured fields directly from the response (post body, attachments, author, feedback, comments), downloads photos inline, matches against an operator-curated MongoDB watchlist of specific models, and fires a Telegram alert when a watched model is listed materially below its fair value. Alerts use a force-tag mechanism: the next alert is queued until the previous one is tagged.

The operator manages the watchlist of specific models via both an interactive Telegram bot AND a Next.js dashboard. The system grows its category + alias catalog autonomously via an LLM verifier with hardened back-pressure (Option B); operator-owned `_data/category_depreciation_curves.yaml` drives secondhand discounting before observations accumulate.

The official FB Groups API was deprecated in April 2024; Camoufox-driven GraphQL response interception on a burner account is the only viable path. **The Camoufox + Docker setup is working end-to-end as of 2026-05-18 — 30 photos downloaded, 11 posts extracted, no captcha across 3 sustained runs.**

Single-user tool. v1 ships only when five validation experiments pass. v1 answers: *do FB groups produce alertable deals consistently enough to invest further?*

## The Problem

I'm a hobbyist/hacker who buys broadly across maker hardware (Pi, Orange Pi, Arduino, ESP32, sensors), components (SSD, RAM, CPU, GPU), consoles + games (Switch, Switch games), drones, and occasional cameras/laptops. Valuable listings appear randomly across dozens of FB groups, at any hour, and disappear within minutes. The spread is persistent — same Pi 5 16GB sells from 2.8tr to 4.5tr depending on condition, accessories, and seller urgency.

Today's coping strategies don't scale and produce notification fatigue. I miss deals because I'm asleep or working. Existing resellers with bot stacks capture deals I'd act on.

My buying isn't narrow ("I want a Sony A7III"). It's *opportunistic across a known set of interests*. A static 10-item watchlist won't capture the value, but a system that watches the specific models I add over time + grows its own catalog as the market evolves will.

## The Solution

A **two-stage pipeline** (collapsed from three since the GraphQL interception trial proved the fast-tier response already carries everything we need) plus background catalog-grow:

### Stage 1 — Capture + fast-extract (sub-60s)

Camoufox poller (running headless in Docker, burner cookies, `?sorting_setting=CHRONOLOGICAL`) navigates to a watched group. The interceptor catches each `GroupsCometFeedRegularStoriesPaginationQuery` response, splits the NDJSON chunks, merges via `@defer`/`@stream` `path` fields, and walks `data.node.group_feed.edges[].node` to extract: `post_id`, author, body text, attachments + photos, feedback counts, and FB's curated top-level comments. Photos download inline (FB CDN URIs expire 24-48h).

Then:
1. **Post-type classifier (step 0.5):** cheap LLM call (~$0.0001/post) decides `post_type ∈ {sale, buying_looking_for, give_away, trade, service_request, discussion, question, review}`. Only `sale` advances; `give_away` routes to a separate digest; everything else drops.
2. **Custom VN normalizer:** token-set ratio + numeric-attr + diacritic folding + abbreviation expansion → match against `models.aliases[]`.
3. **Match + price-gap check:** if watched model + price below fair-value floor → Telegram alert tagged "🔍 verifying…" with `original_creation_time`, listed price, preliminary fair-value range, thumbnail.

### Stage 2 — Slow-enrich (conditional, ≤5min p95)

Only triggered when stage 1 returns low-confidence fields. Three sub-paths:
- **Image OCR via VLM** (MiniMax `API-vlm`): when price/condition isn't extractable from `body_text` but might be in image text.
- **Comments pagination** (separate GraphQL `CommentsListPaginationQuery`): when `feedback.comment_count > 5` and the curated subset doesn't include obvious price negotiation.
- **Body-text VLM cleanup**: rare, for emoji-heavy or screenshot-text posts.

Only `slow_verified` observations enter the `listing-observation` time-series. `fast_provisional` rows enter with 24h TTL.

### Catalog-grow (background, Option B with hardened back-pressure)

If extraction identifies a model variant not in the catalog, **LLM verifier with hardened back-pressure** decides: alias / variant / new-model / pending_review. Hardening requirements (PRD-binding):

- **Calibration check** before each verifier decision: `p(operator_accept | agent_confidence=0.8) ≈ 0.8` measured weekly on closed pending_reviews; drift tightens threshold automatically.
- **Queue-depth back-pressure:** `pending_review` > 30 → confidence threshold 0.7→0.85 until queue drains.
- **Per-category thresholds:** sensors/components=0.85, consoles/drones=0.7, maker=0.75, default=0.8.
- **Hard daily LLM-spend cap:** $0.50/day env-configurable; when hit, agent stops auto-creating, routes everything to `pending_review` until midnight.

### Operator surfaces

**Both Telegram (interactive) AND Next.js dashboard (CRUD).** Operator preference.

- Telegram `/watch "Nintendo Switch 2" max 12tr` → agent resolves → cold-start if miss → confirms.
- Dashboard: watchlist + models + pending_review queue + alert log + per-model price-history + per-group health + burner state.

### Force-tag mechanism

Next alert queued (not sent) until previous tagged. Telegram digest "you have N untagged alerts" if pileup. Outcome capture via decision-tree prompt (not 7 flat buttons).

## Who This Serves

**Single user: Thuan.** Senior developer; daily Vietnamese FB group reader; buys 4-8 secondhand electronics items per quarter across consoles, maker hardware, components, drones, occasionally cameras/laptops. Comfortable with self-hosted infrastructure (Proxmox + Apple M5). AI-assisted development — *learning value per shipped slice* is the binding constraint, not engineering hours.

**Explicitly not for:** multi-user audiences, commercial reseller operations, future customers. No multi-tenancy, no public exposure, no auth beyond Tailscale.

## Success Criteria

Staged gates: **Week 2 (operational)**, **Week 6 (early product fit)**, **3 months (v1 verdict)**.

### Metric table

| # | Metric | Definition | Target | Type | Gate |
|---|---|---|---|---|---|
| 1 | Alert precision | `acted/(acted+passed+scam)`; `acted={bought, attempted_contact, lost_to_other_buyer}`; `not_my_segment` REMOVED from denom; excludes `no_outcome_logged` | ≥65% | Lagging | Wk6, 3mo |
| 2 | SLA p95 e2e | `alert_sent_at − first_observed_at` on eligible alerts (NOT `original_creation_time` — we can't control how stale FB serves posts) | ≤5min | Leading | Wk1 |
| 3 | Outcome compliance | Decision-tree completed within 24h | ≥80% | Leading | Wk2 |
| 4 | Underpriced buys | `gap_at_alert ≥20%`; fair_value frozen at alert | ≥1 by wk6, ≥3 in 3mo | Lagging | Wk6, 3mo |
| 5 | Engaged-day rate | Weighted: outcome=1.0, watchlist-add=1.0, pending-review-batch(≥5)=0.5 | ≥4.0/wk | Leading | Wk2 |
| 6 | Extraction F1 | Schema-F1 macro on weekly 50-post hand-label | ≥0.80 | Leading | Wk1 |
| 7 | Valuation calibration | Median `|fv − tx|/tx` on buys + weekly hand-priced | ≤15% | Leading | Wk2 |
| 8 | Cost / actioned alert | N/A guard if actioned <4/mo; else ≤$3/alert OR ≤$15/mo | conditional | Leading | Mo1 |
| 9 | Per-group sale-yield | Actioned alerts / 1k **`sale_candidate_posts`** ingested, per group (denominator is post-classifier output, not raw posts — sales are ~60% of feed) | ≥1 per group | Leading | Mo1 |
| 10 | Catalog quality | Operator rejection rate; valid if ≥10 decisions/wk; staged | Wk2 ≤50%, Wk6 ≤30%, 3mo ≤20% | Leading | Wk2, Wk6, 3mo |
| 11 | Segment precision | `1 − not_my_segment / total_alerts` | ≥85% | Leading | Wk6 |
| 12 | Alert internal latency | `telegram_delivered_at − fast_match_at` p95 | ≤10s | Leading | Wk1 |
| 13 | Slow-tier confirmation rate | `slow_verified / fast_alerted` within 5min | ≥85% | Leading | Wk2 |
| **14 NEW** | **Burner health probe count** | `usePseudoBlockedUserInterstitialF3Query` fires per group visit (p95 rolling 24h) | ≤2 | Leading | Wk1 |

### Gates

- **Week 2 gate:** M2, M3, M6, M7, M10, M12, M13, M14 must hit target. Any fail → diagnose root cause before more features.
- **Week 6 gate:** M1 ≥60% (relaxed), M4 ≥1, M5 holding, M11 ≥85%. Two of four fail → pause feature work.
- **3-month verdict:** Full table. ≥70% of metrics hit = v1 success → proceed to v0.5. Less than 70% = remediation, not v0.5.

### Anti-metrics (must NOT happen)

- **Main FB account banned.** Self-report; kill switch fires.
- **Burner state degrades to `flagged` more than 2× in 14 days.** Indicates upstream poller is too aggressive; auto-suspend scraping.
- **`fair_value_drift > 15% week-over-week` on any tracked model without supporting comp volume.** Auto-detectable; quarantine recent observations; ping operator.
- **`scam_almost_bought / alerts ≥ 5%`** (via `almost_scam` outcome).
- **Catalog explosion (time-decaying):** Wk1-2 ≤150 new models/wk; Wk3-6 ≤75/wk; steady ≤30/wk. OR rejection >40% Wk2 / >25% steady. Triggers auto-suspend of agent auto-creation.

### Outcome decision-tree (PRD spec — unchanged from v4)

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

Evidence requirements per outcome unchanged from v4.

## Scope

### In v1

- **Ingestion:** Camoufox burner (`cloverlabs-camoufox 0.6.0`) reading **3 electronics groups**: `muabannintendovn`, `436786680541005` (RPi VN 10K), `ArduinoVietNam1`. `?sorting_setting=CHRONOLOGICAL`. 30-day pre-v1 burner pilot validates current stealth.
- **Burner Lifecycle FSM:** modeled in Temporal as `BurnerSessionWorkflow`. States: `joining → pending → approved → active → flagged → burned`. Validation experiment #3 doesn't start the timer until burner is `approved` on ≥2 of 3 target groups.
- **Catalog (open-ended, agent-grown via Option B with hardened back-pressure):** Mongo `categories`, `models`, `pending_review` collections. Empty at start. Public-DB lookup tool for cold-start anchoring.
- **Watchlist:** MongoDB `watchlist` collection. **Both Telegram interactive `/watch` AND Next.js dashboard CRUD.** Cold-start happy + unhappy paths PRD-binding.
- **Post-type classifier (step 0.5):** LLM-based, 8 categories. Drops everything except `sale` from the main pipeline; `give_away` routes to a separate digest.
- **VN-matching strategy:** custom normalizer (token-set + numeric-attr + diacritic + abbreviation). No Vector Search in v1. v0.5 escalation defined if normalizer fails.
- **Two-stage pipeline** (fast-extract + conditional slow-enrich) as described.
- **Inline image download** (FB CDN URIs expire; download during scrape).
- **Comment ingestion:** FB's `interesting_top_level_comments` subset by default (free). Pay for `CommentsListPaginationQuery` only when `feedback.comment_count > 5` AND the post is a candidate alert.
- **Secondhand discount curve:** `_data/category_depreciation_curves.yaml` operator-owned, versioned. Hand-coded seed. v0.5 evolves to learned curves.
- **Valuation:** k-NN comp median over `listing-observation` for same model when ≥5 observations; else cold-start = `MSRP × depreciation_curve[category](item_age)` using `original_creation_time`. Conservative alert threshold (listed < p25). Scam floor <30%. Single use case with private methods.
- **Alerting:** Telegram bot. Hard cap **5 alerts/day total**. Force-tag mechanism. Outcomes via decision-tree prompt.
- **Outcome loop:** outcomes persisted with evidence; weekly digest summarizes residuals, pending_review queue, untagged-alert reminders.
- **Web dashboard (Next.js):** CRUD over watchlist, models, pending_review queue; alert log; per-model price-history charts; per-group health; burner state. Tailscale-only.
- **Deployment:** Proxmox Docker Compose — NestJS API, Temporal server + workers, MongoDB, Camoufox Python worker, Next.js dashboard. No Kafka in v1; EventBus only.

### Watchlist `/watch` flow — happy & unhappy paths (PRD-binding)

Unchanged from v4. See `domain-model.md` for details.

### Explicit non-goals in v1

- ❌ Vector Search (operator chose VN normalizer; revisit if matching quality fails).
- ❌ Local Qwen2.5-VL-7B VLM — v0.5.
- ❌ Personalized alert ranker — v0.5.
- ❌ Browser extension on main account — v0.5.
- ❌ FB Marketplace ingestion — v0.5.
- ❌ Multi-burner / per-cluster isolation — only at scale.
- ❌ LangChain DeepAgents for cataloging — v0.5 if Option B fails.
- ❌ Resell pricing assistant — v2.
- ❌ Arbitrage scanner — v2.
- ❌ Auto-negotiation — v2+ (human-in-the-loop send forever).
- ❌ Group-discovery via seller graph — v2.
- ❌ Public hosting / multi-user — never.

## Technical Approach

### Backend bounded contexts (4) — unchanged from v4

| Module | Responsibility |
|---|---|
| `ingestion-pipeline` | Burner sessions (FSM), Camoufox bridge, **GraphQL response interception**, NDJSON merge, post-type classifier, structured extraction, image download, VN normalizer, fast-match |
| `catalog` | `categories`, `models`, `pending_review`, `watchlist`. Option-B cataloging agent. Public-DB lookup. Operator approval workflows. |
| `valuation` | Fair-value, confidence bands, price-history queries, drift detection, depreciation-curve cold-start |
| `alert-outcome` | Alert generation, force-tag, decision-tree outcome prompts, Telegram bot, comment-pagination for negotiation-floor signal |

Pattern 3 (Module → Command → Use Case) at these 4 seams only. Inside a context: direct `@Injectable` DI.

### GraphQL interception (PRD-binding from trial)

The `ingestion-pipeline` Camoufox worker MUST:
1. Register `page.on("response")` handler filtered to URLs containing `/api/graphql/`.
2. Extract `fb_api_req_friendly_name` from request POST data; persist responses matching `GroupsCometFeedRegularStoriesPaginationQuery` and `GroupsCometEndOfFeedQuery`.
3. Treat response body as NDJSON; merge `@defer`/`@stream` continuations by walking each chunk's `path` field.
4. Walk `data.node.group_feed.edges[].node` to extract per-post fields (paths in `fb-scrape-empirical-findings.md` §3).
5. Drain in-flight responses with `page.wait_for_load_state("networkidle")` before close.

Schema-validated payloads only; treat Camoufox subprocess as untrusted boundary.

### Post-type classifier (PRD-binding)

- Cheap LLM call against MiniMax M2.7. Prompt classifies post into one of 8 types (`sale | buying_looking_for | give_away | trade | service_request | discussion | question | review`).
- Confidence threshold for "sale" advancement: 0.7. Below → drop with `_post_type_low_confidence` flag.
- Cost: ~$0.0001/post at scale; total <$0.10/mo at 50 posts/day.
- Fallback regex (Vietnamese sale markers `Bán`, `Pass`, `Thanh lý`, `Lên đời` + price token) as belt-and-braces; runs first, LLM only if regex returns low confidence.

### Burner Lifecycle FSM (PRD-binding from trial F34 + F50)

Temporal workflow `BurnerSessionWorkflow` manages state transitions:

```
joining → pending [send join request to group]
pending → approved [poll: GroupsCometVisitMutation succeeds AND pagination query fires]
approved → active [run for >24h without flagged signals]
active → flagged [pseudoblocked_probe_count > 5 per visit OR captcha shown]
flagged → active [recovery: 48h cool-down + reduced cadence]
* → burned [manual operator command or 3× flagged in 14d]
```

Per-group `join_state` is independent — burner can be `approved` on one group while `pending` on another.

### Image download (PRD-binding)

- Inline during scrape (FB CDN URIs expire 24-48h).
- Use Playwright `BrowserContext.request` to inherit session cookies + UA fingerprint (raw aiohttp is a soft scraping signal).
- Per-post directory: `images/<post_id>/<seq>-<media_id>.jpg`.
- Dedup by `media_id`; keep highest-resolution variant.
- Failure tolerant — `download_error` per photo; doesn't kill the run.
- Storage: hot ≤90d local disk; archive to Backblaze B2.

### Time-series immutability (unchanged from v4)

- Observations immutable, append-only.
- Alerts immutable; `gap_at_alert` frozen using `fair_value_at_alert_time`.
- `fast_provisional` rows enter with `confirmation_deadline = observed_at + 24h`; TTL job purges if slow-tier doesn't confirm.
- `model_quarantined` event excludes from comp queries; historical alerts flagged not retroactively re-attributed.

### Slow-tier outage handling (unchanged from v4)

- SLO breach (`slow_verified_within_5min < 70%` over 2h) → Telegram operator alert + auto-disable fast-alert firing until recovery.

### Orchestration

**Temporal — used only where it pays rent:**
- `BurnerSessionWorkflow` (long-running per-burner with FSM signals).
- `BurnerRotationSaga` (multi-week warmup).
- **NOT used for per-post or per-item workflows** (overkill at 50 posts/day; NestJS use case + EventBus suffices).

### Data (MongoDB) — see `domain-model.md`

- Regular collections: `categories`, `models`, `pending_review`, `listings`, `watchlist`, `sellers`, `groups`, `burners`, `comments`, `outcomes`, `alerts`.
- Time-series: `listing-observation` with `timeField=observed_at`, `metaField={model_id, group_id}`.
- No Vector Search in v1.

### Standards alignment (unchanged from v4)

Per `.knowledge-base/technical/standards/`:
- Error codes `-400xxx`, `SUBJECT_REASON`. Claims: `ingestion-pipeline` 061-100, `catalog` 101-140, `valuation` 141-180, `alert-outcome` 181-220.
- Use case return types: GET → Presenter; POST/PUT/DELETE → ResponseModel; cross-module command handlers → Presenter; `valuation` internal callers → Presenter; `pending_review` mutations → ResponseModel.
- Logging: critical events + external failures + rollbacks + cataloging decisions + force-tag pileups + **burner state transitions**.
- Testing: ≥80% unit with `mongodb-memory-server`; E2E replicates `main.ts` + `--runInBand`.
- Comments: zero what-comments.

### Design patterns

- **Factory** (`ingestion-pipeline/parsers/`): `FacebookGraphQLParser`, `MarketplaceGraphQLParser` (v0.5), `ImageOnlyPostParser`, `DefaultPostParser` (mandatory fallback).
- **Factory + Explorer** (`alert-outcome/evaluators/`): `@AlertEvaluatorRule(type)` for alert rule routing.
- **Chain of Responsibility:** none in v1.

## Risks & Mitigations

| Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|
| **Camoufox stealth regressions / build drift** | Burner banned faster | Medium | Pin specific cloverlabs-camoufox build; 30-day pre-v1 pilot; M14 watches pseudoblocked-probe rate; Patchright (Chromium) Plan B. |
| **FB renames GraphQL query** | Pipeline blind overnight | Medium | Capture all GraphQL ops in shadow mode for 30 days; alerts on query-name disappearance; brief monthly review of new ops. |
| **Burner state degrades unpredictably** | Scrape success drops | High | Burner FSM + M14 + auto-rotate on flagged>2 events. Trial showed inconsistent burner behavior across 3 runs — this is real. |
| **MiniMax VN extraction quality unverified** | Hallucinated catalog | Medium | 300-post stratified hand-labeled validation BEFORE architecture lock. |
| **Catalog explosion / Option B overreach** | Catalog becomes noise | Medium-High | Hardening: calibration + back-pressure + per-category + daily $-cap. M10 staged. |
| **VN matching with custom normalizer** | M2 SLA fails on VN content | Medium | Operator-maintained dictionaries; M2/M12/M13/M6 surface failures; v0.5 escalation to Vector Search. |
| **Discount-curve maintenance** | Cold-start fair values drift | Medium | Quarterly review prompt; M7 leading indicator. |
| **Force-tag friction** | M3 drops | Medium | Decision-tree ≤30s; lightweight evidence; weekly digest. |
| **Main FB banned via burner linkage** | Catastrophic | Low | Hard isolation: burner in Camoufox+Tailscale-exit; main on personal devices; burner reads-only. |
| **Image storage growth** | Disk fills | Low-Medium | 90d hot retention; archive to Backblaze; metric for disk%. |
| **Post-type classifier accuracy** | Sale posts dropped or non-sales advance | Medium | Confidence threshold + regex belt-and-braces; Wk1 hand-label 50-post classifier validation. |
| **Public-DB lookup unreliable for VN-market items** | Cold-start MSRP wrong | Medium | Region-aware; flag as low-confidence; require ≥5 obs before tightening. |
| **System rots** | Silent failures | Medium | Lights-out self-monitoring on Telegram. |
| **Dashboard scope creep** | v1 slips | Medium | Constrained to CRUD + alert log + price-history charts + group/burner health; no analytics; no theming. |

## Validation Sequence (cheapest-first; runs before/in-parallel-with PRD)

| Order | Experiment | Cost | Go/no-go |
|---|---|---|---|
| 1 | **Add 10 specific models to watchlist** via intended Telegram-like flow. Each entry MUST specify brand + identifier + max-price. | $0 | Can't reach 10 valid → stop. |
| 2 | **7-day manual deal-log** — scroll 3 groups daily, record every would-act-on deal. | $0 | <2 acts/wk → value too low. |
| 3 | **30-day Camoufox burner pilot.** Starts only when burner is `approved` on ≥2 of 3 target groups (verified manually). Reads only; daily metrics: posts/day, captcha-rate, pseudoblocked-probe-rate, ban events; test adaptive polling cadences. | $0 | Captcha >5% sustained OR M14 >5/visit sustained → re-evaluate. |
| 4 | **300-post stratified VLM extraction + post-type classifier eval.** 100 text-rich + 100 image-heavy + 100 messy/mixed. Plus 50-post agent cataloging accuracy (target ≥80%). | ~$10-20 PAYG | Macro F1 <0.80 OR classifier <85% OR cataloging <70% → rework. |
| 5 | **Valuation prototype: math + curve-source.** k-NN comp valuation + cold-start fallback. Tested separately. | $0 | Median err >25% vs hand-priced → switch strategy. |

## Cost Ceiling (monthly, v1 steady-state)

- **MiniMax PAYG:**
  - Post-type classifier (50 posts/day): ~$0.10/mo
  - 50 text-LLM extraction calls/day: ~$1.50/mo
  - Conditional VLM (estimated 5 image-OCR calls/day): ~$0.30/mo (gated; VLM only when needed)
  - Option B cataloging verifier (~5 new-model decisions/day, $0.50/day cap): ~$3-5/mo within cap
  - Public-DB lookup overhead: negligible
  - **Total LLM: $5-7/mo PAYG**
- **Self-hosted (Mongo, Temporal, NestJS, Next.js, Camoufox):** $0.
- **Backblaze B2 cold storage (images):** ~$0.50/mo (estimated 2GB/mo growth).
- **Tailscale, Telegram, certs:** $0.
- **TOTAL: $5-8/mo cash.**

Development time not constrained (AI-assisted dev).

## Roadmap (v1 → v0.5 → v2)

**v1 — radar + Telegram + dashboard + Burner FSM + LLM post-type classifier + 2-stage pipeline + Option-B cataloging + custom VN normalizer.** Ships when validation experiments 1-5 pass + Week-2 gate metrics hit target.

**v0.5 (3-6mo post-v1)** — Personalized alert ranker. Local Qwen2.5-VL-7B if MiniMax cost or VN quality fails. Atlas Vector Search if VN normalizer fails. LangChain DeepAgents for cataloging if Option B fails. Browser-extension fallback on main. FB Marketplace ingestion. Learned depreciation curves. Full comment-list pagination (every post, not just curated subset). VN-location structured parser.

**v2 (6-12mo post-v1)** — Resell pricing assistant. Arbitrage scanner. Group-discovery via seller graph. Expansion beyond electronics. Auto-negotiation suggestions (human-in-loop send forever).

If v1 fails Week-6 gate, response is **diagnose-and-fix the failed metric**, not add v0.5 features.

## Operator Override Log (transparency, carried from v4)

| Decision | Reviewers said | Operator chose | Documented risk |
|---|---|---|---|
| **Cataloging strategy** | Option C (no LLM) | **Option B (LLM verifier with hardening)** | Higher cost; depends on calibration discipline. Mitigation: hardening PRD-binding. |
| **VN matching** | Atlas Vector Search | **Custom normalizer** | Levenshtein/token-set may underperform. Mitigation: M2/M12/M13/M6 fail-fast; v0.5 escalation defined. |
| **Web dashboard timing** | v0.5 | **v1** | Scope creep risk. Mitigation: bounded to CRUD + log + charts + group/burner health; no analytics/theming/auth-UI. |

## Trial validation log (v5 NEW)

v5 brief stands on empirical evidence from the `components/scraper-trial` Docker probe:

- **2026-05-18 run `20260518T035813Z`**: 3 groups × `?CHRONOLOGICAL`; 15 distinct posts extracted; 30 photos downloaded; 0 download failures; valid JPEGs all; comment/feedback counts populated; 0 captcha across all 3 groups; M14 (pseudoblocked-probe count) at 1-3 per visit (within yellow threshold).

Full findings: `fb-scrape-empirical-findings.md`. Schemas: `domain-model.md`.
