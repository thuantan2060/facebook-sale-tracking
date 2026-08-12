---
stepsCompleted:
  - step-01-init
  - step-02-discovery
  - step-02b-vision
  - step-02c-executive-summary
  - step-03-success
inputDocuments:
  - _bmad-output/planning-artifacts/product-brief.distillate.md
  - _bmad-output/planning-artifacts/product-brief.md
  - _bmad-output/planning-artifacts/fb-scrape-empirical-findings.md
  - _bmad-output/planning-artifacts/domain-model.md
  - _bmad-output/intend.md
  - .knowledge-base/index.json
  - .knowledge-base/technical/application-design/clean-architecture-nestjs.md
documentCounts:
  briefs: 2
  research: 2
  intent: 1
  projectDocs: 2
  brainstorming: 1
workflowType: 'prd'
projectPosture: 'greenfield-product-on-brownfield-platform'
classification:
  projectType: web_app
  domain: general
  complexity: medium
  projectContext: greenfield-on-brownfield
  multiSurface: true
  surfaces:
    - telegram_bot
    - nextjs_dashboard
    - nestjs_api
    - temporal_workers
    - camoufox_scraper
  skipSections:
    - seo_strategy
    - accessibility_wcag
    - app_store_compliance
    - multi_tenancy_rbac
    - public_auth_flows
  keepNonDefaultSections:
    - burner_stealth_and_fsm
    - graphql_interception_spec
    - image_download_retention
    - llm_cost_ceiling_and_backpressure
    - time_series_immutability
    - operator_curated_yaml_artifacts
---

# Product Requirements Document - facebook-sale-tracking

**Author:** Thuan
**Date:** 2026-05-18

## Executive Summary

**Sale Radar is a self-hosted, single-user deal-detection system for Vietnamese Facebook hobbyist-electronics groups.** It runs a `cloverlabs-camoufox` browser inside Docker against a burner FB account, intercepts the `GroupsCometFeedRegularStoriesPaginationQuery` GraphQL response (DOM-based scraping is non-viable — FB has removed post permalinks from rendered HTML), classifies each post via a cheap LLM call, matches against an operator-curated MongoDB watchlist of specific models, and fires a Telegram alert when a watched model is listed materially below its real fair value.

The operator (Thuan) manages the watchlist through both an interactive Telegram bot and a Next.js dashboard. The catalog (categories, model aliases, variant axes) grows autonomously through an LLM verifier with hardened back-pressure (Option B): weekly calibration check, queue-depth back-pressure, per-category confidence thresholds, hard $0.50/day LLM spend cap. Force-tag mechanism: the next alert is queued — not sent — until the previous one is tagged via a decision-tree outcome prompt. Every alert closes the feedback loop on alert precision, segment precision, and catalog-quality metrics.

v1 ships when five validation experiments pass — watchlist resolves to 10 specific models, 7-day manual deal-log produces ≥2 actionable deals/week, 30-day burner pilot stays under captcha threshold, 300-post stratified VLM eval hits F1 ≥0.80, and valuation prototype stays within ±25% on a hand-priced reference set. The 3-month verdict question is binary: *do FB groups produce alertable deals consistently enough to invest further?*

**Status: Camoufox + Docker scrape pipeline working end-to-end as of 2026-05-18.** Trial extracted 15 distinct posts and 30 photos across 3 production groups with zero captcha — empirical evidence that the architecture works.

### What Makes This Special

Three stacked insights, in order of leverage:

1. **GraphQL response interception, not DOM scraping.** The official FB Groups API was deprecated in April 2024. Any DOM-based approach fails before it starts — the rendered HTML contains *zero* `/posts/<id>/` URLs. Sale Radar intercepts the `GroupsCometFeedRegularStoriesPaginationQuery` response, splits the NDJSON `@defer`/`@stream` chunks, and walks `data.node.group_feed.edges[].node` for canonical post IDs, body, attachments, author, feedback, and FB-curated top-level comments. One GraphQL response carries everything fast-match needs — pipeline collapses from three stages to two.

2. **Operator-curated MODELS, agent-grown CATALOG.** The operator manages a watchlist of *specific models* (Switch 2 OLED 128GB, Raspberry Pi 5 16GB) — not categories, not keywords. The Option-B LLM verifier grows the catalog of categories, aliases, and variant axes from observation, subject to PRD-binding hardening (calibration, back-pressure, per-category thresholds, daily $-cap). A static YAML watchlist goes stale; this compounds.

3. **Force-tag feedback loop.** Decision-tree outcome capture (BOUGHT / ATTEMPTED_CONTACT / LOST_TO_OTHER_BUYER / SCAM / ALMOST_SCAM / NOT_MY_SEGMENT / PASSED) blocks the next alert until the previous is tagged. Every tag is training signal for M1 alert precision, M11 segment precision, and M10 catalog quality. Most personal-automation tools stall at ~30% precision because the feedback loop is optional; here it's structural.

