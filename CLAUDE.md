# CLAUDE.md — Sale Radar (Facebook Sale Tracking)

Self-hosted, single-user deal-detection system for Vietnamese Facebook hobbyist-electronics groups. A separate crawler worker reads FB groups on a burner account, an LLM extracts item listings, and Telegram fires an alert when a watched model is listed below fair value.

**This repo is the management side.** Ingestion lives in a separate repository — see §2.1.

## 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them — don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.
- **Any claim about Facebook's markup, field paths, or event payloads MUST be verified against the crawler repo — its parser source, its fixture corpus under `test/fixtures/`, or a live query against its Postgres. Never from memory, and never from the planning documents.** Facebook changes markup without notice, and the planning documents describe a Camoufox GraphQL probe the crawler does not use. A path that "should work" is a guess until a fixture proves it.

## 2. Repo Reality (today)

**Nothing from the PRD is built yet.** The planning documents describe a system that does not exist in code. Read this table before referencing any file.

| Path | State |
|---|---|
| `components/api-server/` | Unmodified upstream template, `nestjs-bun-crud-template` v1.0.0. Package manager is **Bun** (`bun.lock`), not npm. Modules `blog`, `comment`, `audit-log` are **demo code** — read them for patterns, delete them when real modules land. Has its own nested `.git/`. |
| `components/dashboard/` | **Empty directory.** No Next.js app exists. |
| `_data/` | **Empty.** The PRD expects `category_depreciation_curves.yaml` and `abbreviation_expansion.yaml` here. |
| `_bmad-output/` | Planning documents. Untracked by git. |
| `.knowledge-base/` | Coding standards and the Clean Architecture guide. Both index files exist. |

Explicitly **not built**:
- **No Temporal.** Zero occurrences in code or dependencies. A standards doc exists at `.knowledge-base/technical/standards/backend/temporal.md`, but no implementation.
- **Kafka *is* wired** (KafkaJS through Redpanda, from the template) even though the PRD disables it for v1.
- No `ingestion-pipeline`, `catalog`, `valuation`, or `alert-outcome` module.
- No MongoDB collection from `domain-model.md`.

**Rule: before referencing any module, collection, or file from the PRD, verify it exists. Planned is not present.**

## 2.1 The Crawler Worker (external repo — built and running)

Ingestion is **not** in this repo. It lives at `D:\Work\Personal\Sources\facebook-crawler` (git remote `git@github.com:super-observation/fb-crawler.git`, package `facebook-crawler` v1.6.2, proprietary source-available license). This repo is the management side: catalog, valuation, alerting, watchlist, dashboard. The crawler owns the Facebook surface and nothing else.

**Its stack diverges from the PRD — the crawler is authoritative for ingestion, the planning documents are not.** Read the crawler's own `CLAUDE.md` / `AGENTS.md` (identical, 19 KB) before changing anything that touches it.

| PRD says | Crawler actually is |
|---|---|
| Camoufox (Python, Firefox fork) | Playwright driving **real Chrome** with a persistent profile, under Xvfb |
| GraphQL response interception, NDJSON `@defer` merge | HTML fetch + parse of **embedded JSON** in the page, matched structurally by `post_id` |
| MongoDB Layer 1 / Layer 2 | **Postgres 16 + Prisma 6** — `Group`, `Author`, `Post`, `PostMedia`, `Comment`, `RevisitJob`, `CycleMetric`, `RawHtmlArchive`, `event_outbox` |
| Temporal `BurnerSessionWorkflow` | **BullMQ 5 + Redis 7**, concurrency 1, no retries, diurnal `ACTIVE_HOURS` scheduler |
| 5-minute SLA from `first_observed_at` | ~15-minute detection, jittered 5–10 min poll per group, inside the active window only |
| Kafka / NestJS EventBus | **Redis stream `crawler.events`** via a transactional outbox |

Its layout: `src/modules/{parser,browser,crawler,behaviour,relay,vocabulary}`, `src/shared/{domain,prisma,queue,archive,alert,config,logger,events}`. Parsers are pure — HTML in, objects out, current time as a parameter — so the whole Facebook surface is testable from saved HTML. Node 24, npm (not Bun), Jest.

