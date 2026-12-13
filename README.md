# Job Tracker

A personal job application tracker. Log jobs you've applied to, track status
(To Apply / Applied / In Progress / Rejected / ...) and referral status, and
manage everything from a single table-based UI.

- **Backend**: Django + Django REST Framework, PostgreSQL
- **Frontend**: React + TypeScript + Vite, TanStack Query, Tailwind CSS

## Project structure

```
job-tracker/
├── backend/                   # Django REST API
│   ├── config/                 # Django settings, URLs, WSGI/ASGI entrypoints
│   ├── common/                  # Shared constants, exceptions, types, utils
│   ├── modules/
│   │   └── jobs/                # Jobs domain module
│   │       ├── models/           # Job model
│   │       ├── dto/              # Request/response serializers
│   │       ├── enums/            # Job status / referral status choices
│   │       ├── service/          # Business logic
│   │       ├── migrations/
│   │       ├── views.py
│   │       └── urls.py
│   ├── docker-compose.yml       # Local Postgres container
│   ├── requirements.txt
│   └── manage.py
│
└── frontend/                   # React SPA
    └── src/
        ├── common/               # Shared components, hooks, types
        └── modules/
            └── jobs/               # Jobs feature (components, hooks, types, utils)
```

## Requirements

- Python 3.12+
- Node.js 20+
- Docker (for local Postgres)

## Setup & running

### 1. Database (Postgres via Docker)

```bash
cd backend
cp .env.example .env
docker compose up -d
```

### 2. Backend (Django, port 20001)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 20001
```

In a second terminal, start the background worker, which runs scraping and job scoring:

```bash
cd backend
source .venv/bin/activate
python manage.py qcluster
```

`manage.py` picks the settings file from the command, so no flag is needed:

| Process | Settings | Database connections |
|---------|----------|----------------------|
| API (`runserver`) | `config.settings` | Pooled. When all `DB_POOL_MAX_SIZE` connections are busy, requests wait up to `DB_POOL_TIMEOUT_SECONDS` for a free one. |
| Worker (`qcluster`) | `config.settings_worker` | Not pooled. The worker forks its processes, and Django's pool does not work after a fork. |

With the pool on, the worker fails with `server closed the connection unexpectedly` or `couldn't get a connection after 60.00 sec`.

### 3. Frontend (Vite + React, port 20002)

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

The app is then available at `http://localhost:20002`, calling the API at
`http://localhost:20001`.

## Setup for a new user

Everything personal lives in five gitignored JSON files in `data/`, each with a checked-in
`*.example.json` next to it. Copy each example and fill it in before starting the backend:

```bash
cd data
cp resume-input.example.json resume-input.json
cp scrapers.example.json scrapers.json
cp job-filters.example.json job-filters.json
cp messages.example.json messages.json
cp resume-config.example.json resume-config.json
```

| File | Controls |
|------|----------|
| `resume-input.json` | Who you are: contact details, `message_intro` (the "I'm a ..." sentence used in messages), `links` (label + URL, in the order shown on the resume), experience range, summaries, experience, skills, certifications, education. |
| `scrapers.json` | Which scrapers run (`enabled`), the company names each one covers (`company_names`, including aliases, so LinkedIn/Wellfound skip those companies), and each scraper's search `filters`. |
| `job-filters.json` | Title words and location substrings applied to every scraper's jobs (`excluded_title_words`, `allowed_location_substrings`). |
| `messages.json` | The short referral, long referral and email templates. |
| `resume-config.json` | Resume length limits, page size and margins, fonts, colours, contact line order, section order and headings, PDF file name prefix (the job ID is appended). |

- If a file is missing, is not valid JSON or fails the schema check, any request or task that needs it fails with a message listing every problem.
- Multi-line text is an array of lines (`"lines": [...]`), one item per line; use `""` for a blank line.
- `{{name}}` placeholders are filled in at runtime. In `scrapers.json`, `{{profile.<field>}}` takes a value from `resume-input.json` (used for Wellfound's `years_experience_min` / `years_experience_max`). Message templates can use the contact fields, `{{skills_summary}}`, `{{links.<label>}}` and the job values the default templates already use.
- City preferences exist twice: `allowed_location_substrings` in `job-filters.json` (all scrapers) and per-scraper city/office IDs (e.g. Barclays, Cisco, Expedia, Goldman Sachs, Bloomberg, UBS). Update both.
- Fonts: the default `resume-config.json` points at Linux font files (`fonts-crosextra-caladea`, `fonts-crosextra-carlito`, `fonts-liberation`). Change the paths if your fonts live elsewhere.
- Desktop notifications (and their buttons) use `zenity`, on any OS; without it they are skipped with a warning.

### Finding filter IDs for a careers site

Most filters are site-specific IDs (Workday facet hashes, Oracle facet IDs, Radancy facet IDs), stored as `{ "id": ..., "label": ... }`. Only `id` is sent; `label` is a note for you (`null` when unknown). To find an ID, open the company's careers site, apply the filter in its UI, and read the request in the browser's Network tab (e.g. Workday's `appliedFacets` in the `/jobs` POST body, Oracle's `selectedTitlesFacet` inside the `finder` query parameter). India is always applied in code where the site needs it.
