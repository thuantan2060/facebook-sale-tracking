---
stepsCompleted: [1, 2, 3, 4, 5]
inputDocuments: []
session_topic: 'Facebook secondhand sale tracking & deal-detection system'
session_goals: 'Generate ideas across extraction, valuation, alerting, architecture, UX, and growth — to inform PRD/architecture for a cheap, low-latency (<5min) deal-hunting and resell system'
selected_approach: 'ai-recommended'
techniques_used: ['First Principles Thinking', 'SCAMPER Method', 'Cross-Pollination', 'Failure Analysis (Pre-Mortem)']
ideas_generated: []
context_file: ''
---

# Brainstorming Session Results

**Facilitator:** Thuan
**Date:** 2026-05-17

## Session Overview

**Topic:** Facebook secondhand sale tracking & deal-detection system — monitor FB groups + Marketplace, extract items from posts/images, build market price history, estimate fair value vs. listed price, alert under-priced items within 5 min. Personal-buy + resell use cases. Future: auto-negotiation.

**Goals:**
- Surface novel approaches across ingestion, NLP/vision extraction, valuation modeling, alerting, UX, cost optimization
- Stress-test feasibility (FB ToS, anti-bot, cost ceilings)
- Produce a ranked idea inventory feeding into PRD + Architecture phases

### Session Setup

Cheap-first, self-host-friendly, async-first. Operator stack favors Python (FastAPI) for ingestion/ML, TS/Next.js for UI, PostgreSQL + pgvector, Redis, Docker on Proxmox. Existing Azure OpenAI access for vision/LLM where needed.

## Technique Selection

**Approach:** AI-Recommended Techniques
**Analysis Context:** Cheap FB deal-detection system with hard 5-min SLA and grey-zone ingestion risk; weight tilted toward ingestion/ToS reality.

**Recommended Techniques (4-phase flow):**

- **Phase 1 — First Principles Thinking:** Strip to immutable truths (what data exists, who controls it, what ToS/law says) before generating ideas. Prevents castles on broken ingestion.
- **Phase 2 — SCAMPER Method:** Traverse the system stack (ingestion → extraction → valuation → alerting → UX) through 7 lenses for fast breadth.
- **Phase 3 — Cross-Pollination:** Borrow from stock arbitrage, StockX/BotBroker, eBay sniping, Zillow Zestimate, Chrono24, Google Lens — solved problems in adjacent domains.
- **Phase 4 — Failure Analysis / Pre-Mortem:** Imagine month-6 death and convert failures into mitigations + ranked assumptions to validate.

**AI Rationale:** Phase 1 anchors reality; SCAMPER drives breadth; Cross-Pollination injects novelty from adjacent solved domains; Pre-Mortem closes with risk-anchored mitigations. Anti-bias: rotate domain every 10 ideas (ingestion → ML → UX → cost → legal → growth → edge cases). Target 100+ raw ideas before organizing.

## Phase 1 — First Principles Thinking

### User-confirmed anchors

- **Scope v1:** Electronics — phones, cameras, laptops. Deep comparables, well-defined SKUs.
- **Risk tolerance:** Medium. Burner FB account for ingestion; main account stays clean for messaging sellers. Accept periodic burner replacement.
- **Budget:** Self-host. MiniMax starter subscription available for LLM/VLM ceiling. Proxmox + Apple M5 free compute.
- **Ingestion path:** Camoufox-based hybrid (see below).

### Bedrock truths

**On the data:**
1. A FB post = HTML + images + occasional video, rendered from FB's internal GraphQL. Once visible in a logged-in session, it's bytes on your machine.
2. Extractable fields per post: author, group, timestamp, body, 0..N images, sometimes price, sometimes location, comments.
3. The 5-min SLA is bounded below by FB's own propagation (seconds) and above by ingestion cadence + processing latency.

**On Facebook:**
4. FB ToS forbids automated scraping without written permission. Detection vectors: headless browsers, datacenter IPs, abnormal request patterns, reverse-engineered mobile clients.
5. No official API for arbitrary group content. Graph API is for owned Pages. Marketplace Partner API is partner-only.
6. Legal grey zone (hiQ v. LinkedIn leans toward "public scraping ≠ CFAA violation" in US 9th Circuit, but FB ToS is contract law).
7. Practical risk for a single user: account ban, not lawsuit.

**On the market:**
8. VN groups are the action; Marketplace is secondary. Posts mix VN+EN, slang, "5tr5"-style prices.
9. Same item type has wide price spread driven by condition/accessories/mods/urgency — **this spread is the arbitrage opportunity**.
10. Posts often bundle multiple items.

**On you:**
11. Personal radar, not a marketplace. Win on tracked items only.
12. Best deals taken within minutes — you're competing with existing resellers and bots.