The differentiation moment isn't the first alert — it's the **second alert that fires correctly because you tagged the first as `NOT_MY_SEGMENT`** and the system actually learned. That's when it stops being a script and starts being a system.

**Why now:** FB Groups API deprecation makes Camoufox the only viable surface; `cloverlabs-camoufox 0.6.0` (May 2026) ships while upstream `camoufox` froze at 0.4.11 in January 2025; MiniMax PAYG at ~$5–7/mo makes the LLM economics work at single-user scale; AI-assisted development removes the engineering-hours objection that would have killed a 4-bounded-context NestJS app three years ago.

## Project Classification

| Dimension | Value |
|---|---|
| **Project type** | Multi-surface `web_app` — Telegram bot + Next.js dashboard + NestJS API + Temporal workers + Camoufox scraper. Single-user, Tailscale-only. |
| **Domain** | Consumer secondhand-resale tooling (general). No regulated-industry compliance applies. |
| **Complexity** | Medium overall — non-trivial engineering (Camoufox stealth, GraphQL interception, Burner FSM, time-series Mongo, LLM cataloging), but no compliance/certification overhead. |
| **Project context** | Greenfield product on a brownfield platform: new application built on the existing `components/api-server` NestJS boilerplate plus standards in `.knowledge-base/`. Trial-validated scraper at `components/scraper-trial/` constrains the ingestion approach. |
| **Surfaces** | Telegram bot · Next.js dashboard · NestJS API · Temporal workers · Camoufox scraper |
| **Skipped concerns** | SEO, public WCAG accessibility, app-store compliance, multi-tenancy, RBAC, public auth — all out of scope per single-user Tailscale-only posture |
| **Elevated concerns** | Burner stealth + Lifecycle FSM, GraphQL interception spec, inline image download with retention, LLM cost ceiling + back-pressure, time-series immutability, operator-curated YAML artifacts |

## Success Criteria

Success is staged across three gates — **Week 2 (operational)**, **Week 6 (early product fit)**, **3 months (v1 verdict)**. The 3-month gate is the binary question that started this project: *do FB groups produce alertable deals consistently enough to invest further?*

### User Success

The single user is the operator (Thuan). User success is measured by behavior change, not satisfaction surveys.

- **Behavior:** Operator scrolls Facebook *less* and the 4–8 secondhand items bought per quarter come through Sale Radar alerts.
- **Aha-moment definition:** The second alert that fires correctly because the operator tagged the first one as `NOT_MY_SEGMENT` and the system actually suppressed similar future alerts. This is when it stops being a script and starts being a system.
- **Completion scenarios:**
  - **Best:** Operator receives ≤5 alerts/day, tags each within 24h via the decision-tree prompt, and a portion convert to `BOUGHT` outcomes.
  - **Acceptable:** Operator receives 1–2 alerts/day, mostly tags within 24h, observes increasing alert precision week-over-week.
  - **Failure:** Operator ignores alerts, force-tag pileup accumulates, M3 (outcome compliance) drops below 80%.
- **Engagement metric (M5):** ≥4.0 weighted engaged days/week (outcome decisions × 1.0, watchlist adds × 1.0, pending-review batch ≥5 items × 0.5). Sustained engagement is the leading indicator that the system is producing usable signal.

### Business Success

Single-user system; "business success" is the **v1 verdict question at the 3-month gate**:

- **3-month verdict (binary):** ≥70% of the 14 metrics hit target → v1 succeeds → proceed to v0.5 roadmap. Less than 70% → remediation, no v0.5 features.
- **Cost ceiling:** ≤ $8/month total cash burn (MiniMax PAYG ~$5–7/mo + Backblaze B2 ~$0.50/mo + Tailscale/Telegram/cert $0). Cost per actioned alert ≤ $3 OR ≤ $15/mo absolute (M8, conditional on ≥4 actioned/mo).
- **Underpriced buys (M4):** ≥1 BOUGHT outcome with `gap_at_alert ≥20%` by Week 6; ≥3 by 3 months. This is the lagging indicator that the radar is finding *real* deals.

### Technical Success

Technical success metrics are gate-tied and trial-grounded.

