---
title: Original Intent — Facebook Sale Tracking System
captured_at: 2026-05-17
captured_from: /bmad-brainstorming initial brief by Thuan
status: source-of-truth (do not overwrite; downstream artifacts derive from this)
---

# Original Intent

> Verbatim record of the operator's initial brief. Source-of-truth for all downstream PRD, architecture, and implementation work. Do not edit; supersede via a new dated section if intent changes.

## Brief (verbatim)

I want to build a facebook sale tracking system that can:
- Monitoring the sale secondhand item in facebook group from post, extract the item from  post (1 post can contain multiple item, item can in the image or post content)
- Build the price history for each type of item during time (use as market price)
- Estimate the actual value base on condition, additional, mods,.... Also tracking the estimated value of item during time
- Notify to me when detect an item that have estimate value better than sale price

Purpose:
- To buy the item for myself, I will tell the system what item I want to track
- To resell good value items

NFR:
- Expect the notification delay maximum 5 minutes as the post created
- Have good web UI for me to see the item price history
- Have a dashboard for overview tracking item, price trend,...
- Tracking multiple group
- Tracking multiple item
- Support post, market place post, image post,....
- Cheap solution is recommend

Future:
- Automatic negotiate price with seller

## Tech stack (operator-specified)

- **Backend:** NestJS with boilerplate `components/api-server`
- **Dashboard:** Next.js (`components/dashboard`)
- **Workflow:** Temporal
- **Database:** MongoDB
- **Browser automation:** Camoufox

## Constraints captured during clarification

- **Scope v1:** Electronics — phones, cameras, laptops.
- **Risk tolerance:** Medium. Burner FB account for ingestion; main account isolated for messaging sellers; accept periodic burner replacement.
- **Budget:** Self-host on existing Proxmox + Apple M5. MiniMax starter subscription is the cloud LLM/VLM ceiling. No paid proxies.
- **Backend structure:** Follows `.knowledge-base/technical/application-design/clean-architecture-nestjs.md`.
- **Always cross-check assumptions** against authoritative/official documents before locking decisions.

## Source artifacts derived from this intent

- `_bmad-output/brainstorming/brainstorming-session-2026-05-17-1100.md` — 144-idea brainstorm + verification rounds + locked decisions.
- `_bmad-output/planning-artifacts/product-brief.md` (v5, 2026-05-18) — empirically grounded by Camoufox+Docker trial.
- `_bmad-output/planning-artifacts/product-brief.distillate.md` (v5) — canonical input to `/bmad-create-prd`.
- `_bmad-output/planning-artifacts/domain-model.md` (v5) — collection schemas + PlantUML ERD with two-layer split (raw_* / listings).
- `_bmad-output/planning-artifacts/fb-scrape-empirical-findings.md` — F1-F65 findings from real trial runs against burner account.
- `components/scraper-trial/` — working Docker probe (cloverlabs-camoufox 0.6.0); GraphQL response interception validated end-to-end. Production parser will lift extractor/interceptor/image-download logic from here.

---

## Clarification log — 2026-05-18

Original intent above is verbatim and frozen. The following are refinements that emerged through brainstorming, planning, and the Camoufox+Docker trial. They supersede the corresponding lines in "Constraints captured during clarification" without rewriting the original.

### Scope refinement (supersedes line 46)

**Original:** "Scope v1: Electronics — phones, cameras, laptops."

**Refined:** Scope v1 broadened to hobbyist/maker hardware reflecting actual buying behavior:
- Consoles + games (Nintendo Switch family + titles)
- Maker hardware (Raspberry Pi, Orange Pi, Arduino, ESP32, sensors)
- PC components (SSD, RAM, CPU, GPU)
- Drones (DJI Mini/Mavic class)
- Occasionally cameras/laptops

Three monitored groups for v1: `muabannintendovn` (157K members), `436786680541005` (RPi VN 10K), `ArduinoVietNam1` (59K).

### MiniMax cost model refinement (supersedes line 48)

**Original:** "MiniMax starter subscription is the cloud LLM/VLM ceiling."

**Refined:** MiniMax **PAYG** within a hard $0.50/day cap is the model. Total ~$5-7/mo for v1 workload (50 posts/day × text-extraction + ~5 image-OCR calls + ~5 cataloging-agent decisions). The Starter subscription is wildly oversized at this load. Cost reasoning lives in `product-brief.md` §Cost Ceiling.

### Trial-validated architecture (new constraint)

**Originally implicit, now empirically locked:**

- **Camoufox build:** `cloverlabs-camoufox 0.6.0` (active fork; upstream `camoufox` froze at 0.4.11 in Jan 2025).
- **Scrape strategy:** GraphQL response interception of `GroupsCometFeedRegularStoriesPaginationQuery`. DOM-based scraping is non-viable — FB has removed post permalinks from rendered HTML.
- **Sort URL:** `?sorting_setting=CHRONOLOGICAL` (NOT `_LISTINGS` — that filter produces false-positive sale flags).
- **Burner lifecycle is first-class architecture:** modeled as Temporal-managed FSM (joining → pending → approved → active → flagged → burned), not as a runbook step.
- **Pipeline:** collapsed from 3 stages to 2 — single GraphQL response carries everything fast-match needs; slow-enrich is conditional (image OCR, comment pagination, body cleanup).
- **Multi-item posts (~25-30% of feed):** `listings → listing_items` 1-to-N relationship, not bolted on.

Full details: `fb-scrape-empirical-findings.md`.