**On economics:**
13. Cheapest reliable ingestion = logged-in session on residential IP. Anything else costs more AND raises ban risk.
14. Local LLMs effectively free at your volume; vision via local VLM (Qwen2.5-VL on M5) or MiniMax for hard cases.

### Negotiable assumptions (challenge fuel for SCAMPER)

- Real-time push isn't possible without official API; 60-120s polling per group satisfies 5-min SLA.
- "Scraping" may be replaceable by browser extension on your natural use for some groups.
- Fuzzy item matching to watchlist may beat precise SKU extraction in v1.
- Median-of-last-30-days price may beat any ML valuation at your data scale.
- 2-tier alerting (instant for watchlist, digest for opportunistic) reduces notification fatigue.

### Ingestion option trade-off (Camoufox added)

| Option | Risk | Coverage | Setup | Ongoing $ | Notes |
|---|---|---|---|---|---|
| A. Browser extension on own session | Very low | Limited to tabs visited | Low | $0 | Indistinguishable from human; needs always-on machine |
| B. Playwright + stealth plugins | High | Full | Medium | $0 | JS-injected patches detectable by FB |
| C. **Camoufox (Firefox-fork, engine-level fingerprint spoof)** | **Low–Medium** | Full | Medium | $0 | Best OSS stealth as of 2025; still vulnerable to behavioral signals |
| D. Patchright / Rebrowser-Patches | Medium | Full | Low | $0 | Fixes CDP leaks for Chromium; doesn't touch fingerprint surface |
| E. Mobile MQTT (fbchat-like) | High | N/A for groups | High | $0 | Wrong tool for group posts |
| F. + Residential proxy on any | Lowers IP risk | — | Low config | $50-200/mo | Skip at your scale |
| G. **Hybrid: Camoufox (burner) + Extension (main)** | Distributed | Highest | High | $0 | Recommended target state |

### Detection model — what FB actually checks (late 2025)

- Fingerprint: Canvas, WebGL, AudioContext, fonts, screen, navigator. Camoufox spoofs at engine level.
- CDP leaks: `navigator.webdriver`, CDP runtime patterns. Patchright fixes for Chromium; Camoufox uses Firefox (no CDP).
- TLS/JA3: Camoufox matches real Firefox; Chromium-stealth still leaks Chrome JA3.
- Behavioral: request timing, scroll, mouse jitter, dwell, action sequences. **No tool fixes this — must script human-like behavior.**
- Account graph: new account + many group joins + only reading = suspicious. Mitigation: warm-up burner over 2-3 weeks with normal activity before scraping.

### Phase 1 decisions

1. **v1 = Camoufox + burner account.** Build end-to-end with this before adding extension.
2. Browser extension on main = v1.5 nice-to-have for instant-deal capture during natural use.
3. Burner warm-up = 2-3 weeks of normal activity before scraping turns on.
4. No residential proxies in v1. Home IP is residential.
5. Account replacement is a *routine config operation*, not a code change — design for it from day 1.
6. Camoufox runs in Docker on Proxmox (Xvfb), persistent profile per burner, varied session shapes (4-8 sessions/day, 5-10 min each, includes feed scroll + 3-5 target groups).
7. **Plan for 1-2 burner burns per year.** Don't be surprised; engineer for it.

### Verification round — assumptions cross-checked against authoritative sources (2026-05-17)

| Assumption | Verified | Source | Outcome |
|---|---|---|---|
| FB ToS forbids automated data access | YES — stronger than claimed; explicit in Section 3.2(3) | facebook.com/legal/terms (eff. 2025-01-01) | Risk framing tightened; still ban-not-lawsuit for personal use |
| No official Groups API | YES — worse: fully deprecated 2024-04-22 (all permissions removed) | TechCrunch, Sprinklr, Meta dev blog | No "wait for API" option; grey-zone is only path |
| Marketplace Partner API closed for our scope | YES — restricted to vehicles + real estate verticals only | developers.facebook.com/docs/marketplace/partnerships | Closed door for electronics; Camoufox-only path |
| Camoufox is best-in-class OSS stealth, actively maintained | YES — 8.4k stars, v150.0.2 May 2026, C++-level spoofing | github.com/daijro/camoufox | Decision locked |
| Camoufox passes Meta properties | YES — independent benchmarks show 0% detection on Instagram without cookies | Multiple stealth benchmark repos 2025-2026 | Strong direct signal for FB |
| Patchright (Chromium) inferior to Camoufox | YES — reduces detection 100%→67% (vs Camoufox 0%) | pim97 anti-detect-browser-tools-tech-comparison | Patchright = fallback only |

