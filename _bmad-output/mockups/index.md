# UI Mockups — Super Observation Console

Ten static HTML mockups pulled from claude.ai artifacts on 2026-08-12. Design reference only. Open any file directly in a browser — each is self-contained apart from a Google Fonts link.

## Screens

| File | Screen | What it shows |
|---|---|---|
| [operations.html](operations.html) | Operations | Status strip, 14-day trends, per-channel table, pipeline drop-off, recent extractions |
| [crawlers.html](crawlers.html) | Crawlers | Per-channel config (interval, active hours, posts per pass, search terms), staged-changes diff, blocked-channel lock |
| [items.html](items.html) | Items | Baseline per item type with the comparable listings behind it; thin-sample and no-data states |
| [wishlist.html](wishlist.html) | Wishlist | Standing intents; target-price and below-baseline triggers, cold-start entry |
| [alerts.html](alerts.html) | Alerts | Delivered alerts with evidence, plus a suppressed list explaining non-alerts |
| [vocabulary.html](vocabulary.html) | Vocabulary | Item types, condition values as extraction instructions, staged version diff, detail modal |
| [skill-library.html](skill-library.html) | Skill library | Versioned instruction bundles (SKILL.md + references + examples), validation failures |
| [extractor-chotot.html](extractor-chotot.html) | Extractor (per channel) | Skills attached, prompt extension composed against the default prompt, conflict check |
| [dead-letter.html](dead-letter.html) | Dead letter | Rejected events with original payload and rejection reason |
| [assistant.html](assistant.html) | Assistant | Tool-call trace, proposed-write gate, stated capability limits |

## Shared design language

- Dark slate ground (`--void #070B10`), frosted-glass panels, luminous "data field" bands behind content sized to actual volume.
- Colour roles: `--signal` cyan = flowing/observed, `--ember` = attention, `--amber` = stale or staged, void black = nothing observed.
- Manrope for figures and UI, Be Vietnam Pro for Vietnamese listing text.
- Light and dark themes via `prefers-color-scheme` plus `[data-theme]` overrides.
- Every page carries an "Illustrative data — no listings ingested, no crawler connected" line.

## Divergence from the planning artifacts

These mockups model a **different system shape** than `_bmad-output/planning-artifacts/`. Read them as a design exploration, not as UI for the PRD as written.

| Mockups | Planning artifacts |
|---|---|
| Multi-channel: chotot.vn, several FB groups, marketplace | FB groups only, 3 named groups |
| "Baseline" from ≥8 comparables, no baseline claimed below that | k-NN comp median at ≥5 observations, else MSRP × depreciation curve |
| Vocabulary and skills authored in the console, published to crawlers as versioned extraction instructions | Catalog grown by an Option-B LLM verifier with `pending_review` |
| Wishlist entry with two independent triggers (target price, below baseline) | `watchlist` with `max_pay_vnd` + `alert_margin_pct` |
| Web-first; no Telegram surface, no force-tag, no outcome decision tree | Telegram-first, force-tag blocks the next alert, 7-outcome decision tree |
| Contract-versioned events with a dead-letter queue | `crawler.events` Redis stream (see `CLAUDE.md` §2.1) |

The dead-letter and crawler-config screens do line up with the real crawler boundary: rejected events keyed on an event id distinct from the listing id, and a blocked channel that never restarts on a timer.
