---
title: Domain Model — Sale Radar (v5)
date: 2026-05-18
status: input to brief v5 + architecture phase
supersedes: watchlist-domain-model.md (deleted)
v5_changes:
  - Split scrape facts from extraction interpretations: raw_posts (immutable) vs listings (LLM-derived, mutable).
  - listing_items (1-to-N from listings) for multi-item posts (~25-30% of feed).
  - raw_photos and raw_comments pinned to raw_posts, not listings.
  - scrape_runs added as Layer 1 back-pointer for raw_posts.scrape_run_id; feeds Burner FSM transitions + M14 dashboard.
  - post_type lives on listings only (interpretation, not scrape fact).
  - Re-extraction overwrites listings + listing_items; raw_posts is the replayable source of truth.
  - Burner FSM lifecycle: joining → pending → approved → active → flagged → burned.
  - original_creation_time (FB) vs first_observed_at (us) distinguished on raw_posts.
---

# Domain Model

## ERD

```plantuml
@startuml sale-radar-domain
!theme plain
hide circle
hide methods
skinparam linetype ortho
skinparam class {
  BackgroundColor White
  ArrowColor #444
  BorderColor #444
}
skinparam padding 4

' ===== Operational entities =====
package "Operational" as Operational {
  entity "burners" as burners {
    * _id : ObjectId
    --
    fb_user_id : string
    state : enum<FSM>
    groups[] : { group_id, join_state }
    last_pseudoblocked_probe_count : number
  }

  entity "groups" as groups {
    * _id : ObjectId
    --
    group_id : number
    slug : string
    display_name : string
    member_count : number
    post_type_distribution : object
  }

  entity "sellers" as sellers {
    * _id : ObjectId
    --
    fb_user_id : string
    display_name : string
    profile_url : string
    outcome_stats : object
  }
}

' ===== Layer 1: scrape facts (immutable) =====
package "Layer 1 — scrape facts (immutable)" as Layer1 #FFFAE6 {
  entity "raw_posts" as raw_posts {
    * _id : ObjectId
    --
    post_id : string
    node_id : string
    # group_id : number
    permalink_url : string
    original_creation_time : Date
    first_observed_at : Date
    last_observed_at : Date
    author.fb_user_id : string
    body_text : string
    title_with_entities : string
    feedback : object
    raw_graphql_path : string
    scrape_run_id : ObjectId
  }

  entity "raw_photos" as raw_photos {
    * _id : ObjectId
    --
    # raw_post_id : ObjectId
    media_id : string
    uri : string
    width, height : number
    local_path : string?
    file_size_bytes : number?
    ocr_text : string?
  }

  entity "raw_comments" as raw_comments {
    * _id : ObjectId
    --
    # raw_post_id : ObjectId
    comment_id : string
    node_id : string
    author.fb_user_id : string
    body_text : string
    created_time : Date
    depth : number
    source : enum
  }

  entity "scrape_runs" as scrape_runs {
    * _id : ObjectId
    --
    # burner_id : ObjectId
    started_at : Date
    finished_at : Date?
    status : enum
    capture_dir : string
    groups[] : { group_id, posts_observed, ... }
    burner_health : object
    errors[] : { stage, message }
    extractor_version : string
  }
}

' ===== Layer 2: extractions (mutable, LLM) =====
package "Layer 2 — extractions (mutable, LLM)" as Layer2 #E8F4FF {
  entity "listings" as listings {
    * _id : ObjectId
    --
    # raw_post_id : ObjectId  «unique»
    # group_id : number
    # seller_id : ObjectId?
    is_anonymous : boolean
    post_type : enum
    post_type_confidence : number
    location_text : string?
    transaction_modes[] : string
    sold_via_fb_signal_at : Date?
    deleted_at : Date?
    extraction_status : enum
    extractor_version : string
  }

  entity "listing_items" as listing_items {
    * _id : ObjectId
    --
    # listing_id : ObjectId
    item_index : number
    # model_id : ObjectId?
    match_confidence : number
    listed_price_vnd : number?
    condition_tier : enum?
    accessories[] : string
    cosmetic_issues[] : string
    raw_text_span : string?
    price_extractor : enum
    extractor_version : string
  }

  entity "listing_observation\n«time-series»" as listing_observation {
    --
    observed_at : Date  «timeField»
    metadata.model_id : ObjectId  «metaField»
    metadata.group_id : number    «metaField»
    # listing_item_id : ObjectId
    listed_price_vnd : number
    condition_tier : enum
    extraction_confidence : number
    extraction_source : enum
    confirmation_deadline : Date?
  }
}

' ===== Catalog =====
package "Catalog (operator + agent)" as Catalog #E8FFE8 {
  entity "categories" as categories {
    * _id : ObjectId
    --
    slug : string
    display_name : string
    parent_category_id : ObjectId?
    status : enum
    quarantined_at : Date?
  }

  entity "models" as models {
    * _id : ObjectId
    --
    slug : string
    display_name : string
    # category_id : ObjectId
    canonical_attributes : object
    variant_axes : object
    aliases[] : string
    public_db_refs : object
    expected_accessories[] : string
    observation_count : number
    quarantined_at : Date?
  }

  entity "watchlist" as watchlist {
    * _id : ObjectId
    --
    # model_id : ObjectId
    mode : enum
    max_pay_vnd : number
    min_condition : enum
    must_have_accessories[] : string
    forbidden_attributes[] : string
    alert_margin_pct : number
    status : enum
  }

  entity "pending_review" as pending_review {
    * _id : ObjectId
    --
    type : enum
    payload : object
    agent_reasoning : string
    agent_confidence : number
    # source_raw_post_id : ObjectId
    resolution : enum?
  }
}

' ===== Alerting / outcomes =====
package "Alerting & Outcomes" as Alerting #FFEDE8 {
  entity "alerts" as alerts {
    * _id : ObjectId
    --
    # listing_item_id : ObjectId
    # model_id : ObjectId
    fired_at : Date
    fair_value_at_alert : number  «frozen»
    gap_at_alert : number  «frozen»
    tagged_at : Date?
    telegram_message_id : string?
  }

  entity "outcomes" as outcomes {
    * _id : ObjectId
    --
    # alert_id : ObjectId
    outcome_enum : enum
    tx_price_vnd : number?
    evidence : object
    logged_at : Date
  }
}

' ===== Relationships =====

' Burners monitor groups (many-to-many denormalized inside burners.groups[])
burners                }o..o{ groups                : monitors

' raw_posts → group + author
raw_posts              }o--||  groups               : in
raw_posts              }o--o|  sellers              : authored_by

' scrape_runs produces raw_posts; runs are owned by a burner
scrape_runs            }o--||  burners              : ran_on
scrape_runs            ||--o{  raw_posts            : produced
scrape_runs            }o..o{  groups               : visited

' raw_posts owns its scrape children
raw_posts              ||--o{  raw_photos           : contains
raw_posts              ||--o{  raw_comments         : contains

' Extraction boundary: 1 raw_post → 1 listing
raw_posts              ||--||  listings             : interpreted_as
listings               }o--||  groups               : in
listings               }o--o|  sellers              : authored_by

' listings → items (1:N for multi-item posts)
listings               ||--o{  listing_items        : extracts

' listing_items → models (LLM match; may be null)
listing_items          }o--o|  models               : matches

' Time-series produced from listing_items, indexed by model
listing_items          ||--o{  listing_observation  : produces
models                 ||--o{  listing_observation  : observed_for

' Catalog tree
categories             ||--o{  models               : groups
models                 ||--o{  watchlist            : watched_by
pending_review         }o--||  raw_posts            : proposed_from
pending_review         }o..o|  models               : about

' Alerts and outcomes
listing_items          ||--o{  alerts               : fires
models                 ||--o{  alerts               : about
alerts                 ||--o|  outcomes             : recorded_as

@enduml
```