**Net effect on plan:**
- ❌ Idea #11 (RSS-Bridge/RSSHub for FB groups) struck — those bridges scrape underneath; same risk class, less control.
- ❌ "Wait for official API" struck — doesn't exist, won't come back.
- ✅ Camoufox + Camoufox-fallback-to-Patchright is the documented ingestion path.
- ⚠️ New risk: Camoufox's Firefox base could fall behind. Track upstream Firefox version in dependency monitoring; Patchright fallback maintains optionality.

## Phase 2 — SCAMPER Ideas (8-68)

Anti-bias domain rotation applied (ingestion → ML → UX → cost → legal → growth → edge cases). Status flags: ✅ Phase-1-aligned, ⚠️ depends-on-verification, ❌ struck by verification.

### S — Substitute
- **8.** Run Camoufox on Mac M5 during dev — same fingerprint surface, $0 power cost.
- **9.** Event-driven ingestion via FB notifications; extension catches toast/badge.
- **10.** Mobile site (`m.facebook.com`) for leaner DOM. ⚠️ verify DOM stability.
- **11.** ❌ RSS-Bridge / RSSHub for FB groups. Struck: same risk class, less control.
- **12.** Regex+dictionary first for VN prices ("5tr5", "5tr500k"), LLM fallback only on miss.
- **13.** Local Qwen2.5-VL-7B on M5 instead of Azure OpenAI vision.
- **14.** Watchlist-embedding gate before LLM extraction (cuts compute 10-100x).
- **15.** Direct VLM prompting in place of OCR+NLP pipeline.
- **16.** k-NN winsorized median over embedded descriptions instead of training a price model.
- **17.** Anchor to public databases (GSMArena, NotebookCheck, B&H) for cold-start valuation.
- **18.** Price distribution (p25/p50/p75) instead of point estimate.
- **19.** Telegram bot for alerts (free, inline buttons, multi-device).
- **20.** WhatsApp via Twilio as redundant alert channel (~$0.01/msg).
- **21.** Metabase/Grafana on Postgres for dashboards; embed via iframe.
- **22.** Notion DB as front-end synced from Postgres ($0 dev, mobile-ready).

### C — Combine
- **23.** Single ingestion DAG: extension + Camoufox both write to `raw_posts(source)` with dedup on `(group_id, post_id)`.
- **24.** Alert dismissals feed watchlist embedding retraining.
- **25.** Deal score combines price-vs-median + post-age + group-velocity (time-decayed).
- **26.** Seller-history-weighted valuation (dealer vs one-off seller).
- **27.** Persist only Public-group posts; Private-group posts ephemeral. Legal mitigation.
- **28.** Redis kill-switch flag; disables all ingestion in <10s on captcha spike.
- **29.** Snapshot post HTML + image hashes at alert time as evidence (seller edits/deletes).

### A — Adapt
- **30.** Candlestick price-history charts per item type (OHLC per week).
- **31.** StockX-style comp page: last 30 observed sales + current asks.
- **32.** Camelcamelcamel-style patient-buy alerts ("Sony A7III < $800, no urgency").
- **33.** Dependabot-style "propose to track" PRs from network-effect discovery.
- **34.** Jira-style alert states: New → Reviewing → Messaged → Negotiating → Bought/Lost/Passed. Tracks personal funnel.
- **35.** `intfloat/multilingual-e5-large` embeddings for VN text.
- **36.** CLIP-style joint text+image embeddings.
- **37.** Few-shot anchored watchlist queries to bias the extractor.

### M — Modify (magnify/minify)
- **38.** Magnify image analysis on tracked high-value items: lens ID, shutter count from screen-photos, sensor dust detection.
- **39.** Magnify comment scraping — "can do 4tr5" replies reveal negotiation floor.
- **40.** Magnify temporal — re-fetch tracked posts hourly; price edits = urgency signal.
- **41.** Minify image extraction in v1 to {device-type, damage-bool, accessory-count}.
- **42.** Minify watchlist to 5 items in v1.
- **43.** Minify groups monitored to 3 high-volume electronics groups in v1.
- **44.** Detect competing bots (same seller, instant-reposts, copy-paste templates); downweight those groups.
- **45.** `phash` reverse search to flag scam-stock-image posts.

### P — Put to other uses
- **46.** Resell pricing assistant: "list at $X for 7-day sell, $Y for instant" using observed velocities.
- **47.** Weekly trend reports per watched item.
- **48.** Buy-low/sell-high arbitrage scanner — gap-detection between radar and resell estimate.
- **49.** Dealer detection: surface high-frequency sellers above-median; auto-block from alerts.
- **50.** Group health dashboard: alert-conversion per group; prune dead groups.
- **51.** Group discovery via seller graph — find groups your sellers post in.
- **52.** [Future] Anonymized comp-data sharing/sale. Privacy/legal hurdles.