- **M2 — SLA p95:** ≤5min from `first_observed_at` (our scrape timestamp, not FB's `original_creation_time` — we can't control FB's serving lag) to Telegram delivery, on eligible alerts. **Week 1 gate.**
- **M6 — Extraction F1:** ≥0.80 macro-F1 schema-fill score on a weekly 50-post hand-labeled sample. **Week 1 gate.**
- **M12 — Alert internal latency:** ≤10s p95 from fast-match to Telegram delivery. **Week 1 gate.**
- **M13 — Slow-tier confirmation rate:** ≥85% of fast-alerted observations get `slow_verified` within 5 min. **Week 2 gate.**
- **M14 — Burner health probe count:** ≤2 `usePseudoBlockedUserInterstitialF3Query` fires per group visit (p95, rolling 24h). **Week 1 gate.** Above 5 sustained triggers burner rotation.
- **M7 — Valuation calibration:** Median `|fair_value − transaction_price| / transaction_price` ≤15% on BOUGHT outcomes plus weekly hand-priced reference set. **Week 2 gate.**

### Measurable Outcomes

The full 14-metric table is the canonical reference. Restated here in compact form with staged gates:

| # | Metric | Target | Gate |
|---|---|---|---|
| 1 | Alert precision (`acted/(acted+passed+scam)`; `not_my_segment` excluded) | ≥65% | Wk6, 3mo |
| 2 | SLA p95 end-to-end (alert vs `first_observed_at`) | ≤5 min | Wk1 |
| 3 | Outcome compliance (decision-tree within 24h) | ≥80% | Wk2 |
| 4 | Underpriced buys (`gap_at_alert ≥20%`) | ≥1 by Wk6, ≥3 in 3mo | Wk6, 3mo |
| 5 | Engaged-day rate (weighted) | ≥4.0/wk | Wk2 |
| 6 | Extraction F1 (weekly 50-post hand-label) | ≥0.80 | Wk1 |
| 7 | Valuation calibration | ≤15% | Wk2 |
| 8 | Cost / actioned alert (conditional ≥4 actioned/mo) | ≤$3/alert OR ≤$15/mo | Mo1 |
| 9 | Per-group sale-yield (per 1k `sale_candidate_posts`) | ≥1 per group | Mo1 |
| 10 | Catalog quality (operator rejection rate; ≥10 decisions/wk floor) | Wk2 ≤50%, Wk6 ≤30%, 3mo ≤20% | staged |
| 11 | Segment precision (`1 − not_my_segment/total_alerts`) | ≥85% | Wk6 |
| 12 | Alert internal latency p95 | ≤10s | Wk1 |
| 13 | Slow-tier confirmation rate | ≥85% | Wk2 |
| 14 | Burner health probe count (M14, NEW) | ≤2/visit | Wk1 |

**Gate decisions:**
- **Wk2:** M2, M3, M6, M7, M10, M12, M13, M14 must hit. Any fail → diagnose before more features.
- **Wk6:** M1 ≥60% (relaxed), M4 ≥1, M5 holding, M11 ≥85%. Two of four fail → pause feature work.
- **3-month verdict:** ≥70% of metrics hit = success → v0.5 roadmap. Below 70% → remediation only.

**Anti-metrics (must NOT happen):**
- Main FB account banned (kill switch fires, self-reported).
- Burner state degrades to `flagged` more than 2× in 14 days (auto-suspend scraping).
- `fair_value_drift > 15%` week-over-week on a tracked model without comp support (auto-quarantine).
- `scam_almost_bought / alerts ≥5%` via `ALMOST_SCAM` outcome.
- Catalog explosion (time-decaying): Wk1–2 ≤150 new models/wk; Wk3–6 ≤75/wk; steady ≤30/wk. OR rejection rate >40% Wk2 / >25% steady. Triggers auto-suspend of agent auto-creation.

**Validation experiments (must pass before v1 ships):**

| # | Experiment | Cost | Go/no-go |
|---|---|---|---|
| 1 | Add 10 specific models to watchlist (brand + identifier + max-price) in ≤20 min | $0 | Can't reach 10 → stop |
| 2 | 7-day manual deal-log on 3 groups | $0 | <2 acts/wk → value too low |
| 3 | 30-day Camoufox burner pilot (starts only when burner `approved` on ≥2 of 3 groups) | $0 | Captcha >5% sustained OR M14 >5/visit sustained → re-evaluate |
| 4 | 300-post stratified VLM eval + post-type classifier eval + 50-post cataloging accuracy | ~$10–20 | F1 <0.80 OR classifier <85% OR cataloging <70% → rework |
| 5 | Valuation prototype: math + curve-source on 10 hand-priced reference items | $0 | Median err >25% → switch strategy |

## Product Scope

### MVP — Minimum Viable Product

The MVP ships when validation experiments 1–5 pass and the Week-2 gate metrics (M2, M3, M6, M7, M10, M12, M13, M14) hit target.

- **Ingestion:** Camoufox `cloverlabs-camoufox 0.6.0` burner reading 3 electronics groups (`muabannintendovn`, `436786680541005`, `ArduinoVietNam1`) via `?sorting_setting=CHRONOLOGICAL`. GraphQL response interception of `GroupsCometFeedRegularStoriesPaginationQuery`. Inline image download.
- **Burner Lifecycle FSM:** Temporal-managed `BurnerSessionWorkflow`. States: `joining → pending → approved → active → flagged → burned`. Per-group `join_state` independent.
- **Two-stage extraction pipeline:** Stage 1 fast-extract (sub-60s) — interceptor + 8-category LLM post-type classifier (step 0.5) + custom VN normalizer + watchlist match + price-gap check. Stage 2 slow-enrich (≤5 min p95, conditional) — image OCR / comment pagination / body cleanup only when fast-extract flags low confidence.
- **Watchlist:** MongoDB `watchlist` collection. Both Telegram interactive `/watch` AND Next.js dashboard CRUD. Cold-start happy + unhappy paths PRD-binding (public-DB miss, agent timeout, mid-flow abandonment, ambiguous candidates, nonsense input).
- **Catalog (Option B with hardened back-pressure):** Mongo `categories`, `models`, `pending_review`. LLM verifier with calibration + queue back-pressure + per-category thresholds + $0.50/day spend cap.
- **Valuation:** k-NN comp median over `listing-observation` when ≥5 observations; else cold-start = MSRP × depreciation_curve[category](item_age) using `original_creation_time`. Conservative alert threshold (listed < p25). Scam floor <30%.
- **Alerting:** Telegram bot. Hard cap **5 alerts/day total**. Force-tag mechanism (next alert queued until previous tagged). Outcome capture via decision-tree prompt (BOUGHT / ATTEMPTED_CONTACT / LOST_TO_OTHER_BUYER / SCAM / ALMOST_SCAM / NOT_MY_SEGMENT / PASSED).
- **Dashboard:** Next.js single-page-per-surface CRUD over watchlist, models, pending_review queue; alert log with outcome filtering; per-model price-history charts; per-group health; burner state. Tailscale-only.
- **Operator-curated YAML artifacts:** `_data/category_depreciation_curves.yaml` (versioned curves), `_data/abbreviation_expansion.yaml` (VN normalizer dictionary).
- **Observability:** Lights-out self-monitoring via Telegram. `scrape_runs` per-run log feeds Burner FSM transitions + M14 dashboard.
- **Deployment:** Proxmox Docker Compose — NestJS API, Temporal server + workers, MongoDB, Camoufox Python worker, Next.js dashboard. Tailscale-only. No Kafka in v1; NestJS EventBus only.

### Growth Features (Post-MVP, v0.5 at 3–6 months)

Triggered only after the 3-month verdict gate (≥70% of metrics hit). If v1 fails Week-6 gate, response is **diagnose-and-fix the failed metric** — not adding v0.5 features.

- **Personalized alert ranker** trained on accumulated outcome data (`BOUGHT` / `PASSED` / `NOT_MY_SEGMENT`).
- **Atlas Vector Search** — escalation path if custom VN normalizer fails M2/M12/M13/M6 metrics.
- **LangChain DeepAgents** for cataloging — escalation if Option B's `pending_review` queue overflows or rejection rate drifts beyond calibration.
- **Local Qwen2.5-VL-7B VLM** on Apple M5 — fallback if MiniMax cost or VN-language quality fails the 300-post eval.
- **Browser-extension fallback on main account** — manual capture path if burner pipeline degrades.
- **FB Marketplace ingestion** — second source beyond groups.
- **Full comment-list pagination** on every candidate alert (not just `interesting_top_level_comments` curated subset). Cost decision: ~30% network volume increase.
- **VN-location structured parser** — `location_text` → `{city, district, neighborhood}` schema.
- **Learned depreciation curves** replacing hand-coded `_data/category_depreciation_curves.yaml` once comp volume permits.

### Vision (v2 at 6–12 months)

Conditional on v0.5 success; vision-tier work, not scoped.

- **Resell pricing assistant.** Auto-suggested resale price for `BOUGHT` items via comp analysis + condition-tier projection.
- **Arbitrage scanner.** Cross-group price spreads on the same model.
- **Group-discovery via seller graph.** Auto-suggest new FB groups to monitor based on seller-overlap from existing groups.
- **Expansion beyond electronics.** Other hobbyist verticals as the catalog generalizes.
- **Auto-negotiation suggestions** — drafted seller-DMs for operator review and send (human-in-loop forever per Sale Radar's "no auto-actions" rule).

### Explicit non-goals (never in scope)

- Public hosting / multi-user — never. Single-user, Tailscale-only.
- Auth beyond Tailscale — never.
- Multi-tenancy or RBAC — never.
- Auto-purchase or auto-send to sellers — never (human-in-loop on every outbound action).
- Scraping main FB account at scale — never (burner isolation is structural).
</content>