**Reading the diagram:** boxes are MongoDB collections. `*` marks the primary key; `#` marks a foreign-key field. The Layer 1 / Layer 2 colour split is the extraction boundary — the Camoufox worker writes Layer 1 only; the LLM worker writes Layer 2 only. Crow's-foot ends: `||` exactly one, `o|` zero-or-one, `}o` zero-or-many, `}|` one-or-many.


## Two-layer principle

**Layer 1 — scrape facts (`raw_posts`, `raw_photos`, `raw_comments`):** verbatim what FB's GraphQL returned. Immutable. If FB schema changes or our LLM hallucinates, the truth is here.

**Layer 2 — extractions (`listings`, `listing_items`):** LLM-driven *interpretation*. Mutable. Re-extraction overwrites in place; the always-replayable source is `raw_posts`. Latest extractor wins.

The boundary matters operationally:
- The Camoufox worker only ever writes Layer 1.
- The LLM/extraction worker only ever reads Layer 1 and writes Layer 2.
- Re-extracting with a better model is just re-running Layer 2 against the same Layer 1 rows.
- Backups, audits, GDPR purges, and schema migrations target Layer 1 first.

## Collections (MongoDB)

### Layer 1 — scrape facts (immutable)

#### `raw_posts`

```yaml
_id: ObjectId

# FB identifiers (per fb-scrape-empirical-findings.md §3)
post_id: string                         # numeric, e.g. "1635671340652527"
node_id: string                         # base64 <group>:VK:<post>
group_id: number                        # FB integer (NOT slug)
permalink_url: string                   # GraphQL wwwURL; signed-param-free

# Time
original_creation_time: Date            # FB's creation_time (epoch). Original post date.
first_observed_at: Date                 # OUR scrape timestamp. Drives M2 SLA.
last_observed_at: Date                  # Updated when same post re-appears in a later scrape.

# Author (denormalized for replay; canonical source is sellers via author.fb_user_id)
author:
  fb_user_id: string                    # stable FB int ID
  name: string
  url: string

# Content (verbatim)
body_text: string                       # comet_sections.content.story.message.text
title_with_entities: string | null      # FB-generated summary; carries "(SOLD)" prefix when seller marked sold

# Feedback (counts only; comments live in raw_comments)
feedback:
  reaction_count: number | null
  comment_count: number | null          # can be null per F64
  share_count: number | null
  top_reactions: [{type: string, count: number}]

# Provenance
raw_graphql_path: string                # path to the .parsed.json file under captures/
scrape_run_id: ObjectId                 # FK to a scrape_runs collection (operational, not in this doc)
schema_version: 1
```