### E — Eliminate
- **53.** Eliminate explicit watchlist eventually; learn from click/save/snooze signal.
- **54.** Adaptive per-group cadence based on activity waves.
- **55.** Eliminate the VM; run burner browser in Selkies/KasmVNC container you attach to.
- **56.** Quiet-hours: queue overnight to morning digest.
- **57.** Eliminate Postgres in v0; SQLite + Litestream to R2.
- **58.** Eliminate Redis in v0; Postgres LISTEN/NOTIFY or polled `pending_jobs`.
- **59.** Eliminate vision API in v0; text-only first; add VLM when text-only false-negative becomes measurable.
- **60.** Eliminate web UI in v0; Telegram-bot-as-UI; add web in v0.5.

### R — Reverse/Rearrange
- **61.** Reverse "scrape then match" → poll FB search-result URLs generated from watchlist items (FB filters; we ingest less).
- **62.** Reverse alert semantics: "fair-priced item appearing in a new geographic group" (regional arbitrage).
- **63.** Reverse roles: post buying-posts as the burner; let sellers DM you.
- **64.** Reorder pipeline: valuation BEFORE extraction confidence — outlier prices trigger deep LLM verification.
- **65.** Event-sourced storage: posts as immutable events (each edit/comment is a new event).
- **66.** Captcha auto-route to phone for 10-sec human solve. Cheap robustness.
- **67.** One burner per group cluster (camera/phone/laptop) — ban-isolation.
- **68.** Watchlist exclusions ("never alert about iPhone") as complement to allow-list.

## Phase 3 — Cross-Pollination Ideas (69-112)

### Domain 1 — Stock arbitrage / HFT
- **69.** Co-locate ingestion + embeddings + valuation on one Proxmox host; no network hop in hot path.
- **70.** Pre-compute watchlist embeddings, recent-comp medians, dealer blocklist into Redis at boot.
- **71.** Order-book mental model per item: bids (your max-pay) vs. asks (live listings).
- **72.** Stale-quote pruning: drop listings >48h with no engagement from median computation.
- **73.** Risk limits / circuit breakers: max alerts/hr, max outbound messages/day.

### Domain 2 — StockX / sneaker resale
- **74.** "Bid / Ask / Last Sale" strip per item-detail page; sale-velocity 7-day.
- **75.** Condition tiers as structured taxonomy (Like-new/Mint/Used/For-parts) with separate medians per tier.

### Domain 3 — Zillow / real-estate AVMs
- **76.** Show your work: every estimate exposes its comparables, distances, spread.
- **77.** Confidence bands; suppress alert when band is too wide.
- **78.** Cold-start fallback chain: exact comps → near comps → public-DB MSRP × discount curve → suppress.
- **79.** AVM residual monitoring: track alert outcomes, residual drift triggers retrain.

### Domain 4 — Chrono24 / watches
- **80.** Structured-attribute extraction (force LLM into a schema): `{brand, model, variant, year?, condition_tier, accessories[], cosmetic_issues[]}`.
- **81.** "Papers premium" for electronics: box / charger / receipt / warranty as priced features.
- **82.** Reference DBs as truth: bootstrap product catalog from GSMArena/NotebookCheck/Wikipedia dumps.

### Domain 5 — Google Lens / Pinterest visual search
- **83.** Two-stage retrieval: embedding ANN shortlist → cross-encoder/LLM-judge re-rank top 10.
- **84.** Joint text+image embeddings (CLIP/SigLIP style).
- **85.** Saliency / background-subtraction (`rembg`) before VLM call → fewer distractions, smaller bills.

### Domain 6 — eBay sniping / SlickDeals
- **86.** Watchlist entries have `max_pay`, `min_condition`, `must_have_accessories[]`.
- **87.** Self-rate alerts (great/good/meh/spam) — feeds personalized ranker within a month.
- **88.** Out-the-door cost = list + shipping/distance + private-seller risk premium; that's what gets compared.

### Domain 7 — Scam patterns
- **89.** Reverse-image search across own DB + cross-platform; flag re-used images.
- **90.** Lower-bound floor: ignore alerts where price < 30% of fair value (likely scam/typo).
- **91.** Profile-age + friend-count gating (new accounts → flag).
- **92.** "Shipping-only / no in-person" rule for VN electronics → strong scam signal.

### Domain 8 — Trading-app UX
- **93.** Tracked items as cards on a single dashboard view: photo + lowest ask + fair range + today's alert count.
- **94.** 7-day sparkline next to every item name.
- **95.** "Watch the seller" — follow specific good sellers; alert on their new posts.
- **96.** Alert severity colors (Red ≥30% under / Orange 15-30% / Yellow watched-seller / Grey digest).

### Domain 9 — Anti-bot countermeasures
- **97.** Cookies in Vaultwarden; manual monthly refresh ritual; never in code/env.
- **98.** Session schedule on Gaussian around user's waking hours (no 24/7 uniform).
- **99.** Action diversity within sessions (feed, reactions, profile views) — pure group-mining is bot-shaped.
- **100.** Soft per-group rate-limit based on observed posting frequency.

