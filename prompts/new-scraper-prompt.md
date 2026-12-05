# Prompt: Implement a new JSON-API-based scraper

Paste the block below into Claude Code (run from the repo's `backend/` directory) once you have the
inputs ready: the scraper name, a sample list page URL and a sample detail page URL
(required), plus optional list/detail API endpoints (with method and body for non-GET) and notes.
See the **Inputs** section.

---

I want to add a new job scraper to this Django backend, extending
`ApiScraper` (`modules/scraper/base/api_scraper.py`), which itself extends
`BaseScraper` (`modules/scraper/base/base_scraper.py`). Read both files first, then
read a few existing scrapers under `modules/scraper/scrapers/` that extend `ApiScraper`
and use a plain JSON list-endpoint + JSON detail-endpoint — pick whichever fit this API's
shape best (GET vs POST, pagination style). The shared plumbing (pagination, dedup,
exclusion filters, referral status, concurrent detail fetching, job persistence) is
already handled by `BaseScraper.run` and `ApiScraper`'s hook methods and must be
reused as-is, not reimplemented.

## Inputs

Fill these in before pasting. The two page URLs are required; the API items are optional,
since the API endpoints can't always be identified up front.

**Scraper name** (required): `<FILL IN — the company/scraper name>`

**Sample list page URL** (required): `<FILL IN — a careers/search page showing a list of jobs>`

**Sample detail page URL** (required): `<FILL IN — the page of one job from that list>`

**Sample list API endpoint** (optional): `<FILL IN — URL, or leave blank>`
- HTTP method: `<GET | POST | other>` (assume GET if omitted)
- Body / params (only for non-GET requests, or when specific params are needed): `<FILL IN or leave blank>`

**Sample detail API endpoint** (optional): `<FILL IN — URL, or leave blank>`
- HTTP method: `<GET | POST | other>` (assume GET if omitted)
- Body / params: `<FILL IN or leave blank>`

**Notes** (optional): `<FILL IN — auth/headers/cookies, known quirks, filters to apply, anything else worth knowing>`

### How to use the inputs

- Treat the page URLs as the source of truth for what the site looks like. The API
  endpoints, when given, are hints about how to fetch the same data — call them yourself
  first to see the real shape of the data before writing any mapping code, and don't
  guess field names.
- **If an API endpoint is missing**, discover it: load the list/detail page URL (curl first,
  then the throwaway Puppeteer approach below) and inspect the XHR/fetch requests to find
  the real list and detail APIs, including their method, params and body. If both a
  list and a detail API are found, implement the scraper on `ApiScraper` as described
  below. If the site genuinely has no JSON API for one of them (data only in server-rendered HTML),
  stop and report it instead of forcing the `ApiScraper` shape.
- **If an endpoint is non-GET**, use the provided method and body as given: set
  `list_http_method` / `detail_http_method` (and `post_body_format` if the body is
  form-encoded rather than JSON) in the scraper. Keep the body fields constant across
  pages except the paging offset (and date parameter, if used).
- **List/search API**: returns jobs, most likely paginated via a `page` or `start`
  offset parameter. If it also accepts a "posted after"/date filter parameter, use it
  when it genuinely narrows the result set.
- **Job detail API**: takes a job ID and returns the full posting (at minimum, the full
  description).
- Verify that the given sample page URLs and API endpoints actually correspond (the
  detail API for the job shown on the detail page URL returns the same posting).

## Check for an existing shared ATS base class first

This is the first decision to make, before implementing or deciding anything else.
Base scrapers for shared ATS/job-board platforms live in `modules/scraper/base/` —
that folder's contents are dynamic and will keep growing over time, so always
list and read what's actually in there now (and the existing subclasses under
`modules/scraper/scrapers/`) rather than relying on any remembered list of platform
base classes. Check whether one already matches this company's ATS platform — platform
base classes are generally identifiable by a shared host pattern (e.g. a common
careers-site domain suffix), or, for platforms without a shared host, by shared
CSP-header/asset references in the page even though the host itself is fully custom
per tenant. These exist because that platform is a shared vendor product many
companies run their careers site on unmodified, so the list/detail request shape,
pagination, and field mapping are identical (or very close) across tenants — only
host/tenant/site and search-scoping facet IDs differ.

