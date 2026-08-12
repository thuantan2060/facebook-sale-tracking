---
stepsCompleted: [1, 2, 3, 4, 5, 6, 7, 8]
lastStep: 8
status: 'complete'
completedAt: '2026-08-12'
inputDocuments:
  # This repo — planning artifacts
  - _bmad-output/intend.md
  - _bmad-output/brainstorming/brainstorming-session-2026-05-17-1100.md
  - _bmad-output/planning-artifacts/prd.md
  - _bmad-output/planning-artifacts/product-brief.md
  - _bmad-output/planning-artifacts/product-brief.distillate.md
  - _bmad-output/planning-artifacts/domain-model.md
  - _bmad-output/mockups/index.md
  - _bmad-output/mockups/*.html
  # This repo — standards
  - .knowledge-base/index.json
  - .knowledge-base/technical/standards/index.md
  - .knowledge-base/technical/application-design/index.md
  - .knowledge-base/technical/application-design/clean-architecture-nestjs.md
  # Crawler repo — authoritative for the integration contract
  - D:/Work/Personal/Sources/facebook-crawler/CLAUDE.md
  - D:/Work/Personal/Sources/facebook-crawler/prisma/schema.prisma
  - D:/Work/Personal/Sources/facebook-crawler/docs/RUNBOOK.md#domain-events
  - D:/Work/Personal/Sources/facebook-crawler/docs/superpowers/specs/2026-08-03-extraction-pipeline-design.md
  - D:/Work/Personal/Sources/facebook-crawler/docs/superpowers/plans/2026-08-04-configuration-ingress.md
workflowType: 'architecture'
project_name: 'facebook-sale-tracking'
user_name: 'Thuan'
date: '2026-08-12'
scopeDecisions:
  systemIdentity: 'super-observation-console'
  ingestionBoundary: 'external-crawler-event-contract-v2'
  layer2Ownership: 'read-crawler-extractions-store-console-owned-only'
---

# Architecture Decision Document

_This document builds collaboratively through step-by-step discovery. Sections are appended as we work through each architectural decision together._

## Scope Decisions (Step 1)

Three scope decisions were taken at initialization, because discovery found the
crawler repository already depends on this one in ways the PRD does not describe.

**1. This repository is the console.** The crawler names it
`super-observation-console` and already calls it: `CONSOLE_BASE_URL` and
`CONSOLE_API_TOKEN` are required crawler configuration, and a BullMQ job polls
`GET /api/crawler-config/:channelSlug` every 15 minutes. That endpoint does not
exist yet. The architecture covers the console: configuration publishing, event
ingest, baselines, wishlist, alerts, and the operator surfaces.

**2. Ingestion is external.** The boundary is event contract v2 on the Redis
stream `crawler.events`, plus the outbound HTTP configuration path. No Camoufox,
no burner FSM, no Temporal — the crawler owns burner lifecycle with BullMQ, and
the PRD's `ingestion-pipeline` module is superseded.

**3. Extraction is upstream.** The crawler performs LLM extraction and stores
`Extraction` and `ExtractedItem` rows carrying item type, condition, price in VND
minor units, bundle intent, gifts, and per-field certainty. This repository does
not re-extract and does not copy those rows into `listings` / `listing_items`.
It stores console-owned data only: vocabulary, skills, wishlist, baselines,
alerts, outcomes, and rejected events.

### Consequences for the planning artifacts

| Artifact | Status |
|---|---|
| `prd.md` §Product Scope ingestion | Superseded — Camoufox, burner FSM, two-stage pipeline |
| `domain-model.md` Layer 1 (`raw_posts`, `raw_photos`, `raw_comments`, `scrape_runs`, `burners`) | Superseded by the crawler's Postgres schema |
| `domain-model.md` Layer 2 (`listings`, `listing_items`) | Superseded by crawler `Extraction` / `ExtractedItem` |
| `domain-model.md` catalog, alerting, outcomes | Stands, subject to the vocabulary contract |
| `mockups/` | Promoted from divergent exploration to the console's UX reference |

### Open contract questions raised by the crawler

The extraction-pipeline design §11 records divergences that need a console-side
decision. Carried into later steps, not answered here:

- Bundle is seller intent, not item count — widens what enters baselines.
- `giftItems` is emitted; the console must decide whether to surface it.
- Confidence is a per-field enum (`certain` / `inferred` / `unknown`), not a score.
- `isShopSeller` is always null today; the console must read null as *unknown*.
- `promptTemplateVersion` is emitted with no console column to store it.
- Skills and per-channel prompt extensions exceed the PRD's FR-6, and a
  form-driven skill edit changes live extraction behaviour with no gate.

## Project Context Analysis

### Requirements Overview

**Source note.** No numbered requirements exist in this repository. The functional
requirements below are derived from three evidenced sources: the 10 UI mockups
(the operator surface), the crawler's extraction-pipeline design and
configuration-ingress plan (the two-sided contract), and `prd.md` (scope, hard
caps, metrics). The crawler cites console **FR-6, FR-28, and PRD §4.1**; that
document exists in neither repository, so those citations are unresolvable. This
architecture is the requirements source of record until a PRD catches up.

**Functional Requirements — 28 derived, 7 groups**

*FR-1 – FR-5 — Configuration publishing (console → crawler).* Serve
`GET /api/crawler-config/:channelSlug` returning vocabulary, prompt extension, and
skill manifest as one complete set, never a delta (FR-1). Serve
`GET /api/skills/:slug/:version` as `tar.gz` with a published `contentHash`
(FR-2). Authenticate with a shared bearer token (FR-3). Field names match the
crawler's reader exactly, because its ingest copies provenance into columns — a
renamed field resolves to nothing (FR-4). Version vocabulary, prompt extension,
and each skill on independent lines; skew between them is valid and recorded
(FR-5).

*FR-6 – FR-10 — Vocabulary authoring.* Item types with slug and display name
(FR-6). Condition values per item type, authored as the extraction instructions
the model reads, ordered, with an excluded-from-baseline flag (FR-7). Attributes
with closed domains per item type (FR-8). Per-field value bounds the crawler
validates against at runtime (FR-9). Staged edits publish as a new version;
published versions are immutable (FR-10).

*FR-11 – FR-14 — Skill library.* Author skills in Agent Skills format — `SKILL.md`
with frontmatter plus supporting files (FR-11). Version on publish; a published
version is never rewritten (FR-12). Validate before publish: frontmatter
completeness, and instructions directing the model to guess are rejected (FR-13).
Compute and publish `contentHash` over a sorted `(path, digest)` tree (FR-14).

*FR-15 – FR-18 — Event ingest.* Consume `crawler.events` as consumer group
`console` (FR-15). Key idempotency on `envelope.id` (FR-16). `XACK` when
downstream work starts, not when it completes (FR-17). Ingest the
`listing.extracted` payload — items, prices, certainty, provenance — and store the
console-owned projection (FR-18).

*FR-19 – FR-22 — Baselines.* Compute per item type and condition scope from
observed listings (FR-19). Refuse to compute below the minimum sample and claim no
signal (FR-20). Exclude bundles, shop sellers, and excluded condition values
(FR-21). Show the comparables a baseline was computed from, with spread and window
(FR-22).

*FR-23 – FR-26 — Wishlist and alerts.* Wishlist entries exist before any data
does, which is what starts a search (FR-23). Two independent triggers: target
price and below-baseline percentage (FR-24). A listing alerts at most once per
entry however often it is re-observed (FR-25). Record suppressed signals with a
reason so an over-tight rule is findable (FR-26).

*FR-27 – FR-28 — Rejected events.* Every rejected event is written with its
original payload and reason; no code path discards silently (FR-27). Rejections
are re-runnable where the defect is console-side, and marked
upstream-fix-required where it is not (FR-28).

**Non-Functional Requirements**

- **NFR-1 Idempotency key.** Consumers key on `envelope.id`. Keying on
  `payload.postId` collapses every edit into the first event — one post emits
  `post.stored` once and `post.edited` up to five times.
- **NFR-2 Ack discipline.** `XACK` on work started. Acking on completion turns a
  slow consumer into stream backpressure.
- **NFR-3 Money.** VND minor units as `BigInt` end to end. Đồng overflows a
  32-bit `Int` at roughly 2.1 billion.
- **NFR-4 Null is unknown.** `isShopSeller` null means unknown, never "not a
  shop". An unmapped item type or condition stores null plus the raw string; no
  fuzzy match, because merging two products into one baseline is worse than
  leaving one row unresolved.
- **NFR-5 Publish is deliberate and reviewable.** Configuration changes stage,
  diff, and publish as an explicit action recording what changed. A published
  skill changes live extraction against real accounts on the crawler's next poll;
  the crawler recorded this as ungated and left the gate to this side.
- **NFR-6 Referenced versions are immutable.** Any vocabulary, prompt extension,
  or skill version referenced by a stored extraction can never be rewritten, or
  stored provenance becomes a lie.
- **NFR-7 Availability shapes the crawler.** Extraction cannot start without one
  successful configuration fetch. Console downtime defers extraction; it never
  blocks crawling.
- **NFR-8 Single user, Tailscale-only.** No public exposure, no multi-tenancy, no
  RBAC, no auth beyond the crawler's bearer token.
- **NFR-9 Cost ceiling.** Roughly $5–8/month total. The console spends nothing on
  models itself; extraction cost is the crawler's, bounded by its daily ceiling.

**Scale & Complexity**

- Primary domain: backend API + event consumer + operator web UI
- Complexity level: medium-high
- Estimated architectural components: 6–8 modules

Volume is trivial — roughly 50 posts/day, about 1,300 listings in a 21-day window,
one user. The complexity is elsewhere: **this repository owns both sides of a live
contract.** It consumes a stream and publishes instructions an upstream LLM
executes against real Facebook accounts. A wrong vocabulary version or a careless
skill edit does not produce a bad page render; it produces bad extraction on every
post from every channel until someone notices.

### Technical Constraints & Dependencies

- **Event contract v2 is fixed upstream.** The envelope carries `id`, `version`,
  `channel`, `code`, `timestamp`, `source`, `actor`, `payload`. `refId` is omitted
  when absent rather than serialized as `null`; consumers must not assume the key
  is present.
- **`event_outbox` uses snake_case columns; every other crawler table is
  camelCase.** Raw SQL against the crawler database must respect the split.
- **The console has no access to the crawler's Postgres.** The crawler's spec
  gives this as the reason `listing.extracted` carries content at all. All listing
  data arrives by event.
- **Four version lines, three owned here.** Vocabulary, prompt extension, and
  per-skill versions belong to the console. `promptTemplateVersion` belongs to the
  crawler and is emitted on every `listing.extracted`; this repository currently
  has nowhere to store it, which loses cohort selection across crawler prompt
  changes.
- **Stack is inherited:** NestJS 11 on Bun, TypeORM + Postgres, Mongoose +
  MongoDB, Redis, pino, Jest. Kafka is wired by the template and disabled for v1.
  Temporal is absent and no longer has a justification.
- **`components/dashboard/` is empty.** The Next.js application does not exist.
- **Demo modules** `blog`, `comment`, and `audit-log` are the convention reference
  and are deleted when real modules land.

### Cross-Cutting Concerns Identified

1. **Contract versioning and provenance.** Every published artifact is versioned;
   every ingested listing carries the versions it was extracted under; a baseline
   must be able to name what produced its rows and flag a comparable set that
   spans vocabulary versions.
2. **Idempotency and replay.** Events arrive more than once by design — a backfill
   re-emits `listing.extracted` for every post in the cohort. Dedupe on
   `envelope.id`; a repeat is a new observation of a known listing.
3. **Immutability boundaries.** Published configuration versions, ingested
   observations, and fired alerts are append-only. Editing history to fix a
   present problem destroys the audit trail the design rests on.
4. **Honest absence.** Null means unknown, unmapped keeps its raw string, no
   baseline is computed below the minimum sample, and suppressed signals record a
   reason. The mockups make this visual: void black for nothing observed, dashed
   borders for thin data.
5. **Publish safety.** Staging, diffing, validation, and an explicit publish step,
   because publishing reaches outside this system.
6. **Operator legibility.** A dead channel and a healthy one must not wear the
   same card, and a stalled extraction queue must not look like a quiet market.

### Carried forward for a scope decision

The PRD's **force-tag mechanism, Telegram bot, and 5-alerts/day cap** appear
nowhere in the mockups, which are web-first. They are excluded from the derived
FRs above rather than silently assumed to survive.

## Starter Template Evaluation

### Primary Technology Domain

Two surfaces at different stages: a **backend** API and event consumer whose
starter is already installed, and an **operator dashboard** whose directory
(`components/dashboard/`) is empty.

### Existing technical preferences

Verified in `components/api-server/package.json`, not taken from documentation:

| Decision | Evidence |
|---|---|
| NestJS 11 | `@nestjs/core@^11.0.12`, `@nestjs/cqrs@^11.0.2` |
| Bun | `bun.lock` present, no `package-lock.json` |
| TypeORM + Postgres | `typeorm@^0.3.17`, `pg@^8.11.3` |
| Mongoose + MongoDB | `mongoose@^7.6.8` |
| Redis | `redis@^5.10.0`, `@nestjs-redis/kit@^0.13.1` |
| KafkaJS | `kafkajs@^2.2.4` — wired, disabled for v1 |
| Jest 29 | `jest@^29.7.0`, `ts-jest@^29.1.1` |

Platform: self-hosted Proxmox, Docker Compose, Tailscale-only. Integration
targets: the crawler's Redis stream inbound, its configuration poller outbound.

### Starter Options Considered

**Backend — no alternatives evaluated.** `nestjs-bun-crud-template` v1.0.0 is
installed and committed, and it carries the conventions the entire
`.knowledge-base/` documents: Symbol DI tokens, use-case return types, error-code
ranges, `HttpApiResponse` wrapping, and the `blog` / `comment` / `audit-log`
reference modules. Replacing it would discard every standard in this repository.
Evaluating alternatives would be theatre.

**Dashboard — Next.js.** The stack was specified in `intend.md` and the mockups
are already written as static pages against it.

### Selected Starter: nestjs-bun-crud-template (backend, retained)

**Rationale.** Already installed, already the source of every documented
convention, and it provides what this architecture needs: NestJS CQRS EventBus
for domain events without Kafka, a Redis client for the stream consumer, TypeORM
with Postgres for console-owned data, config validation, pino logging, and Jest
with `@golevelup/ts-jest`.

**Two template inclusions are removed rather than inherited:**

- **KafkaJS** stays disabled. The EventBus covers in-process domain events and the
  crawler contract is Redis Streams.
- **Mongoose and MongoDB are dropped.** MongoDB existed to serve
  `domain-model.md`, whose Layer 1 and Layer 2 collections are superseded — Layer
  1 by the crawler's Postgres, Layer 2 by its `Extraction` / `ExtractedItem`
  tables. Everything the console owns is relational and version-constrained:
  immutable published versions, foreign keys to item types, dedupe on
  `envelope.id`. Running a second database for a single-user system with no
  remaining document-shaped data is cost without a return.

### Selected Starter: Next.js 16.3.0 (dashboard, to create)

**Version verified** against `nextjs.org/docs` on 2026-08-12: stable 16.3.0,
Turbopack is the default bundler, `next build` no longer runs the linter,
minimum Node 20.9.

**Initialization Command:**

```bash
cd components
bun create next-app@latest dashboard --yes
```

**Architectural Decisions Provided by Starter:**

**Language & Runtime:** TypeScript strict, React 19, Node 20.9 minimum, Bun as
package manager to match the backend.

**Styling Solution:** Tailwind CSS 4 for layout, spacing, and responsive
behaviour. **The mockups' design system is preserved as a global stylesheet
rather than translated.** Its CSS custom properties, `color-mix(in oklab, …)`
palette, frosted-glass panels, and the blur "data field" bands whose width encodes
sample size are not expressible as utility classes without either losing the
visual language or burying it in arbitrary-value syntax. Tailwind handles
structure; the stylesheet owns the look. Both are imported once in the root
layout.

**Build Tooling:** Turbopack, the default from 16.

**Testing Framework:** Not provided by the starter. Deferred to the testing
decision rather than assumed.

**Code Organization:** App Router with file-system routing, server components by
default, import alias `@/*`.

**Development Experience:** `next dev` on Turbopack, ESLint 9 flat config run as a
script, and `AGENTS.md` plus a `CLAUDE.md` pointing at the version-matched docs
bundled inside `node_modules/next/dist/docs/`.

**Note:** Project initialization using this command should be the first
implementation story for the dashboard.

## Core Architectural Decisions

### Decision Priority Analysis

**Critical (block implementation):** stream consumer mechanism · contract package
and validation · console data schema · skill storage · baseline and retail
computation model.

**Important (shape the architecture):** publish-gate mechanics · retail
acquisition · alert evaluation timing · dashboard data access.

**Deferred (post-MVP):** Telegram delivery, force-tag, and the 5-alerts/day cap,
all excluded from the derived FRs pending a scope decision · channels beyond
`facebook_group` · `promptTemplateVersion` cohort queries, once a column exists to
store it.

### Data Architecture

**Postgres only, TypeORM.** Mongoose and MongoDB are removed. Every piece of
console-owned data is relational and version-constrained.

Tables the console owns:

| Group | Tables |
|---|---|
| Vocabulary | `item_types`, `condition_values`, `attributes`, `value_bounds`, `vocabulary_versions` |
| Skills | `skills`, `skill_versions`, `skill_files` |
| Prompt | `prompt_extensions` |
| Channels | `channels` |
| Ingested | `listings`, `listing_items`, `observations` |
| Valuation | `baselines`, `retail_prices` |
| Operator | `wishlist_entries`, `alerts`, `suppressions` |
| Integrity | `processed_events`, `dead_letters` |

`listings` and `listing_items` are a **projection of upstream extraction**, not a
re-extraction. The names are reused from `domain-model.md`; the content and the
ownership are not.

**Money** is `bigint` VND minor units end to end (NFR-3).

**Idempotency** is a unique constraint on `processed_events.envelope_id` (NFR-1).
The duplicate insert is the dedupe check; no application-level lookup precedes it.

**Migrations** are TypeORM migrations, reversible, per
`.knowledge-base/technical/standards/backend/migrations.md`.

**Caching:** none beyond the published-configuration read path. At this volume
Postgres is the cache.

### Skill Storage

**Everything in Postgres.** Skills are text files, so a filesystem tree or a blob
store would add an artifact to back up separately for no gain. `skill_versions`
holds the version, `contentHash`, and published-at; `skill_files` holds one row per
file with its relative path and text content.

The `tar.gz` served at `GET /api/skills/:slug/:version` is **assembled on demand**
from those rows. `contentHash` is computed at publish time over the sorted
`(path, digest)` tree, so it stays stable regardless of tar byte ordering — which
is precisely why the crawler hashes the extracted tree rather than the archive
bytes.

### Authentication & Security

**Crawler-facing:** a shared bearer token (FR-3), compared in constant time,
guarding `/api/crawler-config/*` and `/api/skills/*` only.

**Operator-facing:** none. Tailscale is the perimeter (NFR-8). No login, no RBAC.

**Publish safety (NFR-5):** configuration changes stage, diff, and publish as an
explicit action. A publish writes an immutable version row, and nothing may mutate
a version that a stored extraction references (NFR-6). This is the gate the
crawler's design recorded as an accepted risk and left to this side.

**Skill validation before publish (FR-13):** reject frontmatter missing
`description`, and reject instructions that direct the model to guess — the
`seller-shop-signals` case the mockup shows as un-publishable.

**Retail lookup egress:** the daily retail job sends item-type names outward and
reads back web content. Fetched content is data, never instruction — the same rule
the crawler applies to its `WebFetch` results.

### API & Communication Patterns

**Shared contract package.** `packages/contracts` with **zod** as the single
definition of the configuration payload and the event envelope. The crawler's
configuration-ingress plan already names this package on the console side. Both
repositories validate against the same schema, so FR-4's exact-field-name
requirement is enforced at build time rather than discovered in production.

This puts zod alongside class-validator, and the split is drawn by boundary rather
than by preference: **zod at the crawler contract**, **class-validator with
`ErrorCode` context for operator-facing DTOs** per
`.knowledge-base/technical/standards/backend/validation.md`. Two libraries with one
rule each is clearer than one library used two ways.

**REST**, plural nouns, `HttpApiResponse.success()` wrapping, controllers holding
zero logic.

**Error codes** are `-400xxx` in 20-code blocks. Provisional allocation:
`config-publishing` 061–100, `vocabulary` 101–140, `ingest` 141–180, `alerting`
181–220, `valuation` 221–260.

**Stream consumption is a NestJS custom transport strategy.** Verified against the
published interface: `CustomTransportStrategy` requires only `listen(callback)`
and `close()`, with an optional `transportId`; a strategy extends `Server` to reach
the handler registry. Nothing in the interface imposes an ack model.

That last point is load-bearing. The strategy runs `XREADGROUP` as consumer group
`console`, pending entries first, and **`XACK`s at dispatch, before the handler
completes** (NFR-2). Acking on handler completion is the default instinct and would
turn a slow consumer into stream backpressure, so it is asserted in a spec rather
than left to convention. Handlers are ordinary `@EventPattern('listing.extracted')`
methods.

### Valuation & Retail

Two numbers, two cadences, deliberately separate.

**Secondhand baseline — recomputed on ingest.** A `listing.extracted` event
updates the affected item-type and condition baseline. Recomputation is cheap at
roughly 50 posts per day, and an alert then reads a stored number instead of
recomputing one. The baseline refuses to compute below the minimum sample and
claims no signal (FR-20), and excludes bundles, shop sellers, and excluded
condition values (FR-21).

**Retail price — LLM-assisted lookup, once daily.** A scheduled job resolves the
current retail price for tracked item types and caches the price, the source URL,
and the fetched-at date. This is what the mockups render as
`Retail 4.290.000₫ · 31 Jul`, and what the assistant mockup calls as
`get_retail_price`. Daily is generous for a number that rarely moves.

**Retail never feeds a baseline.** It is context for a cold-start entry with no
secondhand comparables — the `Galaxy Buds 4` case in the wishlist mockup, where a
target is set, the baseline reads `no data`, and retail sits beside it.

**Alerts evaluate on ingest** against the current stored baseline, so a deal
appearing at 09:00 does not wait for a scheduled pass.

### Frontend Architecture

**Next.js 16.3 App Router**, server components by default. Data is fetched
server-side from the NestJS API. No client state library: this is a read-mostly
operator console, and its interactive surfaces — staging, publishing, wishlist
CRUD — are form posts and server actions.

**Styling:** Tailwind for layout and spacing; the mockups' custom properties and
component classes as a global design-system stylesheet.

**Testing:** not provided by the starter; deferred to the testing decision.

### Infrastructure & Deployment

**Proxmox with Docker Compose**, Tailscale-only. Services: NestJS API, Next.js
dashboard, Postgres, Redis.

Removed from the template's assumptions: **no Temporal** (the crawler owns burner
lifecycle), **no Kafka** (EventBus in-process, Redis Streams across the boundary),
**no MongoDB**.

**Redis is shared with the crawler**, which is a coupling worth naming: the console
reads a stream the crawler's Redis owns. If that Redis is down, console ingest
stops while the crawler keeps crawling and buffering in its outbox.

**Logging:** pino, per the logging standard — critical events, external failures,
publish actions, and ingest rejections.

**Monitoring:** the operations mockup is the specification — channel health,
ingest volume, extraction-confidence trend, pipeline drop-off, dead-letter count.

### Decision Impact Analysis

**Implementation sequence:**

1. `packages/contracts` — every other component references it
2. Console schema and migrations; delete the demo modules and the Mongoose wiring
3. Vocabulary and skill authoring with publish and version immutability
4. Crawler-facing endpoints — unblocks the crawler, which waits on them today
5. Stream transport strategy, ingest handlers, dead letter
6. Baselines on ingest; retail daily job
7. Wishlist, alert evaluation, suppression
8. Dashboard

**Cross-component dependencies:** the contracts package constrains both the
publish endpoints and the ingest handlers · version immutability constrains every
publish path · `envelope.id` dedupe constrains ingest and backfill replay · the
ack-on-dispatch rule lives in the transport strategy and nowhere else · retail and
baseline share a display surface but never share a computation.

## Implementation Patterns & Consistency Rules

### Pattern Categories Defined

**11 conflict points identified.** Most naming and structural convention is
already fixed by `.knowledge-base/technical/standards/` and demonstrated in
`src/modules/blog/`. This section records only what those do not cover, plus the
places where this system's two-sided contract sets a trap that a
standards-following agent would still walk into.

### The highest-risk conflict: two meanings of `id`

The template's `DomainEvent` and the crawler's contract v2 envelope share field
names and carry opposite meanings.

`src/modules/blog/events/blog-created.event.ts:33-39` — the internal shape:

```ts
public get code(): string {
  return 'ORG01001';
}

public key(): string {
  return this.id;      // id is the aggregate id
}
```

Contract v2 — the external shape: `id` is a **UUID unique per event**, `code` is a
dotted name (`listing.extracted`), and the aggregate id lives in
`payload.postId`. The crawler made that change deliberately, because a consumer
keying idempotency on `id` under the old shape silently drops every `post.edited`
after the first.

**Rule: these are two different types and never the same class.**

| | Internal | External |
|---|---|---|
| Type | `DomainEvent` from `src/shared/common/models/seedwork/` | `CrawlerEventEnvelope` from `packages/contracts` |
| `id` | Aggregate id | UUID, unique per event |
| `code` | `'ORG01001'` | `'listing.extracted'` |
| Published via | `this.eventBus.publish(...)` | Never published by us — read-only |
| Lives in | `src/modules/*/events/` | `packages/contracts/src/events/` |

No agent may extend `DomainEvent` to model a crawler event, and none may publish a
`CrawlerEventEnvelope` to the EventBus. Ingest converts external to internal at
the boundary and nowhere else.

### Naming Patterns

**Database.** snake_case tables and columns, plural table names (`item_types`,
`skill_versions`). Foreign keys are `<singular>_id`. Indexes are
`idx_<table>_<columns>`; unique constraints are `uq_<table>_<columns>`.
`uq_processed_events_envelope_id` is the one carrying NFR-1.

**API.** REST, plural nouns, kebab-case paths, in two families with different
rules:

- **Crawler-facing** — `/api/crawler-config/:channelSlug`,
  `/api/skills/:slug/:version`. **Frozen.** These paths and their payload field
  names are the contract; a renamed field resolves to nothing on the crawler side
  (FR-4). Changing one requires a contract version, not an edit.
- **Operator-facing** — `/api/item-types`, `/api/wishlist-entries`,
  `/api/baselines`. Ordinary REST, free to evolve.

**JSON field naming is camelCase in both directions.** The crawler emits and
expects camelCase (`priceMinorUnits`, `vocabularyVersion`, `contentHash`), so the
API matches it rather than translating. TypeORM maps camelCase properties onto
snake_case columns; the translation happens at the ORM, never at the wire.

**Code.** `*.usecase.ts`, `*.controller.ts`, `*.presenter.ts`, `*.request.ts`,
`*.response.ts`, `*.event.ts`, `*.repository.interface.ts`,
`*.repository.impl.ts`. DI tokens are Symbols in `SCREAMING_SNAKE_CASE`, declared
beside their interface, as in
`src/shared/domain/repositories/blog.repository.interface.ts:3`.

### Structure Patterns

Modules follow `src/modules/blog/` exactly: `usecases/` with an `index.ts` barrel,
`models/{requests,responses,presenters}/`, `events/`, one controller, one module
file. Specs sit beside their subject as `*.spec.ts`.

`packages/contracts` is new and sits outside that pattern: zod schemas plus
inferred types, no NestJS, no imports from `src/`. It must stay importable by a
repository that is not this one.

### Format Patterns

**Responses.** `HttpApiResponse.success(presenter)` for operator endpoints.
**Crawler endpoints return the raw contract shape** with no wrapper, because the
crawler's zod schema parses the body directly.

**Dates.** ISO 8601 strings in JSON, `Date` in TypeORM. Never epoch numbers.

**Money.** `bigint` in the database, `BigInt` in TypeScript, **JSON number at the
wire**. The crawler's spec asserts that a full envelope survives
`JSON.stringify`; a `BigInt` reaching `JSON.stringify` throws, and that failure
has already happened once upstream with outbox ids.

**Null means unknown.** `isShopSeller: null` is unknown, never false (NFR-4). An
unmapped `itemTypeSlug` is null with `itemTypeRaw` preserved. No agent may
substitute a default, a fuzzy match, or a nearest neighbour.

**Absent keys.** `refId` is omitted when absent rather than serialized as `null`.
Readers use optional access, never `payload.refId === null`.

### Communication Patterns

**Internal events** are named `<aggregate>.<past-tense>` — `vocabulary.published`,
`skill.published`, `baseline.recomputed` — and published with
`this.eventBus.publish(...)`. No Kafka relay in v1.

**External consumption** uses `@EventPattern('listing.extracted')` handlers on the
custom transport strategy. Handlers receive parsed, validated payloads; parsing
happens in the strategy, never in a handler.

**Ack discipline, stated once and asserted in a spec.** `XACK` fires at dispatch,
before the handler completes — not after. A spec asserts the ack precedes handler
resolution, because every instinct and most examples do the opposite, and acking
late converts a slow handler into stream backpressure (NFR-2).

**Idempotency.** Insert into `processed_events` first, keyed on `envelope.id`. A
unique-constraint violation means already processed: skip, ack, done. Never key on
`payload.postId` (NFR-1).

### Process Patterns

**Errors.** No try-catch purely for logging; let errors bubble. Not-found throws
`ValidateException(ErrorCode.X, message)`, as in
`src/modules/blog/usecases/get-blog.usecase.ts:17`. Validation attaches its code
through `context` with the key `code`, not `errorCode`.

**Ingest failure is a row, never a discard.** Any event failing parsing,
validation, or handling writes a `dead_letters` row carrying the original payload
and the reason (FR-27). No code path drops an event silently, because a broken
channel must not look like a quiet one.

**Retries.** The transport strategy does not retry. A failed handler dead-letters,
and a dead letter is re-runnable where the defect is ours (FR-28).

**Publish is transactional.** The version row, the content rows, and the content
hash commit together. A partially published version the crawler could fetch is
worse than a failed publish.

**Loading states (dashboard).** Server components render resolved data;
`loading.tsx` per route segment for streaming, `error.tsx` per segment. No
client-side spinner state and no global loading store.

### Enforcement Guidelines

**All AI agents MUST:**

- Never extend `DomainEvent` for a crawler event, and never publish a
  `CrawlerEventEnvelope` to the EventBus.
- Key idempotency on `envelope.id`, never on `payload.postId`.
- `XACK` at dispatch, never at handler completion.
- Treat a published vocabulary, prompt-extension, or skill version as immutable
  once written.
- Convert `BigInt` to a JSON number at the wire and nowhere earlier.
- Write a `dead_letters` row for every rejected event.
- Change crawler-facing field names only through `packages/contracts`, never in a
  controller.

**Verification.** Each rule above has a spec that fails when it is broken: an
ack-ordering spec, a duplicate-envelope-id spec, a `JSON.stringify` round-trip
spec over an envelope carrying `BigInt` prices, an immutability spec that attempts
to rewrite a referenced version, and a contract spec asserting the exact field
names the crawler reads.

### Anti-Patterns

- Keying dedupe on `payload.postId` — collapses every edit into the first event.
- Acking after the handler resolves — turns slow work into stream backpressure.
- Mapping an unmapped item type onto its nearest neighbour — merges two products
  into one baseline, and the merge is unrecoverable.
- Reading `isShopSeller: null` as "not a shop" — silently admits shop listings
  into baselines.
- Wrapping a crawler-endpoint response in `HttpApiResponse` — the crawler's zod
  parse fails on the wrapper.
- Editing a published version in place to correct a mistake — every stored
  extraction referencing it starts lying about its provenance.

## Project Structure & Boundaries

### Complete Project Directory Structure

```
facebook-sale-tracking/
├── package.json                          # NEW — workspace root
│                                         #   { "workspaces": ["components/*", "packages/*"] }
├── docker-compose.yml                    # NEW — postgres, redis
├── .env.example
├── .github/workflows/
│   ├── ci.yml
│   └── publish-contracts.yml             # NEW — publishes @super-observation/contracts
├── _data/                                # depreciation curves + abbreviations (currently empty)
│
├── packages/
│   └── contracts/                        # NEW — published to GitHub Packages
│       ├── package.json                  #   name: @super-observation/contracts
│       ├── tsconfig.json
│       └── src/
│           ├── index.ts
│           ├── config/
│           │   ├── crawler-config.schema.ts      # FR-1 payload
│           │   ├── vocabulary.schema.ts          # FR-6..FR-9
│           │   ├── prompt-extension.schema.ts
│           │   └── skill-manifest.schema.ts      # FR-2, FR-14
│           └── events/
│               ├── envelope.schema.ts            # contract v2 envelope
│               ├── listing-extracted.schema.ts   # FR-18
│               ├── post-events.schema.ts         # post.stored / post.edited / comments.added
│               └── event-code.enum.ts
│
├── components/
│   ├── api-server/
│   │   ├── src/
│   │   │   ├── main.ts                   # MODIFY — connect custom transport strategy
│   │   │   ├── app.module.ts             # MODIFY — drop Mongoose + Kafka, add console modules
│   │   │   ├── modules/
│   │   │   │   ├── blog/                 # DELETE — demo
│   │   │   │   ├── comment/              # DELETE — demo
│   │   │   │   ├── audit-log/            # DELETE — demo
│   │   │   │   │
│   │   │   │   ├── vocabulary/           # FR-6..FR-10
│   │   │   │   │   ├── usecases/         #   create/update item type, condition, attribute,
│   │   │   │   │   │                     #   bounds, stage-diff, publish-version
│   │   │   │   │   ├── models/{requests,responses,presenters}/
│   │   │   │   │   ├── events/           #   vocabulary.published
│   │   │   │   │   ├── vocabulary.controller.ts
│   │   │   │   │   └── vocabulary.module.ts
│   │   │   │   │
│   │   │   │   ├── skill-library/        # FR-11..FR-14
│   │   │   │   │   ├── usecases/         #   create/edit skill, validate, publish-version,
│   │   │   │   │   │                     #   build-tarball, compute-content-hash
│   │   │   │   │   ├── validation/       #   pure: frontmatter + guess-instruction rules
│   │   │   │   │   ├── models/…
│   │   │   │   │   ├── events/           #   skill.published
│   │   │   │   │   └── skill-library.module.ts
│   │   │   │   │
│   │   │   │   ├── crawler-gateway/      # FR-1..FR-5 — the endpoints the crawler polls
│   │   │   │   │   ├── usecases/         #   get-crawler-config, get-skill-archive
│   │   │   │   │   ├── guards/bearer-token.guard.ts    # FR-3
│   │   │   │   │   ├── crawler-config.controller.ts
│   │   │   │   │   ├── skills.controller.ts
│   │   │   │   │   └── crawler-gateway.module.ts
│   │   │   │   │
│   │   │   │   ├── ingest/               # FR-15..FR-18, FR-27..FR-28
│   │   │   │   │   ├── transport/
│   │   │   │   │   │   ├── redis-stream.strategy.ts        # NFR-1, NFR-2
│   │   │   │   │   │   └── redis-stream.strategy.spec.ts   # asserts ack-before-handler
│   │   │   │   │   ├── handlers/
│   │   │   │   │   │   ├── listing-extracted.handler.ts
│   │   │   │   │   │   └── post-event.handler.ts
│   │   │   │   │   ├── usecases/         #   ingest-listing, record-dead-letter, replay
│   │   │   │   │   └── ingest.module.ts
│   │   │   │   │
│   │   │   │   ├── valuation/            # FR-19..FR-22
│   │   │   │   │   ├── usecases/         #   recompute-baseline, get-baseline,
│   │   │   │   │   │                     #   list-comparables, refresh-retail-prices
│   │   │   │   │   ├── baseline.calculator.ts    # pure: median, spread, exclusions
│   │   │   │   │   ├── retail/
│   │   │   │   │   │   ├── retail-lookup.service.ts     # LLM-assisted, daily
│   │   │   │   │   │   └── retail-refresh.scheduler.ts
│   │   │   │   │   └── valuation.module.ts
│   │   │   │   │
│   │   │   │   ├── wishlist/             # FR-23..FR-24
│   │   │   │   └── alerting/             # FR-24..FR-26
│   │   │   │       ├── usecases/         #   evaluate-listing, list-alerts, list-suppressions
│   │   │   │       ├── evaluators/       #   target-price, below-baseline
│   │   │   │       └── alerting.module.ts
│   │   │   │
│   │   │   ├── shared/
│   │   │   │   ├── domain/
│   │   │   │   │   ├── entities/         # REPLACE — console entities
│   │   │   │   │   ├── repositories/     # REPLACE — interface + Symbol per entity
│   │   │   │   │   └── apis/             #   ILlmApi for retail lookup
│   │   │   │   ├── typeorm/
│   │   │   │   │   ├── repositories/     #   *.repository.impl.ts
│   │   │   │   │   └── migrations/
│   │   │   │   ├── mongo/                # DELETE
│   │   │   │   ├── kafka/                # dormant — relay disabled, directory retained
│   │   │   │   ├── redis/
│   │   │   │   ├── event/                # KEEP — EventBus + DomainEventsHandler
│   │   │   │   ├── config/
│   │   │   │   ├── logger/
│   │   │   │   └── health/
│   │   │   └── utils/error.code.ts       # MODIFY — console blocks
│   │   └── test/                         # e2e specs
│   │
│   └── dashboard/                        # NEW — bun create next-app
│       ├── package.json
│       ├── next.config.ts
│       ├── tsconfig.json
│       └── src/
│           ├── app/
│           │   ├── layout.tsx            # imports globals.css + console.css
│           │   ├── page.tsx              # → operations
│           │   ├── operations/page.tsx
│           │   ├── crawlers/page.tsx
│           │   ├── items/page.tsx
│           │   ├── wishlist/page.tsx
│           │   ├── alerts/page.tsx
│           │   ├── vocabulary/page.tsx
│           │   ├── skills/[slug]/page.tsx
│           │   ├── extractor/[channel]/page.tsx
│           │   └── dead-letter/page.tsx
│           ├── styles/
│           │   ├── globals.css           # tailwind directives
│           │   └── console.css           # PORTED from mockups — tokens, panels, field bands
│           ├── components/               # extracted from mockups as needed
│           └── lib/api.ts                # server-side fetch against api-server
```

### Architectural Boundaries

**API boundaries — two families, different rules.**

| Family | Paths | Auth | Contract |
|---|---|---|---|
| Crawler-facing | `GET /api/crawler-config/:channelSlug`, `GET /api/skills/:slug/:version` | Bearer token | **Frozen.** Raw shape, no `HttpApiResponse` wrapper |
| Operator-facing | `/api/item-types`, `/api/skills`, `/api/wishlist-entries`, `/api/baselines`, `/api/alerts`, `/api/dead-letters` | None (Tailscale) | Free to evolve, wrapped in `HttpApiResponse.success()` |

**Module boundaries.** `crawler-gateway` is the only module serving the crawler,
and it reads published state without ever writing it. `vocabulary` and
`skill-library` own authoring and publishing, and neither knows the crawler
exists. `ingest` is the only module touching the Redis stream. `valuation` is the
only module computing numbers. That separation keeps a publish bug out of ingest
and an ingest bug out of publishing.

**Data boundaries.** Every module reaches Postgres through a repository interface
in `shared/domain/repositories/`, injected by Symbol. No module queries another
module's tables directly; cross-module reads go through a use case.

**External boundary.** The crawler's Postgres is unreachable by design, so all
listing data arrives as `listing.extracted` payload content.

### Requirements to Structure Mapping

| Requirements | Location |
|---|---|
| FR-1 – FR-5 configuration publishing | `modules/crawler-gateway/`, schemas in `packages/contracts/src/config/` |
| FR-6 – FR-10 vocabulary | `modules/vocabulary/` |
| FR-11 – FR-14 skills | `modules/skill-library/`, tar assembly in its use cases |
| FR-15 – FR-18 event ingest | `modules/ingest/`, envelope in `packages/contracts/src/events/` |
| FR-19 – FR-22 baselines | `modules/valuation/`, pure math in `baseline.calculator.ts` |
| FR-23 – FR-26 wishlist and alerts | `modules/wishlist/`, `modules/alerting/` |
| FR-27 – FR-28 dead letter | `modules/ingest/usecases/`, surfaced at `/dead-letter` |
| Retail price (daily) | `modules/valuation/retail/` |

**Cross-cutting concerns.** NFR-1 dedupe lives in `redis-stream.strategy.ts` plus
`uq_processed_events_envelope_id`. NFR-2 ack discipline lives in
`redis-stream.strategy.ts` and nowhere else. NFR-5 publish gating lives in the
publish use cases of `vocabulary` and `skill-library`. NFR-6 immutability is a
repository-level guard rejecting updates to a referenced version.

### Integration Points

**Internal communication.** EventBus carries `vocabulary.published`,
`skill.published`, and `baseline.recomputed`. Cross-module calls go use case to
use case, never repository to repository.

**External integrations.**

1. **Redis stream inbound** — `crawler.events`, consumer group `console`, read by
   the transport strategy.
2. **HTTP outbound by pull** — the crawler polls `crawler-gateway` every 15
   minutes.
3. **LLM outbound** — the retail lookup, once daily, with fetched content treated
   as data and never as instruction.

**Data flow.**

```
crawler ──listing.extracted──► ingest ──► listings/observations
                                  │
                                  ├──► valuation: recompute baseline
                                  └──► alerting: evaluate wishlist ──► alerts / suppressions