### The integration boundary — `crawler.events`

This is the only contract between the two repos. Everything else in the crawler is its own business.

- Redis stream `crawler.events`, fed by `RelayService.drain()` every 10s from the `event_outbox` Postgres table. `XADD` with `MAXLEN ~ 100000` (`EVENT_STREAM_MAX_LEN`).
- Three codes: `post.stored`, `post.edited`, `comments.added`. A post emits `post.stored` once and `post.edited` up to five times across the revisit ladder (+1h, +6h, +24h, +7d, +30d).
- Entry fields: `code`, `aggregateId`, `outboxId`, `envelope` (JSON). Envelope carries `id` (UUID per event), `version` (currently `2`), `channel` (`facebook_group`). The FB post id lives in `payload.postId`.
- **Payloads carry ids and timestamps only — never post or comment content.** The consumer reads the crawler's Postgres for the actual data.
- **Key idempotency on `envelope.id`, never on `payload.postId`** — keying on the post id collapses every edit into the first event.
- Consume via a consumer group; `XACK` once the downstream work is *started*, not once it completes. Acking on completion turns a slow consumer into stream backpressure.
- `refId` is omitted from the JSON when absent, not serialized as `null`. Do not assume the key is present.
- `event_outbox` uses snake_case columns (`aggregate_id`, `sent_at`, `occurred_at`, `last_error`); every other table is camelCase. Raw SQL must respect the difference.

### Rules when working across the two repos

- **Never edit the crawler from this repo's session without being asked.** It has its own git history, its own release-please pipeline, and its own CI gates.
- **Ingestion questions are answered from the crawler's code and `docs/RUNBOOK.md`**
- Its `docs/superpowers/{plans,specs}/` hold the design documents per feature (crawler, domain events, operations harness, remote access, human behaviour, alert formatting, event contract v2, extraction pipeline, page-load budget).
- **Exit code 20 means Facebook blocked the crawler and it halted deliberately.** Nothing may restart it on that code. This repo must never trigger a restart of the crawler process.

## 3. Target Architecture (PRD v1 — build toward this)

Four bounded contexts in `components/api-server/src/modules/`. Pattern 3 (Module → Command → Use Case) at these four seams only; inside a context use direct `@Injectable` DI.

| Module | Owns | Error codes |
|---|---|---|
| `ingestion-pipeline` | `crawler.events` stream consumer, post-type classifier, structured extraction, VN normalizer, fast-match. **Burner FSM, browser driving, page parsing, and image download moved to the crawler repo** — this module no longer touches Facebook. | -400061 to -400100 |
| `catalog` | `categories`, `models`, `pending_review`, `watchlist`, Option-B cataloging agent, public-DB lookup | -400101 to -400140 |
| `valuation` | Fair value, confidence bands, price-history queries, drift detection, depreciation-curve cold start | -400141 to -400180 |
| `alert-outcome` | Alert generation, force-tag, decision-tree outcome prompts, Telegram bot, comment pagination | -400181 to -400220 |

**Pipeline is two stages, not three.** Capture is upstream of both — the crawler has already stored the post and its media before we see an event.

1. **Fast-extract** — consume `post.stored`, read the post from the crawler's Postgres, classify post type, normalize VN text, match watchlist, check price gap, alert.
2. **Slow-enrich** (conditional) — image OCR or body cleanup, only when stage 1 flags low confidence. Comment pagination is not ours: the crawler already stores the 10 most recent comments and re-fetches them on the revisit ladder.

**Temporal:** the PRD reserved it for `BurnerSessionWorkflow` and `BurnerRotationSaga`. Both are burner-lifecycle concerns and the crawler now owns burner lifecycle with BullMQ. **Nothing in this repo currently justifies Temporal** — do not add it without a workflow that earns it.

Detail lives in `_bmad-output/planning-artifacts/product-brief.distillate.md`. Do not restate it here.

## 4. Project Invariants (NON-NEGOTIABLE)