- **If a matching base class exists**: extend that instead of `ApiScraper`. Implement
  only its abstract config properties (following its existing subclasses as the
  reference), and nothing else. All request-building, pagination, and field-mapping
  logic already lives in the base class; do not duplicate or reimplement it
  per-company. If the new tenant's markup/response differs slightly from existing
  subclasses in a way the base class's generic logic doesn't already handle, prefer
  generalizing the base class's hook (verified against every existing subclass'
  live site, not just the new one) over overriding it per-subclass — only fall back
  to a subclass-level override when the difference genuinely can't be generalized.
- **If no base class exists yet, but the platform looks like a shared vendor ATS rather
  than a bespoke in-house build** (you recognize the vendor from the domain, from
  shared CSP-header/asset references the way existing platform base classes were
  identified, or the JSON shape/param naming reads like a templated product rather
  than something custom-built for this one company) — stop before implementing and
  flag it: propose extracting a new shared base class
  (`modules/scraper/base/<platform>_scraper.py`) following the pattern of the
  existing base classes already in that folder (generic request/parsing logic in the
  base, company-only config in the subclass). This keeps the codebase expandable —
  the next company on that same platform then only needs config, not a new scraper.
- **Only write a plain one-off `ApiScraper` subclass** (no new base class) when the
  site's API is genuinely specific to that one company — a custom in-house careers
  backend, not a shared ATS vendor product.

## Requirements

