---
description: Add a company (name, type, reason) to the local companies table after checking for duplicates
argument-hint: <company name>, <type>, <reason>
model: sonnet
effort: low
---

# Add Company — Prompt

Add one company to the `companies` table of the local database, after checking that it is not already there.

**Input:** $ARGUMENTS

| Input | Column | Rule |
|---|---|---|
| Company name | `name` | Trim extra spaces. Keep the user's spelling; do not expand or rename it. |
| Type | `type` | One of the values below. |
| Reason | `note` | Rewritten as described in step 2. |

All three are required. If one is missing or unclear, ask for it. Never guess it.

## 1. Type

Store the exact value from the left column. The allowed values are defined in `backend/modules/company/enums/company_type.py`; if that file differs from this table, follow the file.

| Stored value | User may say |
|---|---|
| `topCompany` | top, top company, good, dream company |
| `blacklist` | blacklist, block, avoid, skip |
| `normal` | normal, regular, neutral |

## 2. Reason

Rewrite the reason as clear, grammatical English in one or two short sentences.

- Fix spelling, grammar and wording, even if the input is only a few vague words.
- Keep the meaning and the level of certainty ("looks fake" stays a suspicion, not a fact).
- Do not add facts, details or explanations the user did not give.
- Keep email addresses and URLs exactly as written.

Examples:

- `third party` → `This is a third-party recruiter.`
- `looks scam asked money` → `This looks like a scam, as they asked for money.`

## 3. Database access

The database is `job_tracker` in the local `job-tracker-postgres` Docker container (connection details are in `backend/.env`, `POSTGRES_*`). Use only this local database.

## 4. Duplicate check (always before inserting)

```bash
docker exec -e PGOPTIONS='-c default_transaction_read_only=on' job-tracker-postgres \
  psql -U postgres -d job_tracker -c \
  "SELECT id, name, type, note, deleted_at FROM companies ORDER BY lower(name);"
```

Read the whole list, including soft-deleted rows, and compare each name with the input. Treat these as possible matches:

- Same name ignoring case, spaces and punctuation (`Code Round AI` / `CodeRound AI`).
- Same name apart from a legal or country suffix such as India, Pvt, Private Limited, Ltd, LLP, LLC, Inc, Corp, GmbH or PLC (see `backend/modules/company/utils/company_name_normalizer.py`).
- One name contained in the other (`Acme` / `Acme Technologies`).
- Likely typos, or a known former, parent or brand name.

Then:

- **No match:** insert (step 5).
- **Any match:** do not insert or change anything. Show the matching rows (id, name, type, note, deleted or not) and what you were about to add, then ask the user what to do:
  - skip;
  - add as a separate company (not possible if the name is exactly the same, because `name` is unique);
  - update the existing row's `type` and `note` (for a soft-deleted row, also clear `deleted_at`).

Do only what the user chooses.

## 5. Insert

No confirmation is needed when there is no match. Replace the three placeholders. The `$q$...$q$` quoting keeps apostrophes safe, so do not escape them.

```bash
docker exec -i job-tracker-postgres psql -U postgres -d job_tracker -v ON_ERROR_STOP=1 <<'SQL'
INSERT INTO companies (name, type, note)
VALUES ($q$<name>$q$, $q$<type>$q$, $q$<reason>$q$)
RETURNING id, name, type, note, created_at;
SQL
```

For an update chosen in step 4:

```bash
docker exec -i job-tracker-postgres psql -U postgres -d job_tracker -v ON_ERROR_STOP=1 <<'SQL'
UPDATE companies
SET type = $q$<type>$q$, note = $q$<reason>$q$, deleted_at = NULL, updated_at = now()
WHERE id = <id>
RETURNING id, name, type, note, updated_at;
SQL
```

If the existing row already has a note, show it and ask whether to replace it or append to it.

## Rules

- One `INSERT`, or one `UPDATE` by `id`, per company. No `DELETE`, no schema changes, no other tables.
- Leave all other columns empty.
- If a command fails, report the error and stop.

## Output

A short confirmation with the id, name, type and saved reason.