### Domain 10 — Auto-negotiation (future)
- **101.** Anchored counter-offer generator (LLM + polite VN templates).
- **102.** Negotiation memory per seller per item; small playbook of moves.
- **103.** Reverse-auction broadcast offers (multi-seller same offer; VN-norm-tolerant).
- **104.** Never auto-send. Human-in-the-loop forever for the send button.

### Domain 11 — Cost discipline
- **105.** Hard daily VLM token budget; fall back to text-only when exhausted.
- **106.** Embedding cache by image phash; sellers repost same images.
- **107.** Storage tiering: hot Postgres / warm Postgres archive / cold Backblaze B2 or R2.

### Domain 12 — Black swans
- **108.** Selectors via semantic anchors (aria/role) not class names.
- **109.** Learned VN-currency parser (not hardcoded regex); quarterly retrain.
- **110.** Pre-cache 30 days of each group's content as buffer against admin bans; documented new-burner joining flow.
- **111.** Device-agnostic UI (Telegram + responsive web); no device pinning.
- **112.** Pause-all + auto-digest-on-return mode for vacation/illness.

### Phase 3 verification corrections

- **Idea #13/#15 (Qwen2.5-VL on M5):** Confirmed feasible on M5 32GB. M5 Neural Accelerators give ~4× TTFT speedup; 153 GB/s memory bandwidth. Benchmark before locking in — vision adds overhead.
- **Idea #35 (multilingual-e5-large for VN):** Per VN-MTEB benchmark, **`intfloat/multilingual-e5-large-instruct`** outperforms non-instruct variant 67.99 vs 63.87 on VN tasks. Use the **-instruct** variant. Consider `e5-Mistral-7B-Instruct` if quality > cost.

## Phase 4 — Pre-Mortem / Failure Analysis (113-144)

### Cause-of-death #1 — Main account banned via burner linkage
- **113.** Hard isolation: burner in Camoufox/Proxmox; main on personal devices; separate IPs (Tailscale exit / mobile).
- **114.** Burner reads only. No DM capability exposed. Main negotiates.
- **115.** Plan v2 ingestion plugins for Telegram, Zalo, Chợ Tốt, Carousell, r/hardwareswap. FB-ban-survives.

### Cause #2 — Notification fatigue
- **116.** Personalized alert ranker from day 1 (features × interactions; weekly logistic regression).
- **117.** Hard 5 alerts/day budget in v1.
- **118.** Sunday weekly self-audit digest with suppression suggestions.
- **119.** Sharp alert payload: price + band + % delta + thumbnail + distance + link + inline buttons.

### Cause #3 — Valuation confidently wrong
- **120.** Risk premium for unverifiable conditions (screen burn, sensor dust, battery, water damage).
- **121.** Photo-count gates per category (≥4 phones, ≥6 cameras, ≥3 laptops).
- **122.** Bought-it outcome loop with "as-described?" + actual-condition log.
- **123.** Conservative v1: only alert when listed < p25 of fair-band.

### Cause #4 — Camoufox detected; burner-rebuild burden
- **124.** `make new-burner ACCOUNT=foo` re-provisions in <2h clock time.
- **125.** Daily ingestion-health metrics; kill switch when captcha rate >5%.
- **126.** "Pause 48-72h" runbook on detection spikes.
- **127.** Browser extension on main as always-on degraded fallback.

### Cause #5 — Life happens, system rots
- **128.** Lights-out self-monitoring on Telegram; no silent failures.
- **129.** Auto-retention: 90d → cold, 1y → delete unless bought.
- **130.** <30 min/week maintenance budget for v1; anything more = automate or remove.

### Cause #6 — SLA missed; deals always gone
- **131.** Two-pipeline arch: fast (title-regex + cached lookup, <60s) vs slow (full LLM, offline).
- **132.** Per-group poll ≤60s during peak hours.
- **133.** Backpressure: fast-path workers dedicated; slow-path queue grows.
- **134.** Continuous SLA metrics: `alert_sent_at - post_created_at` p50/p95/p99 daily.

### Cause #7 — Bad data multiplies; hallucinations contaminate
- **135.** Confidence-weighted observations.
- **136.** Cross-check rule: two independent extractions must agree → price history.
- **137.** Drift detection on >15% median shifts; auto-quarantine.
- **138.** Manual override button feeds labeled set for extractor eval.

### Cause #8 — Legal / privacy
- **139.** PII redaction at storage; raw HTML deleted post-extraction.
- **140.** Local-only/Tailscale-only architecture; no internet exposure.
- **141.** "FB letter / member complaint" runbook documented BEFORE needed.