**Indexes:** unique `(group_id, post_id)`; `first_observed_at` (range); `last_observed_at` (TTL candidate for archive policy).

#### `raw_photos`

```yaml
_id: ObjectId
raw_post_id: ObjectId                   # FK → raw_posts

# FB identification
media_id: string                        # FB stable photo ID
uri: string                             # original FB CDN URI (signed, expires ~24-48h)

# Dimensions
width: number
height: number
accessibility_caption: string | null

# Download result
local_path: string | null               # relative to captures/<run>/<group>/images/; null = failed
file_size_bytes: number | null
download_error: string | null           # populated on failure

# Slow-enrich output (set if/when VLM OCR runs)
ocr_text: string | null
ocr_extractor_version: string | null
ocr_completed_at: Date | null

schema_version: 1
```

**Indexes:** unique `(raw_post_id, media_id)`; `raw_post_id`.

#### `raw_comments`

```yaml
_id: ObjectId
raw_post_id: ObjectId                   # FK → raw_posts

# FB identification
comment_id: string                      # FB legacy_fbid
node_id: string                         # FB base64 id

# Author
author:
  fb_user_id: string
  name: string
  url: string

# Content
body_text: string
created_time: Date                      # FB epoch → Date
depth: number                           # 0 = top-level

# Provenance
ingested_at: Date                       # when WE scraped it
source: "curated" | "paginated"         # "curated" = FB's interesting_top_level_comments
                                        # "paginated" = follow-up CommentsListPaginationQuery
schema_version: 1
```

**Indexes:** unique `(raw_post_id, comment_id)`; `raw_post_id, created_time` (sort latest-first).

Why a separate collection (not embedded in `raw_posts`): comments grow independently as new ones arrive and as we paginate; embedded array would force repeated full-document rewrites. Separate collection keeps `raw_posts` writes cheap and bounded.

#### `scrape_runs`

One row per Camoufox poller invocation. Back-pointer for `raw_posts.scrape_run_id` (until this collection existed the FK was dangling). Mirrors the trial's `captures/<run_ts>/summary.json` shape so the same JSON can be inserted verbatim by the production worker.