- **Extend `ApiScraper`** (or the matching platform base class per the check above),
  following the structure of the existing `ApiScraper` subclasses: implement the
  `name`, `page_size`, `list_url`, `detail_url` properties, and the `build_list_params`,
  `parse_list_items`, `map_item_to_listing`, `build_detail_params`, and
  `parse_detail_fields` hooks. Read `ApiScraper` for the full set of hooks and optional
  overrides (e.g. POST/form request support for APIs that don't accept plain GET).
  Do not reimplement pagination, de-duplication, the title/location exclusion
  filter, or referral-status logic — those live on `BaseScraper.run` and are shared by
  every scraper. If extending a platform base class instead, these hooks are already
  implemented there too — implement only its config properties.
- **Filters stay the same conceptually** (software/backend roles, India, full-time) —
  translate them into whatever query parameters this API uses. Keep India and the
  request plumbing (host, endpoint, sort, fixed params) in code; put the user-specific
  filters (job families, departments, categories, keywords, experience levels, etc.) in
  a `filters_model` (a `StrictConfigModel` subclass, see e.g. `SapFilters` or
  `WorkdayFilters`) read through `self.filters`, keeping any human-readable label next to
  an opaque ID as a `LabeledId`. Build the params dict in the exact key order the site
  sends. The title/location exclusion lists live in `data/job-filters.json`
  and are applied automatically via `BaseScraper`; don't duplicate them per-scraper.
- **Pagination**: only the page/offset (and, if supported, a date/since parameter) should
  change between requests — keep the rest of the query params constant across pages,
  merging a fixed filter dict with the paging offset in `build_list_params`.
  - **Stop as early as the API actually allows you to, don't rely only on an empty
    page.** By default `ApiScraper` only stops once a page comes back with zero items,
    which costs one extra, wasted round trip past the real end of the result set every
    run (and would page forever against an API that re-serves its last page instead of
    returning an empty one). Check the list response for anything that tells you the
    true end earlier — a total-count field (e.g. `total`, `totalJobs`,
    `SearchResultCountAll`), a `totalPages`/`currentPage` pair, or a
    `hasMore`/`hasNextPage` flag — and if one exists, use `ApiScraper`'s
    `extract_total_count` hook (or, for a flag-style signal it can't express, override
    `_fetch_listing_page` following an existing scraper that does the same). Verify the
    field live (per the checklist below) before relying on it — confirm it's actually
    the match count for your filtered query, not an unfiltered site-wide total. If the
    API truly gives no such signal, falling back to the empty-page check is fine — just
    don't skip looking for one.
- **No proxy.** `ApiScraper.__init__` already sets up a single plain HTTP session with
  one randomized browser fingerprint (`modules/scraper/utils/user_agent_rotator`) and
  routes every request (list + detail) through `common/utils/http`'s retry helpers — you
  get this for free by extending `ApiScraper`. Don't build per-thread proxy-rotation
  machinery like the one some anti-bot-protected HTML scrapers use; it isn't needed here.
- **Date window**: `BaseScraper.run` receives `time_range_hours`, but `ApiScraper`
  doesn't apply it for you. If the list API has a native "posted since"/date parameter,
  you may pass it via `build_list_params`; otherwise don't add client-side time
  filtering — dedup already skips jobs that were seen before.
- **Field mapping — get these exactly right**, since job de-duplication depends on them
  (`job_unique_key_service` keys on `company_name` + `official_id`):
  - `title`, `company_name`, `location` — pass through `modules/scraper/utils/text_cleaner.clean_text`
    like the existing scrapers do, so whitespace/HTML noise is stripped consistently.
  - `official_id` (the `Job` model field) — this must be the job's real, publicly
    displayed reference/requisition id (not something derived from the URL, and not
    just whatever internal numeric id happens to be easiest to grab). Many sites use
    two different ids for the same posting: an internal numeric id embedded in the
    URL/used to fetch the detail page, and a separate human-facing reference code
    (e.g. "REF2134F", "R0435036") that's the one actually shown on the job's
    description/detail page (sometimes inside another field, e.g. embedded in an
    apply-flow URL) and is what a candidate would quote when referring to the job —
    **that's the one to persist as `official_id`.** Determine which is which by
    actually reading the live detail page content (and the full list-item payload)
    before writing the mapping, not by assuming the id used for routing/pagination is
    the right one. Concretely:
    - Check whether the list API/page already exposes the real reference id (it may
      be a field you're not currently requesting — request it). If so, map it
      directly in `map_item_to_listing`, no detail fetch needed for this field.
    - If the list only has the internal numeric id, set `official_id=None` in
      `map_item_to_listing` (keep the numeric id only in `extra`, for fetching the
      detail page) and have `parse_detail_fields` return an `official_id` key with the
      real reference id once it's parsed out of the detail response. This works safely
      because `BaseScraper._process_listing` merges the detail dict onto the listing
      via `dataclasses.replace` before persisting, and the pre-detail dedup check
      (`_passes_pre_detail_filter`) only keys off `url`, never `official_id` — so
      persistence is the only place the final value has to be correct.
    - **Never fall back to the internal/URL id if the real reference id can't be
      found** — not at mapping time, not at detail-parse time. If a posting genuinely
      has no separate public reference id anywhere (checked, not assumed), leave
      `official_id` as `None`/omit the key, full stop. A wrong id silently treated as
      correct is strictly worse than a missing one, since `job_unique_key_service`
      keys dedup on `company_name` + `official_id` — don't add a fallback "just in
      case" branch that papers over a lookup failure.
    `job_service.create_scraped_job` already accepts and threads through an
    `official_id` param — pass it, don't add a new param.
  - **Do not touch `Job.id`** — that's the Django auto-increment primary key, unrelated to
    the API's job ID, and Django manages it automatically. Never set it, reference it, or
    change its column type/migration. The API's job ID only ever maps to `official_id`.
  - `url` — construct the canonical public job URL for this posting (whatever format
    this site uses), then run it through `modules/jobs/utils/url_cleaner.clean_job_url`.
  - `description` — fetched via the detail API in `parse_detail_fields`.
- **Register the scraper**: add a new value to `modules/scraper/enums/scraper_name.py`
  (`ScraperName`) and decorate the class with `@register_scraper`
  (`modules/scraper/scrapers/registry.py`) — that's the only wiring needed, there's no
  separate list to update.
- Add any new required env vars (base URLs, API keys, worker counts, etc.) via
  `common/utils/env.py`'s existing `get_env`/`get_env_int` helpers, following the same
  `SCRAPER_*` naming convention the other scrapers use.

## Before writing code — verify everything, guess nothing

Every parameter, field name, and behavior below must be confirmed against real,
observed responses — not assumed, not pattern-matched from another scraper, and not
inferred from docs alone if the live behavior can be checked directly. For each one,
actually issue the request (curl, a direct fetch, and/or a throwaway Python script
written to a scratch/temp directory that calls the API and prints/dumps the response)
and read the real response before writing the corresponding mapping/pagination code.
These scratch scripts are for verification only — delete them (or leave them outside
the repo) once confirmed, don't leave exploratory scripts checked into the codebase:

- **List endpoint — base call**: call it once with the minimal/default params to
  confirm the endpoint resolves, the auth (if any) works, and the top-level response
  shape (which key holds the array of jobs, total-count field, etc.).
- **List endpoint — pagination**: issue at least two separate requests (e.g. page 1 and
  page 2, or offset 0 and offset = page_size) with every other param held constant, and
  diff the results to confirm the paging param actually advances the result set (not a
  no-op), what the last-page/end-of-results signal looks like (empty array, a
  `hasMore`/`total` field, a specific status code), and the exact param name/type the
  API expects (`page` vs `start` vs `offset`, 0- vs 1-indexed).
- **Page/limit size — find and use the maximum**: don't default to whatever page size
  value shows up in a sample request or doc example — the goal is to fetch as much data
  per request as the API allows, to minimize the number of pagination round-trips.
  Check the docs (if provided) for a stated max page/limit size, and independently
  verify it yourself via direct curl/script calls: try progressively larger values for
  the limit/page-size param (and, separately, confirm what happens past it — does the
  API clamp silently to a max, error, or just ignore the param) to find the actual
  ceiling the API enforces, since docs are sometimes stale or wrong. Use that verified
  maximum as the scraper's `page_size`, not a smaller/default value.
- **List endpoint — filter/search params**: issue separate requests toggling each
  filter param you plan to send (location, role/category, employment type, date/since)
  one at a time, and confirm each one actually changes the result set as expected
  rather than being silently ignored.
- **List item fields**: from the raw response, confirm the exact field names/paths you
  intend to map (`title`, `company_name`, `location`, the job's stable ID field, etc.)
  — don't guess casing or nesting.
- **Detail endpoint**: call it with a real job ID pulled from a list response (not a
  made-up one) and confirm it resolves correctly, matches that same job, and confirm
  the exact field(s) holding the full description and whether it's HTML or plain text
  (so `clean_text` is applied correctly).
- **Cross-check list vs detail**: confirm the ID field used to call the detail endpoint
  is the same value you intend to persist as `official_id`, by fetching the same job
  both ways and comparing.

**If plain curl/requests can't get the data or the full picture** (HTML instead of JSON,
missing fields, endpoints you can't discover from the page URLs alone, or a detail page
that has no API): these are public pages/endpoints, so write a throwaway Puppeteer
script in the scratchpad directory (never in the repo) that opens the list/detail page
in a real browser, logs the network requests/responses (XHR/fetch URLs, params,
headers, response shape), and dumps the rendered HTML, then investigate from what it
actually sees and finish the implementation from that. If the site serves a bot-check
or challenge page (e.g. Cloudflare "Just a moment..." / 403), don't try to evade it:
stop, report it, and let the user decide how to proceed.

If any request returns an error, an empty/unexpected shape, or a param that doesn't
seem to do anything, stop and investigate (adjust headers/auth/params and retry) rather
than shipping a guess. Do not write `build_list_params`, `parse_list_items`,
`map_item_to_listing`, `build_detail_params`, or `parse_detail_fields` until the
corresponding request/response has been directly observed this way.

## Do not run the scraper

Only implement the code (and call the two APIs directly, standalone, to inspect their
response shape as described above). Do not trigger `scraper.run()`, the pipeline
endpoints, or a Django-Q task for this new scraper — no end-to-end run against the real
site. The user will test it.

## Do not touch

- The exclusion lists in `data/job-filters.json` and the matching in `modules/scraper/utils/job_filter.py` (reuse, don't fork)
- `BaseScraper.run` / `_passes_pre_detail_filter` / `_process_listing` and any
  referral-status logic they call
- `modules/jobs/services/job_service.py` / `job_unique_key_service.py`
- `Job.id` (the primary key) — never set or modify it
- Do not run any Django migration — this task shouldn't need a schema change.

## Last step: add the scraper to scrapers.json

Once the scraper is implemented (registered and passing your standalone API checks
above), the very last thing to do is add its entry to both `data/scrapers.json` and
`data/scrapers.example.json` (no DB change):

- `name`: the new `ScraperName` value; `enabled`: `true`.
- `company_names`: the company's name as stored in `Company.name` (look it up
  read-only; casing/whitespace may differ), plus any aliases the aggregators use (e.g.
  "Amazon Web Services (AWS)" next to "Amazon"). The name the scraper stores on its jobs
  must be in this list. Aggregator scrapers (LinkedIn, Wellfound, ...) skip jobs from
  these companies, so the dedicated scraper is the only source for them.
- `filters`: the values for the scraper's `filters_model` (`{}` if it has none).