### Cause #9 — Auto-negotiation embarrasses
- **142.** Reaffirm #104: human-in-the-loop send forever.
- **143.** A/B test offer templates privately before broad use.
- **144.** VN-norm pragmatics review (native speaker / future-self).

## Riskiest-assumptions for v1 validation order

1. **Camoufox + burner reliability**: Throwaway minimal poller, 30-day reads, *before* extraction code.
2. **VLM extraction quality on VN posts**: 100 hand-labeled posts; measure P/R *before* schema lock.
3. **Watchlist depth**: Write 5-10 concrete items on paper today; if can't, system has nothing to do.
4. **User action propensity**: 1 week of manual scrolling 3 groups, log would-have-acted-on count. If <2/week, value below threshold.

## Phase 5 — Organize & Rank

**Total raw ideas:** 144 across 4 techniques and 12+ domains.

### Theme 1 — v1 architecture pillars (must-haves)

| Pillar | Ideas | Rationale |
|---|---|---|
| Camoufox + burner ingestion | 1-7, 23, 67, 113-115, 124-127 | Only path; verified best-in-class stealth |
| Two-pipeline (fast/slow) | 131-134 | SLA discipline; single-pipe LLM can't hit 5 min |
| Structured-schema VLM extraction | 12-15, 38-39, 80-82, 135-136 | Multi-item posts; condition matters |
| k-NN comp valuation + confidence bands | 16, 18, 76-79, 137 | Transparent; beats ML at our data scale |
| Telegram-first / web v0.5 | 19, 60, 96, 119 | Cheap UX; mobile-ready |
| PII redaction + local-only | 139-141 | Legal posture; no internet exposure |
| Outcome feedback loop | 24, 79, 87, 122, 138 | Prevents model rot + trust erosion |
| Burner-as-config rotation | 67, 124-127 | Routine ban recovery |

### Theme 2 — v1 explicit non-goals

- Browser extension on main → v0.5
- Marketplace ingestion → v0.5
- Auto-negotiation → v2
- Resell pricing assistant → v2
- Group discovery via seller graph → v2
- Multi-burner clusters → only when scaled
- Visual saliency, CLIP joint embeddings → v0.5 after text-only baselined

### Theme 3 — Validation experiments (do BEFORE code)

| # | Experiment | Time | Cost | Go/No-go signal |
|---|---|---|---|---|
| 1 | Write watchlist (10 concrete items + target prices) | 30m | $0 | Can't write 10? Stop. |
| 2 | 7-day manual deal log | 15m/day × 7 | $0 | <2 acts/wk? Value too low. |
| 3 | 30-day Camoufox + burner read pilot | 30d bg | $0 | Validates ban+captcha rates |
| 4 | 100-post VLM extraction eval | 1d | <$5 MiniMax | Locks schema + model |
| 5 | k-NN comp valuation prototype | 1d | $0 | Measures fair-value accuracy |

### Theme 4 — Key decisions locked (updated 2026-05-17 with user-specified stack)

1. Ingestion = Camoufox + burner (Python worker). Extension = v0.5 fallback. No proxies v1.
2. Hosting = Proxmox + M5. MiniMax cloud ceiling. No paid proxies.
3. **Stack:**
   - **Backend orchestration:** NestJS (boilerplate at `components/api-server` — Kafka, chain-of-repository, factory/explorer, e2e+unit standards already established).
   - **Workflow engine:** Temporal (TS SDK; `nestjs-temporal-core` or `temporal-contract` for NestJS integration; Python SDK for ML workers).
   - **Database:** MongoDB — native time-series collections for price history + Atlas Vector Search (self-hosted since 2025-09-17) for embeddings. One DB, not two.
   - **Dashboard:** Next.js (at `components/dashboard`).
   - **Browser automation:** Camoufox (Python; runs as Temporal activity worker).
   - **Alerts v1:** Telegram bot (TS); web UI v0.5+.
   - **Temporal infra dependency:** Temporal Server requires a SQL backend (Postgres typical) — accept this; Mongo is for app data only.
4. Embedding = `intfloat/multilingual-e5-large-instruct` (VN-MTEB verified).
5. VLM = Qwen2.5-VL-7B local first, MiniMax cloud fallback.
6. Scope = electronics; 1 burner; 3 groups; 5-10 watchlist.
7. Risk = medium; burner burns OK; main isolated.
8. Latency = fast <60s, full <5min, both measured.
9. Alert volume = hard cap 5/day v1.
10. Storage = hot Mongo time-series (90d) → archive collection (1y) → cold Backblaze B2 / R2.

### Architecture implications of stack swap