```yaml
_id: ObjectId
run_id: string                          # e.g. "20260518T035813Z" (matches capture_dir name)

# Provenance
burner_id: ObjectId                     # FK → burners (which burner ran this)
extractor_version: string               # build of the scraper-trial / ingestion-pipeline worker
capture_dir: string                     # absolute or relative path to the per-run capture folder
                                        # (raw GraphQL, screenshots, DOM snapshots, posts.json)

# Time
started_at: Date
finished_at: Date | null                # null while running

# Status
status: "running" | "completed" | "failed" | "aborted"
                                        # running   = in progress (heartbeat updates finished_at=null)
                                        # completed = exited normally
                                        # failed    = uncaught exception / crash
                                        # aborted   = operator stopped OR burner FSM moved
                                        #             to flagged/burned mid-run

# Per-group results (embedded — bounded at v1's 3 groups)
groups:
  [
    {
      group_id: number
      group_slug: string
      started_at: Date
      finished_at: Date | null
      landing_url: string
      scrolls_executed: number
      pagination_queries: number        # how many GroupsCometFeedRegular...PaginationQuery responses
      posts_observed: number            # distinct post_ids harvested from this group in this run
      end_of_feed_seen: boolean         # GroupsCometEndOfFeedQuery fired
      graphql_ops_seen: object          # { op_name: count } — full GraphQL op frequency table
      dom_counts: object | null         # article_role_count, feed_direct_children, feed_non_empty
      blocked: boolean                  # true if redirected to /login/ /checkpoint/ /captcha/
      blocked_reason: string | null
      nav_error: string | null
    }
  ]

# Burner health snapshot (feeds Burner FSM transitions + M14)
burner_health:
  pseudoblocked_probe_count_total: number   # sum of usePseudoBlockedUserInterstitialF3Query
                                            # firings across all groups in this run
  pseudoblocked_probe_count_max_per_group: number
  captcha_seen: boolean
  login_wall_seen: boolean
  flagged_signals: [string]                 # ["pseudoblocked_yellow", "captcha", ...]

# Errors (non-fatal; fatal goes to status=failed + finished_at)
errors:
  [
    {
      stage: "navigation" | "interception" | "extraction" | "image_download" | "other"
      group_id: number | null
      message: string
      occurred_at: Date
    }
  ]

# Output rollup (denormalized; raw_posts is canonical source)
total_posts_observed: number
total_photos_downloaded: number
total_photos_failed: number

schema_version: 1
```

**Indexes:** unique `run_id`; `burner_id, started_at` (latest-run-per-burner queries); `status` (find stale `running` rows on crash recovery); `started_at` (range queries for health dashboards).

**Why this collection earns its keep:**
- **Provenance for every raw_post.** `raw_posts.scrape_run_id` now has somewhere to point. When debugging a bad extraction, you can trace the post back to the run, the burner, the capture dir, and the exact GraphQL response file on disk.
- **Burner FSM input.** `BurnerSessionWorkflow` reads `burner_health.pseudoblocked_probe_count_max_per_group` from the latest N runs to decide whether to transition `approved → active`, `active → flagged`, etc. This is the M14 leading-indicator pipeline.
- **Operational dashboards.** Per-run table on the Next.js dashboard shows: runs/day, posts/run, failed runs, last 24h burner-health.
- **Crash recovery.** A `running` row with `started_at` older than 30min and no heartbeat is a crashed run; reaper marks it `failed` and the worker can safely start fresh.

### Layer 2 — extractions (mutable, LLM-derived)

#### `listings`

```yaml
_id: ObjectId
raw_post_id: ObjectId                   # FK → raw_posts (1:1; unique index)

# Denormalized for query-shape only; canonical source on raw_posts
group_id: number
seller_id: ObjectId | null              # null if is_anonymous
is_anonymous: boolean

# LLM classification (per F51 invalidation of sale_post_id heuristic)
post_type: enum                         # sale | buying_looking_for | give_away | trade |
                                        # service_request | discussion | question | review
post_type_confidence: number            # 0-1

# Status signals
sold_via_fb_signal_at: Date | null      # set when title_with_entities starts with "(SOLD)"
deleted_at: Date | null

# Whole-post context (shared by all items; per "On listings (Recommended)" decision)
location_text: string | null            # raw "HN", "tpHCM", "Quận 11" — parse deferred to v0.5
transaction_modes: [string]             # ["gdtt"], ["ship_cod"], ["ship_toan_quoc"], ["coc_required"]

# Extraction provenance
extraction_status: "fast_only" | "slow_verified" | "failed"
extraction_run_id: ObjectId
extractor_version: string               # e.g. "v1.0-minimax-m2.7"
extraction_started_at: Date
extraction_completed_at: Date | null
extraction_error: string | null

schema_version: 1
```

**Indexes:** unique `raw_post_id`; `post_type, extraction_status` for filtered queries; `extraction_completed_at` for backfill jobs.