operator ──► vocabulary/skill-library ──publish──► version rows
                                                       │
                                    crawler-gateway ◄──┘ ──poll──► crawler
```

### File Organization Patterns

**Configuration.** `.env` per component, `.env.example` at the root, and a root
`docker-compose.yml` for Postgres and Redis.

**Source.** Modules own a vertical slice; `shared/` holds interfaces and
infrastructure. Pure logic — `baseline.calculator.ts` and the skill `validation/`
rules — performs no I/O, so it tests from fixtures without a database.

**Tests.** `*.spec.ts` beside the subject, Jest `rootDir: src`. E2E specs live
under `test/`, replicate `main.ts`, and run with `--runInBand`.

**Assets.** The mockup CSS is ported to `dashboard/src/styles/console.css`; the
original HTML stays in `_bmad-output/mockups/` as reference.

### Development Workflow Integration

**Development.** `docker compose up -d` for Postgres and Redis, then
`bun run migration:run`, then `bun run start:dev` for the API on :3000 and
`bun dev` for the dashboard on :3001.

**Build.** `packages/contracts` builds first, because both other packages depend
on its types. `publish-contracts.yml` publishes to GitHub Packages on a version
tag, and the crawler installs it as an ordinary dependency.

**Deployment.** Docker Compose on Proxmox — api-server, dashboard, Postgres, and
Redis, reachable over Tailscale only. Redis is shared with the crawler.

## Architecture Validation Results

### Coherence Validation

**Decision compatibility.** Verified against installed artifacts rather than
assumed. NestJS 11, Bun, TypeORM, Postgres, and Redis already run together in the
template (`components/api-server/package.json` inspected).
`CustomTransportStrategy` requires only `listen()` and `close()` — confirmed from
the published interface — so the ack-on-dispatch rule is implementable without
fighting the framework. Next.js 16.3.0 confirmed stable from the live
documentation.

No contradictions found. Two decisions looked contradictory and resolve cleanly:
zod alongside class-validator, split by boundary rather than preference; and
Tailwind alongside bespoke CSS, split by concern — layout versus design system.

**Pattern consistency.** camelCase JSON in both directions matches what the
crawler emits and expects, and snake_case columns stay TypeORM's mapping concern.
The `DomainEvent` versus `CrawlerEventEnvelope` separation is consistent with the
module boundary that only `ingest` touches the stream.

**Structure alignment.** Every module in the tree maps to a boundary rule.
`crawler-gateway` reads published state without writing it; `vocabulary` and
`skill-library` write it without knowing the crawler exists.

### Requirements Coverage Validation

**Functional requirements: 28 defined, 27 with a downstream mechanism, 1 gap.**

Checked individually for an implementing location, not merely for membership of a
mapped range.

| Range | Status |
|---|---|
| FR-1 – FR-5 configuration publishing | Covered — `crawler-gateway` plus the contracts package |
| FR-6 – FR-10 vocabulary | Covered — `vocabulary` module, publish immutability |
| FR-11 – FR-14 skills | Covered; FR-12 rests on NFR-6's general immutability rule rather than a skill-specific one |
| FR-15 – FR-18 ingest | Covered — transport strategy, handlers, `processed_events` |
| FR-19 – FR-22 baselines | Covered — `valuation`, `baseline.calculator.ts` |
| FR-23 – FR-24 wishlist | Covered — `wishlist`, `alerting/evaluators/` |
| **FR-25 alert once per entry** | **Gap found during validation — resolved below** |
| FR-26 suppressions | Covered — `suppressions` table, alerts and dead-letter views |
| FR-27 – FR-28 dead letter | Covered — `ingest/usecases/`, re-runnable |

**Numbering defect.** FR-16 and FR-17 duplicate NFR-1 and NFR-2 — the same two
rules carry two identifiers each. Left in place with cross-references rather than
renumbered, because the crawler already cites console FR numbers externally and
shifting them would break those citations further.

**Non-functional requirements: 9 defined, 7 with mechanisms, 2 contextual.**
NFR-1 through NFR-6 and NFR-8 each have a named enforcement point and a spec.
NFR-7 and NFR-9 are context rather than mechanism; NFR-9 appropriately so, NFR-7
with the operational consequence recorded below.

### Implementation Readiness Validation

**Decision completeness.** Every decision needing a version carries one, and each
version was verified from a live source during this workflow rather than recalled:
Next.js 16.3.0 from the documentation, the NestJS interface from package source,
backend dependencies from `package.json`.

**Structure completeness.** The tree names every module, its use cases, and the
file carrying each cross-cutting rule. Entities and migrations are deliberately
left to implementation.

**Pattern completeness.** Seven mandatory rules, each with a named falsifying
spec. The highest-risk trap — the two meanings of `id` — is documented with quoted
source at `blog-created.event.ts:33-39`.

### Gap Analysis Results

**Critical — found and resolved during validation**

1. **FR-25 had no enforcement mechanism.** "A listing alerts at most once per
   entry, however often it is re-observed" was stated but assigned to nothing.
   `listing.extracted` is re-emitted on every edit and on every backfill, so
   without a constraint the same listing alerts repeatedly.
   **Resolution:** a unique constraint
   `uq_alerts_wishlist_entry_listing (wishlist_entry_id, listing_id)`, with the
   insert attempt as the check — the same mechanism `processed_events` uses for
   NFR-1. Alert evaluation catches the violation and writes a suppression with
   reason `already_alerted`, which the alerts mockup already displays.

**Important**

2. **NFR-7 carries an undetectable failure mode.** The crawler cannot start
   extraction without one successful configuration fetch. A console deployment
   that fails to serve `/api/crawler-config/` stalls extraction while crawling
   continues, and the console cannot tell that state from a quiet market — it
   simply receives no `listing.extracted` events. Accepted as an operational
   risk; the operations dashboard's ingest-volume panel is the only signal.
3. **Redis is shared with the crawler.** Console ingest stops when the crawler's
   Redis is down, while the crawler keeps buffering in its outbox. Recorded, not
   resolved: separating them means a second Redis for one consumer.
4. **`promptTemplateVersion` still has no column.** The crawler emits it on every
   `listing.extracted` and the console drops it, losing cohort selection across
   crawler prompt changes. Add the column when `listings` is implemented; the cost
   is one column and the alternative is un-diagnosable extraction drift.

**Nice-to-have**

5. Six crawler contract questions remain open — bundle semantics, gifts,
   per-field certainty, `isShopSeller` null, skills exceeding FR-6, and ungated
   skill edits. NFR-5 answers the last. The rest need a decision before ingest is
   built.
6. The PRD's force-tag, Telegram bot, and alert cap remain unscoped.
7. `fb-scrape-empirical-findings.md` is cited by three planning documents and does
   not exist on disk.

### Validation Issues Addressed

The FR-25 gap is closed by a unique constraint plus a suppression reason. The
FR-16 / FR-17 duplication is documented as intentional aliasing rather than
renumbered. NFR-7 is recorded as an accepted operational risk with the dashboard
as its only signal.

### Architecture Completeness Checklist

**Requirements Analysis**

- [x] Project context thoroughly analyzed
- [x] Scale and complexity assessed
- [x] Technical constraints identified
- [x] Cross-cutting concerns mapped

**Architectural Decisions**

- [x] Critical decisions documented with versions
- [x] Technology stack fully specified
- [x] Integration patterns defined
- [x] Performance considerations addressed

**Implementation Patterns**

- [x] Naming conventions established
- [x] Structure patterns defined
- [x] Communication patterns specified
- [x] Process patterns documented

**Project Structure**

- [x] Complete directory structure defined
- [x] Component boundaries established
- [x] Integration points mapped
- [x] Requirements to structure mapping complete

### Architecture Readiness Assessment

**Overall Status: READY WITH MINOR GAPS**

All 16 checklist items pass and no Critical Gap remains open. The FR-25 hole was
genuine until this step found it, and it is recorded rather than hidden.

**Confidence Level: high** for the crawler-facing contract, which is specified
against a running system and verified from its source. **Medium** for valuation
and alerting, which rest on requirements derived here rather than on a written
PRD.

**Key strengths:** the contract is verified against a real consumer rather than an
imagined one; every mandatory rule has a falsifying spec; the highest-risk trap is
documented with quoted source; the honest-absence rules stay consistent across
schema, API, and interface.

**Areas for future enhancement:** answer the six open crawler contract questions;
decide the force-tag and Telegram scope; reconcile `prd.md` and `domain-model.md`,
both now substantially superseded.

### Implementation Handoff

**AI agent guidelines.** Follow the seven mandatory rules exactly. Never key
dedupe on `payload.postId`. Never ack after handler completion. Never edit a
published version. Treat crawler-facing field names as frozen contract.

**First implementation priority:** `packages/contracts`. Everything else depends
on its types, and publishing it unblocks the crawler, which polls endpoints that
do not exist yet.