| Component | Pattern | Notes |
|---|---|---|
| Burner lifecycle | Long-running Temporal workflow per burner | Signals: start-session / captcha-detected / ban-detected / rotate-cookies. Survives Proxmox reboot. |
| Per-post extraction | Child workflow with retry policy + schedule-to-close | Fallback chain: text-regex → local-VLM → cloud-VLM as separate activity attempts. |
| Fast vs slow pipelines | Two Temporal task queues (`fast-pipeline`, `slow-pipeline`) with dedicated worker pools | Native primitive; no manual queue logic. |
| 5-min SLA | `workflow.condition(..., '5m')` timer | Triggers fast-path fallback or alerts on miss. |
| Ban recovery saga | Compensating workflow: stop ingestion → rotate burner → multi-week warmup → resume | Temporal saga pattern; manual orchestration would be brittle. |
| Per-tracked-item state | Long-running workflow per item; continue-as-new every N days | Holds order-book state (asks, sales, fair value); receives observation signals; emits alert signals. |
| ML/Python workers | Python Temporal worker for Camoufox poll, VLM extract, embedding compute | TS for IO/orchestration; Python for ML. Same workflow can route to both. |
| Storage shape | Mongo time-series collection (`listings_ts`) keyed by `metaField = {item_type_id, group_id}`, `timeField = observed_at` | Native compression + range queries. Immutable schema choice — design once. |
| Vector search | Mongo Atlas Vector Search on `listings.embedding` + `watchlist.embedding` | Self-hosted since 2025-09-17. Removes need for separate pgvector. |
| Domain events | NestJS boilerplate already has Kafka + domain-events pattern — use it for cross-module events (item-tracked, alert-sent, outcome-logged); reserve Temporal for long-running orchestration | Don't double up; Kafka = pub/sub; Temporal = durable execution. |

### Caveats validated for PRD

- Mongo vector search at <50M vectors: easily fits our scale.
- Mongo time-series: `timeField`/`metaField` are immutable post-creation — design upfront.
- Temporal needs its own SQL backend (Postgres typical) on Proxmox — extra service, accept it.
- NestJS workflow code: NOT `@Injectable`, NOT using DI (determinism requirement). Activities = `@Injectable`. Module layout must respect this.
- `temporal-contract` (Zod-based, end-to-end typed) preferred over `nestjs-temporal-core` for type safety across workflow/activity boundaries — validate at PRD time.

### Clean Architecture mapping (per `.knowledge-base/technical/application-design/clean-architecture-nestjs.md`)

#### Business modules (`src/modules/`)

Each = one bounded context with its own use cases, commands, controllers, models.

| Module | Responsibility | Key use cases |
|---|---|---|
| `group` | Register FB groups; monitoring cadence; health | RegisterGroup, ListGroups, UpdateGroupCadence, GetGroupHealth |
| `post` | Raw FB posts; immutable canonical store | IngestRawPost, GetPost, ListPosts |
| `listing` | Extracted item listings (1 post → N listings) | ExtractListings, GetListing, ListListings |
| `item-type` | Canonical product catalog | CreateItemType, MatchListingToItemType, GetItemType, GetPriceHistory |
| `watchlist` | User-tracked items + buy criteria | AddWatchlistEntry, ListWatchlist, UpdateCriteria, EvaluateForWatchlist |
| `valuation` | Fair-value computation + confidence | EvaluateListing, ComputeFairValue, GetValuation |
| `alert` | Generation, ranking, delivery | EmitAlert, RankAlerts, ListAlerts, DismissAlert |
| `seller` | Profiles, history, dealer detection | UpdateSellerProfile, GetSeller, ListSellerListings |
| `ingestion` | Burner orchestration surface (calls Temporal) | StartBurnerSession, ReportCaptcha, RotateBurner |
| `outcome` | User feedback loop | RecordOutcome, ListOutcomes, GetOutcomeMetrics |

#### Cross-module communication (Commands per Pattern 3)

| From | Command | To | Trigger |
|---|---|---|---|
| post | `ExtractListingsFromPostCommand` | listing | After raw post saved |
| listing | `MatchListingToItemTypeCommand` | item-type | After extraction |
| listing | `EvaluateListingCommand` | valuation | After type-match |
| valuation | `EvaluateForWatchlistCommand` | watchlist | After fair-value computed |
| watchlist | `EmitAlertCommand` | alert | When criteria match |
| alert | `RecordAlertOutcomeCommand` | outcome | User reports bought/passed/lost |
| outcome | `UpdateSellerReputationCommand` | seller | After bought-from-seller |
| ingestion | `IngestRawPostCommand` | post | Camoufox activity result |

#### Domain events (auto-Kafka via `shared/event`)

Coarse business-state events, not step events:
- `post.ingested` · `listing.extracted` · `listing.evaluated`
- `alert.emitted` · `alert.outcome-logged`
- `burner.captcha-detected` · `burner.banned` · `burner.rotated`
- `item-type.created`