**Re-extraction policy:** overwrite in place (latest extractor wins). For debugging extractor regressions, the source of truth is `raw_posts` + the captured GraphQL JSON — re-run the new extractor against those.

#### `listing_items`

One row per item extracted from a listing. Multi-item posts (~25-30% of sale feed) produce multiple rows.

```yaml
_id: ObjectId
listing_id: ObjectId                    # FK → listings
item_index: number                      # 0, 1, 2… within the listing

# Match
model_id: ObjectId | null               # FK → models (null = unmatched)
match_confidence: number                # 0-1
matched_via: "alias" | "agent_proposal" | "manual" | "unmatched"

# Extracted attributes
listed_price_vnd: number | null         # null when not yet extracted or genuinely absent
condition_tier: enum | null             # new | like_new | good | fair | parts
accessories: [string]
cosmetic_issues: [string]

# Provenance
raw_text_span: string | null            # which slice of body_text produced this item
price_extractor: "body" | "title" | "image_ocr" | "comment" | "unknown"
extractor_version: string

schema_version: 1
```

**Indexes:** `listing_id`; `model_id` (FK lookup for `models.observation_count` denormalization); `(model_id, listed_price_vnd)` for price-history queries.

#### `listing_observation` — time-series

Mongo time-series collection. `timeField: observed_at`, `metaField: {model_id, group_id}`.

```yaml
observed_at: Date
metadata:
  model_id: ObjectId
  group_id: number
listing_item_id: ObjectId               # FK → listing_items (distinct from listing_id; multi-item post produces multiple observation rows)
listed_price_vnd: number
condition_tier: enum
extraction_confidence: number
extraction_source: "slow_verified" | "fast_provisional"
confirmation_deadline: Date | null      # set on fast_provisional; TTL purges if not slow-verified by then
```

**Immutability rule (PRD-binding):**
- Observations never updated, never deleted (except TTL on `fast_provisional`).
- `fast_provisional` rows enter with `confirmation_deadline = observed_at + 24h`; TTL job purges if slow-tier doesn't confirm.
- Rejected/merged models trigger `model_quarantined` domain event; future fair-value queries filter `WHERE metadata.model_id NOT IN (quarantined)`. Historical alerts flagged in dashboard but not retroactively re-attributed.

### Catalog (unchanged from v4 in shape; pending_review FK updated)

#### `categories`

```yaml
_id: ObjectId
slug: string                            # "nintendo-switch", "raspberry-pi"
display_name: string                    # "Nintendo Switch family"
parent_category_id: ObjectId | null
created_by: "agent" | "operator"
created_at: Date
status: "active" | "pending_review"
quarantined_at: Date | null
notes: string
```

#### `models`

```yaml
_id: ObjectId
slug: string                            # "nintendo-switch-2", "raspberry-pi-5-16gb"
display_name: string
category_id: ObjectId
canonical_attributes: object            # {brand: "Nintendo", line: "Switch", gen: 2}
variant_axes: object                    # {ram_gb: 16, color: "white"}
aliases: [string]
public_db_refs:
  msrp_vnd: number | null
  msrp_source: string | null
  release_date: Date | null
expected_accessories: [string]
created_by: "agent" | "operator"
created_at: Date
status: "active" | "pending_review"
quarantined_at: Date | null
observation_count: number               # denormalized from listing_observation
last_observed_at: Date
```

#### `watchlist`

```yaml
_id: ObjectId
model_id: ObjectId
mode: "personal" | "resell" | "both"
max_pay_vnd: number
min_condition: enum
must_have_accessories: [string]
forbidden_attributes: [string]
alert_margin_pct: number
scam_floor_pct: number
alert_quota_per_day: number
resell_target_markup_pct: number | null
notes: string
created_at: Date
status: "active" | "paused" | "archived"
```

#### `pending_review`

```yaml
_id: ObjectId
type: "category" | "model" | "model_alias" | "model_variant"
payload: object
agent_reasoning: string
agent_confidence: number
source_raw_post_id: ObjectId            # FK → raw_posts (was source_listing_id in v4)
created_at: Date
resolved_at: Date | null
resolved_by: "operator" | "auto_calibration_tighten"
resolution: "accepted" | "rejected" | "merged_into:<id>" | null
```

### Other collections

#### `sellers`

```yaml
_id: ObjectId
fb_user_id: string                      # stable
display_name: string
profile_url: string
first_seen_at: Date
last_seen_at: Date
listing_count: number                   # denormalized
outcome_stats:
  bought_from_count: number
  scam_count: number
  almost_scam_count: number
notes: string
```