Each of these cost a brainstorm round or a real trial run to establish. Violating one is a design regression, not a style choice.

**The ingestion invariants below are the crawler's to hold, not this repo's** — the DOM rule, the sort parameter, the read-only limit, the missing fields, and image expiry. They stay here because they explain why ingestion looks the way it does, and because a proposal that contradicts one is wrong on both sides.

- **DOM link-and-attribute scraping is dead.** Across 15 posts harvested in the Camoufox trial, the rendered DOM contained exactly one `/posts/<id>/` URL; the crawler measured the same thing independently — 2 permalink hrefs on a feed holding 7 posts, and zero `data-utime` attributes on a post page. Post data comes from the JSON embedded in the page (crawler) or from the GraphQL response (trial), never from links and attributes. Every field must be tied to its post structurally, by `post_id` inside the payload — reading a field from a positional window attributes it to the wrong post, which was measured repeatedly for content, author, comments, like count, and media.
- **Use `?sorting_setting=CHRONOLOGICAL`, never `_LISTINGS`.** The `_LISTINGS` filter attaches a `sale_post_id` flag to rentals and service requests. It is a URL parameter the server echoes back, not a server-side classifier. The crawler builds this URL in `src/modules/browser/fetch.service.ts` and fetches the feed **without scrolling** — post ids come from the embedded JSON, so the first paint already carries them.
- **Post-type classification is the pipeline's job.** Only about 60% of a "mua bán" group feed is actual sales. Classify with an LLM before extraction; Vietnamese regex markers alone reach roughly 70% accuracy, because `cần` means both "need to sell" and "need to find" depending on context.
- **The crawler is read-almost-only, and fails closed.** Liking a post is its single write, opt-in behind `LIKES_ENABLED` and capped by `MAX_LIKES_PER_DAY`. There is no text-entry primitive in its driver, so it cannot comment, post, share, join, or friend-request. Both Facebook-touching queues run at concurrency 1 with no retries. Do not ask it for a write it does not have.
- **Two fields are honestly missing, not broken.** `commentCount` is always `null` — no signal for it exists in Facebook's markup, and it is excluded from the parse-degradation alert so it cannot mask real breakage. `likeCount` is `null` on posts with zero reactions, because Facebook omits the reaction data rather than reporting zero. Never fill either with a guessed value or treat either as an extraction failure.
- **Download images inline during the scrape pass.** FB CDN URIs are signed and expire within hours. A failed download is permanently lost, not retryable — the crawler records `downloadStatus` per media row for exactly this reason. Downloads run through the browser context so they inherit session cookies and UA fingerprint; a fresh HTTP client is a scraping signal.
- **Two storage layers, one direction.** The crawler owns Layer 1 — verbatim scrape facts, immutable, in its own Postgres (`posts`, `post_media`, `comments`) plus the gzipped raw-HTML archive. This repo reads Layer 1 and writes Layer 2 only (`listings`, `listing_items` — interpretations, mutable). Re-extraction overwrites Layer 2; Layer 1 stays replayable, and the crawler's HTML archive is what makes a parser bug recoverable rather than a data loss.
- **Observations and alerts are immutable.** `gap_at_alert` is frozen against `fair_value_at_alert` and never recomputed. Model drift is handled by the `model_quarantined` event, never by editing history.
- **Post date and observation date are different fields.** FB's post date (`postedAt` on the crawler's `Post`) is not our scrape timestamp (`firstSeenAt`). The M2 SLA measures from the moment we observed the post — we do not control how stale FB serves posts. One chronological pull returned posts dated 2021 through 2026. **Open conflict:** the PRD's M2 target is 5 minutes end-to-end, but the crawler detects a new post within about 15 minutes and only inside `ACTIVE_HOURS`. M2 needs restating against the crawler's cadence before it can be measured; do not quietly assume either number.
- **The burner reads only.** No DM capability is exposed on it. The main account negotiates, on separate devices and separate IPs. Main-account ban is the one catastrophic failure.
- **Burner session never reaches git.** The crawler's Chrome profile directory holds a live logged-in session, and it cannot be recreated without a human at a real display. Secrets in `.env` only, masked in logs, all crawler output sanitized before persisting.
- **No auto-actions toward sellers, ever.** Every outbound message is human-in-the-loop, in v1 and after.
- **Multi-item posts are first-class.** They are 25–30% of the feed. `listings → listing_items` is 1-to-N by design, not bolted on afterward.
- **Scam signals invert in Vietnam.** In-person handover (`gdtt`) is the norm; shipping-only without a deposit is the scam signal. An early brainstorm idea had this backward.
- **Hard caps are load-bearing.** 5 alerts/day, $0.50/day LLM spend, force-tag blocking the next alert until the previous one is tagged. These exist to prevent notification fatigue and runaway cost. Do not relax them to make a test pass.