#### Shared domain (`src/shared/domain/`)

- **Entities:** Post, Listing, ItemType, WatchlistEntry, Valuation, Alert, Seller, Group, Burner, Outcome.
- **Repository interfaces:** one per entity above.
- **API interfaces:** TemporalClientApi, LlmApi, VlmApi, EmbeddingApi, TelegramApi, ImageStoreApi, ObjectStoreApi.
- **Types/Enums:** Money (VND), PriceBand, ConditionTier, AlertSeverity, OutcomeStatus.

#### Where external systems sit (per guide §1.6 — infrastructure modules only)

| External | Interface | Impl | Wired in |
|---|---|---|---|
| MongoDB | `shared/domain/repositories/*.repository.interface.ts` | `shared/mongo/repositories/*.repository.impl.ts` | `shared/mongo/mongo.module.ts` (@Global) |
| Temporal | `TemporalClientApi` | `TemporalClientApiService` | `shared/api/api.module.ts` (@Global) |
| LLM/VLM/Embedding | `LlmApi`, `VlmApi`, `EmbeddingApi` | service impls | `shared/api/api.module.ts` |
| Telegram | `TelegramApi` | `TelegramApiService` | `shared/api/api.module.ts` |
| Kafka publishing | `KafkaApi` | existing boilerplate | already global |

Business modules import NONE of these directly — only the interfaces via DI tokens.

#### Where Temporal workflow code lives (outside Clean Architecture)

- **Workflow definitions:** `src/workflows/` — separate compilation target; NOT `@Injectable`; pure deterministic functions.
- **Activity classes:** `src/modules/{module}/activities/*.activity.ts` — `@Injectable`; call use cases; the ONLY bridge from Temporal back into the app's DI graph.
- **Worker bootstrap:** `src/temporal/worker.main.ts` — separate entry point alongside `src/main.ts`. NestJS app context is reused for activity DI.

Workflow examples we'll write:
- `BurnerSessionWorkflow` — long-running per-burner; signals: start-session, captcha-detected, ban-detected, rotate.
- `PostExtractionWorkflow` — child workflow per post; retry chain text → local-VLM → cloud-VLM.
- `ItemTrackingWorkflow` — long-running per tracked item; continue-as-new every N days.
- `BurnerRotationSaga` — multi-week warmup orchestration.

#### Mongo schema design (in `shared/mongo/schemas/`)

- **Regular collections:** post, listing, item-type (with `embedding` vector field), watchlist (with `criteria_embedding`), alert, seller, group, burner, outcome.
- **Time-series collection:** `listing-observation` — `timeField=observed_at`, `metaField={item_type_id, group_id}`. Each price edit = new observation. Listing table holds current state; observations table feeds median/comp queries.
- **Vector search indexes:** on `item-type.embedding` and `watchlist.criteria_embedding` (self-hosted Atlas Vector Search since 2025-09-17).

#### Use Case return types (per guide §1.5)

- GET endpoints → Presenters (`ListingDetailPresenter`, `PriceHistoryPresenter`, `PaginatedWatchlistPresenter`).
- POST/PUT/DELETE → Response Models (`AddWatchlistEntryResponse`, `RecordOutcomeResponse`).
- Cross-module command handlers → Presenters.
- Activity-invoked use cases → Presenters (cross-module-like boundary).

### Theme 5 — Top novel ideas (PRD callouts)

- **#31, #74** Bid/Ask/Last-sale page per item — cleanest UX abstraction.
- **#71** Order-book mental model for watchlist matching.
- **#39** Comment scraping for negotiation floors.
- **#75 + #80** Condition tiers + structured schema as twin foundations.
- **#88** Out-the-door cost (not list price) as the comparison.
- **#118** Sunday self-audit turns failure into tuning loop.
- **#136** Cross-check rule for hallucination defense.
- **#26** Seller-history-weighted valuation (dealer vs one-off).

### Suggested next BMAD steps

1. `/bmad-product-brief` — formalize problem/scope/MVP.
2. Run validation experiments 1-2 in parallel — free, go/no-go signal.
3. `/bmad-create-prd` — turn this + validated assumptions into PRD.
4. `/bmad-create-architecture` — Camoufox/two-pipeline/Postgres/Telegram core design.

---

## Session metadata

- **Ideas generated:** 144
- **Techniques used:** First Principles, SCAMPER, Cross-Pollination/Analogical, Pre-Mortem
- **Verification rounds:** 2 (ToS+APIs+Camoufox; Qwen2.5-VL+e5-large)
- **Assumptions corrected:** 4 (Groups API deprecated, Marketplace Partner scope, multilingual-e5 variant, Camoufox maintenance gap)
- **Output suitable as input for:** `/bmad-product-brief`, `/bmad-create-prd`