#### `burners` — Lifecycle FSM

```yaml
_id: ObjectId
fb_user_id: string
display_name: string
state: "joining" | "pending" | "approved" | "active" | "flagged" | "burned"
state_changed_at: Date
groups:
  [
    {
      group_id: number
      group_slug: string
      join_state: "not_joined" | "pending_approval" | "approved" | "rejected"
      joined_at: Date | null
      approved_at: Date | null
    }
  ]
last_pseudoblocked_probe_count: number  # M14 signal
flagged_reason: string | null
created_at: Date
notes: string
```

#### `groups`

```yaml
_id: ObjectId
group_id: number
slug: string
display_name: string
member_count: number
status: "monitored" | "paused" | "exclude"
added_at: Date
last_scraped_at: Date
post_type_distribution:                 # rolling 7-day, updated by analytics job
  sale: number
  buying_looking_for: number
  give_away: number
  service_request: number
  discussion: number
  question: number
  trade: number
  review: number
notes: string
```

#### `alerts`

```yaml
_id: ObjectId
listing_item_id: ObjectId               # FK → listing_items (was listing_id in v4 — per-item alerts for multi-item posts)
model_id: ObjectId
fired_at: Date
fair_value_at_alert: number             # frozen (immutability rule)
gap_at_alert: number                    # frozen
tagged_at: Date | null
telegram_message_id: string | null
schema_version: 1
```

#### `outcomes`

```yaml
_id: ObjectId
alert_id: ObjectId
outcome_enum: "BOUGHT" | "ATTEMPTED_CONTACT" | "LOST_TO_OTHER_BUYER" |
              "SCAM" | "ALMOST_SCAM" | "NOT_MY_SEGMENT" | "PASSED"
tx_price_vnd: number | null             # required when outcome = BOUGHT
evidence: object                        # outcome-specific structure (see brief decision-tree)
logged_at: Date
```

## Operational notes

### Re-extraction workflow

1. Bump `extractor_version` constant.
2. Backfill job iterates `raw_posts` where `listings.extractor_version != current` (or no listing exists).
3. For each: read `raw_posts` row → run LLM extraction → upsert `listings` (replacing prior row) → delete-and-replace `listing_items` for that `listing_id`.
4. **Do NOT touch** `listing_observation` rows from prior runs. They are time-stamped facts. Drift is handled via the `model_quarantined` event, not retro-edits.

### Multi-item post handling

A single `raw_posts` row produces:
- 1 `listings` row (post-level metadata + LLM classification)
- N `listing_items` rows (one per extracted item)
- N alerts maximum (only items matching the watchlist with price gap fire)
- N `listing_observation` rows (one per item that gets `slow_verified`)

This 1-to-N is the change that makes multi-item posts first-class — not bolted on.

### Scrape-run lifecycle

1. **Start.** `ingestion-pipeline` worker inserts `scrape_runs` row with `status=running`, `started_at=now`, `run_id=<UTC ts>`, `burner_id`, `capture_dir`. Heartbeat: every 30s the worker updates `finished_at=null` (no-op write) so reaper can distinguish in-progress from crashed.
2. **Per-group capture.** Worker appends an entry to `groups[]` with `started_at` then mutates it with `posts_observed`, `pagination_queries`, `graphql_ops_seen`, etc. as the scroll loop progresses. `raw_posts` inserts carry `scrape_run_id` pointing to this row.
3. **End.** Worker sets `finished_at=now`, `status=completed` (or `failed`/`aborted`), rolls up `total_posts_observed`, `total_photos_downloaded`.
4. **Reaper.** Daily job finds `status=running` rows with `started_at < now - 30min` and no recent heartbeat → marks `status=failed` with `errors.push({stage: "heartbeat_timeout"})`. Next worker launch sees no live run for its burner and starts cleanly.
5. **Burner FSM input.** `BurnerSessionWorkflow` watches the last N completed runs' `burner_health.pseudoblocked_probe_count_max_per_group` and triggers state transitions (M14 thresholds).

### Schema versioning

Every collection carries `schema_version`. Mongo migrations live in `src/shared/mongo/migrations/`. Breaking changes bump major version and run online migration jobs against the canonical Layer 1 only; Layer 2 is re-derived.

## Adding to the watchlist — operator UX flow

(Unchanged from v4 — see `product-brief.md` §Watchlist `/watch` flow.)