## 5. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

The v1 plan's deliberate omissions are part of this: **no Kafka (EventBus only, despite the template wiring Kafka), no Temporal at all now that the crawler owns burner lifecycle, no Vector Search, no Chain of Responsibility.** Do not add them "for consistency with the template." Deferred items stay deferred: personalized ranker, local Qwen VLM, browser extension, Marketplace ingestion.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

## 6. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it — don't delete it.

When your changes create orphans:
- Remove imports, variables, and functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: every changed line should trace directly to the user's request.

**Artifacts hold latest state, not history.** Planning documents and source files record what the system *is* — never progress notes, status updates, change logs, or decision narration. History lives in git.

**Comments document code, nothing else.** Comment only to explain a non-obvious *why*. No obvious comments, no design rationale, no spec citations, no provenance. If a decision needs explaining, it belongs in the planning documents.

## 7. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Turn tasks into verifiable goals:
- "Fix the extractor" → "Add the failing post to the fixture corpus, then make it pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

**FB markup breakage loop (crawler repo).** A sustained rise in `incomplete` on the `polled <group>: seen=N new=N incomplete=N` log line means Facebook changed its markup. The archived HTML of those posts is pinned, so the loop is: capture markup with `node scripts/capture-fixtures.js` into `test/fixtures/real/` (gitignored — large, and holds real people's content), add the failing page to the corpus, fix the parser rules until it passes, then re-parse the archive. Routine maintenance, not an incident. Specs that need `test/fixtures/real/` skip themselves when it is absent.

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

## 8. Communication

### Caveman concise

Respond terse like smart caveman. All technical substance stay. Only fluff die.

- Drop: articles (a/an/the), filler (just/really/basically), pleasantries, hedging.
- Fragments OK. Short synonyms. Technical terms exact. Code unchanged.
- Pattern: `[thing] [action] [reason]. [next step].`
- Not: "Sure! I'd be happy to help you with that."
- Yes: "Bug in auth middleware. Fix:"

Switch level: `/caveman lite|full|ultra`. Stop: "stop caveman" or "normal mode".

Auto-clarity: drop caveman for security warnings, irreversible actions, or when the user is confused. Resume after.

Boundaries: code, commits, and PRs are written normally.

### Show real code, not descriptions

**The reader has not read this source.** Assume they can read code fluently but have never opened the file you are discussing.

- When you name code, give `file:line` and quote the line. A bare symbol name costs the reader a lookup.
- Show the real value, before and after. A 5-line trace beats a 5-sentence description.
- Describing code in prose when you could quote it is the mistake.

### Plain English

**Write for a reader fluent in the domain, not a native English speaker.** Difficulty should come from the problem, never from the wording.

- Common word wins: *use* not *leverage*, *start* not *kick off*, *find* not *surface*, *stop* not *halt*, *about* not *regarding*.
- Short sentences, one clause deep. Split rather than join with a semicolon or dash.
- Active voice with a named actor: "the guard skips the check", not "the check is skipped".
- Cut hedges (*arguably*, *somewhat*, *it seems*) and intensifiers (*quite*, *fairly*, *rather*) — length without information.
- **No idioms.** No figurative or colloquial expressions — "cry wolf", "blast radius", "low-hanging fruit", "moving the needle", "boils down to". Say the literal thing: "produces false positives", "scope of the change", "cheapest fix", "reduces to". Idioms cost a reader who does not share them and blur precision that plain terms keep.
- No rare vocabulary, no obscure phrasal verbs, no cultural or military metaphors.
- **Technical content is never simplified.** API names, code, error strings, `file:line`, and standard acronyms (HTTP, JSON, CI) stay verbatim. Simpler English never means a dropped caveat or a vaguer claim.
- A term of art with no plain equivalent: use it, define it once in a short clause.

## 9. Skills and Standards

Before substantive work, read both:
- `.knowledge-base/technical/standards/index.md`
- `.knowledge-base/technical/application-design/index.md`

Then load the skill for the task. You have no memory of prior sessions — reload at every stage, including when re-entering a task for testing, review, or a bug fix.

| Task type | Skill |
|---|---|
| Any TypeScript/NestJS code, review, refactor, or bug fix | `typescript-clean-code` |
| Unit tests, `*.spec.ts` | `typescript-unit-testing` |
| E2E tests, `*.e2e-spec.ts` | `typescript-e2e-testing` |
| New feature or behavior change, before design | `superpowers:brainstorming` |
| Bug, test failure, or odd runtime behavior | `superpowers:systematic-debugging` |
| Claiming work is complete, fixed, or passing | `superpowers:verification-before-completion` |
| Multi-step work from a spec | `superpowers:writing-plans` |

Story files carry the same pre-work as their first task, never marked done, plus a final Quality Checks task.

## 10. Develop

**Implement approved intent with the smallest verifiable change.**

Stack (`components/api-server`): NestJS 11 on Bun, TypeORM + Postgres 16, Mongoose + MongoDB 7, KafkaJS via Redpanda, Redis, pino logging, Jest 29 + `@golevelup/ts-jest`, `mongodb-memory-server`.

The demo modules `blog`, `comment`, and `audit-log` are the reference implementation for every convention below. Read them before writing a new module.

- **DI tokens are Symbols**, declared in the same file as the interface, `SCREAMING_SNAKE_CASE` matching the string argument. From `src/shared/domain/repositories/blog.repository.interface.ts:3`:
  ```ts
  export const BLOG_REPOSITORY = Symbol('BLOG_REPOSITORY');
  ```
  Interfaces are `I`-prefixed (`IBlogRepository`). Inject as `@Inject(BLOG_REPOSITORY) private readonly blogRepository: IBlogRepository`. Never inject by string literal.
- **Imports:** absolute `src/...` for anything outside the current module, relative `./` or `../` for siblings within it. No deep `../../..`. The alias lives in `tsconfig.build.json`, is resolved at build time by `tsc-alias`, and is mapped for Jest in `jest.config.ts:15`.
- **Use cases:** `@Injectable()` class with one `async execute()`. Reads return a Presenter, writes return a Response model, delete returns `void`. Barrel-exported through `usecases/index.ts` as `export const UseCases = [...]`.
- **No try-catch for logging.** Let errors bubble. Not-found throws `ValidateException(ErrorCode.X, message)`.
- **Controllers hold zero logic** — one `execute()` call, one wrap:
  ```ts
  const presenter = await this.getBlogUseCase.execute(id);
  return HttpApiResponse.success(presenter);
  ```
- **Error codes** live in `src/utils/error.code.ts` as a numeric enum, negative, allocated in 20-code blocks per module, named `<MODULE>_<SUBJECT>_<PROBLEM>` (`BLOG_NOT_FOUND = -400001`).
- **Validation attaches the error code through `context`** — the key is `code`, not `errorCode`:
  ```ts
  @IsNotEmpty({ context: { code: ErrorCode.BLOG_TITLE_INVALID, message: 'title is required' } })
  ```
- **Domain events:** extend `DomainEvent`, implement `get code()` and `key()`, publish with `this.eventBus.publish(new BlogCreatedEvent(blog))`. Kafka relay is automatic — `DomainEventsHandler` subscribes to the whole EventBus stream and emits anything that is a `DomainEvent` with a truthy `code`. No per-event registration.
- **File naming:** `*.usecase.ts`, `*.controller.ts`, `*.module.ts`, `*.request.ts`, `*.response.ts`, `*.presenter.ts`, `*.event.ts`, `*.repository.interface.ts`, `*.repository.impl.ts`.
- **Formatting:** Prettier with `singleQuote`, `trailingComma: all`, `printWidth: 150` — long single-line imports are intentional. TypeScript strict plus `noUnusedLocals`, `noImplicitReturns`, `noUncheckedIndexedAccess`. No `any` in committed code; use `unknown` plus narrowing.

### Testing

- **Naming:** `describe('ClassName')` — bare class name, no wrapper. Then `it('should <verb> ... when <condition>')`, for example `it('should throw ValidateException when blog not found')`.
- **The system under test is named `target`.**
- **Mocks are `mockXxx`**, typed `DeepMocked<T>`, created with `createMock<T>()` from `@golevelup/ts-jest`.
- **AAA comments are mandatory:** `// Arrange`, `// Act`, `// Assert` in that order, or `// Act & Assert` for a throwing call.
- **Every testing module chains `.setLogger(new MockLoggerService())`.**
- **Specs live beside their subject** as `*.spec.ts`. Jest `rootDir` is `src`.
- E2E specs live under `test/`, replicate `main.ts`, and run with `--runInBand`.

### Commands

Run from `components/api-server`. This repo uses **Bun, not npm**.

```bash
bun install
docker compose up -d                # Redpanda, Mongo, Redis, Postgres
bun run migration:run
bun run start:dev
bun run lint && bun run format && bun run typecheck
bun test
bun run test:e2e
```

Crawler repo, from `D:\Work\Personal\Sources\facebook-crawler`. That repo uses **npm on Node 24**, not Bun — do not carry Bun commands across.

```bash
docker compose up -d                # Postgres :5433, Redis :6380
npm install
npm run prisma:deploy
npm run check-session               # is the saved Chrome login still live?
npm run build && npm start
npm run status                      # read-only snapshot; touches neither Chrome nor Facebook
npm run typecheck && npm run lint && npm run format:check
```

Its tests need a separate database — the integration specs `TRUNCATE`, so sharing one with a running crawler deletes rows mid-crawl and voids the verification:

```bash
npm run db:test:create && npm run db:test:migrate     # once
TEST_DATABASE_URL=postgres://crawler:crawler@localhost:5433/fbcrawler_test npm test
```

`npm run login` opens a real window for a manual Facebook login. It needs a human at a display; never call it from an agent session.

## 11. Critical Guardrails

### Verification

- Verification must be able to falsify the completion claim.
- Test the exact reported failure mode, not a convenient proxy.
- Inspect the actual artifact: code diff, test output, logs, or persisted rows.
- Treat another agent's "done" report as a hypothesis. Re-run or re-inspect independently.
- State what you verified and what remains unverified.

### Git safety

- Check the current branch before any git write.
- **Never commit, merge, rebase, reset, or push without explicit user approval.** Propose the commit; do not run it.
- Commit messages and pull requests carry no AI attribution and no `Co-Authored-By` trailer.
- Use Conventional Commits.

### Operational safety

- Any change to burner-health detection or the kill switch is high-risk. A bug there keeps scraping into a flag and burns the account. Detection lives in the crawler (`src/modules/browser/blocks.ts`), so treat it as its repo's decision, not this one's.
- A captcha, checkpoint, login wall, or a feed that loads with zero posts is a stop signal, not a transient failure. The crawler halts with **exit code 20** and its supervisor must not restart it. Do not "fix" it into a retry, and never add a restart path from this side.
- The burner account will be lost eventually — plan for 1–2 burns per year. Replacement is a profile delete plus a manual re-login plus group re-joins. Config operation, not a code change.
- Facebook markup changes are routine maintenance, not an incident. The crawler's HTML archive plus the pinned HTML of any incomplete parse is what makes them recoverable.

## 12. Repo Structure

Two repositories, one direction of data flow. The crawler never reads from this side.

```
facebook-sale-tracking/            (this repo — management side)
  components/api-server/           NestJS on Bun. Template code only so far.
  components/dashboard/            empty; Next.js app not created
  _data/                           empty; depreciation curves + abbreviation dictionary go here
  _bmad-output/                    planning documents (untracked)
  .knowledge-base/                 standards + Clean Architecture guide

facebook-crawler/                  (separate repo — ingestion, built and running)
  src/modules/parser/              pure: HTML in, objects out, no I/O, time as a parameter
  src/modules/browser/             Playwright driver + block detection
  src/modules/crawler/             use cases + BullMQ processors
  src/modules/behaviour/           activity window, dwell, budget, like policy, offline gaps
  src/modules/relay/               outbox drain into the Redis stream
  src/shared/                      domain repository interfaces, prisma, queue, archive, alert, config, logger
  prisma/schema.prisma             Layer 1 tables + event_outbox
  docs/RUNBOOK.md                  operations
```

Data path:

```
FB group  ──crawler──►  crawler Postgres (Layer 1)  +  crawler.events (Redis stream)
                                    │                          │
                                    └──── read by ─────────────┴──►  this repo (Layer 2, alerts)
```

## 13. Authoritative References

### Crawler repo — `D:\Work\Personal\Sources\facebook-crawler`

Authoritative for everything about ingestion. Paths below are relative to that repo.

| Document | What it holds |
|---|---|
| `CLAUDE.md` / `AGENTS.md` | The crawler's own working rules. Identical files. Read before touching that repo. |
| `README.md` | What it captures, how the poll and revisit ladder work, stack, layout, deployment, accepted risks. |
| `docs/RUNBOOK.md` | Operations: setup, block recovery, alerts, monitoring, tests, deploy, remote access. **`#domain-events` is the `crawler.events` contract** this repo consumes. |
| `docs/superpowers/specs/` | Per-feature design documents (crawler, domain events, operations harness, remote access, human behaviour, alert formatting, extraction pipeline, page-load budget). |
| `docs/superpowers/plans/` | Implementation plans matching those specs, plus event contract v2 and configuration ingress. |
| `prisma/schema.prisma` | Layer 1 schema: `Group`, `Author`, `Post`, `PostMedia`, `Comment`, `RevisitJob`, `CycleMetric`, `RawHtmlArchive`. |
| `src/modules/parser/post.parser.ts` | Extraction rules, each commented with what broke without it. Read before changing anything about parsing. |
| `src/modules/relay/relay.service.ts` | Outbox drain into the Redis stream. The producing half of the integration contract. |
| `.env.example` | Every knob: `ACTIVE_HOURS`, `LIKES_ENABLED`, `MAX_LIKES_PER_DAY`, `EVENT_STREAM_MAX_LEN`, `OUTBOX_RETENTION_DAYS`, storage directories. |

### This repo

| Document | What it holds |
|---|---|
| `_bmad-output/intend.md` | Verbatim original brief. Frozen source of truth; supersede via a new dated section, never edit. |
| `_bmad-output/planning-artifacts/prd.md` | Product requirements, success criteria, staged gates |
| `_bmad-output/planning-artifacts/product-brief.distillate.md` | Canonical compact input for downstream phases |
| `_bmad-output/planning-artifacts/domain-model.md` | MongoDB collection schemas and the ERD. **Layer 1 (`raw_posts`, `raw_photos`, `raw_comments`, `scrape_runs`, `burners`) is superseded by the crawler's Postgres schema.** Layer 2 and the catalog/alert collections still stand. |
| `_bmad-output/brainstorming/` | 144-idea brainstorm, verification rounds, locked decisions |
| `.knowledge-base/technical/standards/index.md` | Coding standards index |
| `.knowledge-base/technical/application-design/clean-architecture-nestjs.md` | Clean Architecture in NestJS |
| `components/api-server/COLLABORATION.md` | Template collaboration guide. **Stale in two places** — it says the validation context key is `errorCode` (the code uses `code`) and that DI injects `@Inject(IBlogRepository)` (the code injects the Symbol `@Inject(BLOG_REPOSITORY)`). Code wins. |