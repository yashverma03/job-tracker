# Job Search Analysis — Prompt

Run a job search analysis for a given date range, reading the data directly from the local database, and produce a short, to-the-point markdown report.

**Input:** only a date range (`<start_date>` to `<end_date>`, inclusive). No file or CSV is given; all data comes from the `jobs` table.

---

## 1. Data Access (read-only)

- Read from the local Postgres database (`job_tracker`, table `jobs`). Connection details are in `backend/.env` (`POSTGRES_*`). The database runs in the `job-tracker-postgres` Docker container, e.g.:
  ```bash
  docker exec -e PGOPTIONS='-c default_transaction_read_only=on' job-tracker-postgres \
    psql -U postgres -d job_tracker -c "<SELECT query>"
  ```
- **Read-only queries only.** Run `SELECT` statements only. Never run `INSERT`, `UPDATE`, `DELETE`, `TRUNCATE`, DDL (`CREATE`/`ALTER`/`DROP`) or anything else that changes data or schema.

Relevant columns of `jobs`:

| Column | Description |
|---|---|
| `url` | Job posting URL (used to derive the platform) |
| `referral_status` | `Not asking`, `Referral asked`, `Referral got`, `Referral required` |
| `status` | `Applied`, `In Progress`, `Rejected`, `Not considering`, `Other`, `To Apply`, `Pending`, `Duplicate`, `Not relevant` |
| `company_name`, `title` | Often blank, especially for LinkedIn Easy Apply rows |
| `notes` | Free-text log of what happened after applying (HR calls/messages, tests, interviews, offers, rejections, remarks) |
| `created_at` | Application date. **The date range is always applied to this column** |
| `updated_at` | Last update (used to spot ghosted leads) |
| `deleted_at` | Soft-delete timestamp. Non-null means soft-deleted |

---

## 2. Filters (mandatory, applied to every stat)

1. **Date range:** `DATE(created_at) BETWEEN '<start_date>' AND '<end_date>'`.
2. **Soft-deleted rows are always excluded:** only rows where `deleted_at IS NULL` are ever counted.
3. **Total pool (relevant applications)** = `status IN ('Applied', 'In Progress', 'Rejected', 'Not considering')`. All other statuses (`Other`, `Duplicate`, `To Apply`, `Pending`, `Not relevant`) are excluded from every stat.

```sql
SELECT id, url, referral_status, status, company_name, title, notes, created_at, updated_at
FROM jobs
WHERE DATE(created_at) BETWEEN '<start_date>' AND '<end_date>'
  AND deleted_at IS NULL
  AND status IN ('Applied', 'In Progress', 'Rejected', 'Not considering');
```

---

## 3. Applications & Callbacks

- **Total applications** = size of the total pool.
- **Callback** = any activity from the company after applying: HR called or messaged, screening, test or assignment, interview, or offer.
- **Total callbacks** = pool rows whose `status` is not `Applied` (`In Progress`, `Rejected`, `Not considering`).
- **Callback rate** = Total callbacks / Total applications.
- Flag (do not count) any `Applied` rows with non-empty `notes`, so their status can be fixed.

---

## 4. Callback Stage Breakdown (from `notes` of callback rows)

Classify each callback by the **furthest stage** it reached (judge by meaning, not exact keywords):

1. **HR / screening** — HR called, messaged or emailed; screening call or questions; shortlist email
2. **Test / assignment** — test, assignment, MCQs, online assessment, AI interview/screening
3. **Interview** — interview round attended, scheduled or invited
4. **Offer** — offer letter, role offered, compensation agreed

Callbacks with empty `notes` go in an **Unknown** row. Also note each callback's outcome: rejected (company-side), self-withdrawn, ghosted (`In Progress` with no update for 30+ days), or in progress.

---

## 5. Referrals & Platforms

- **Referrals:** % asked (`Referral asked` + `Referral got`), % obtained, and callback rate with vs. without a referral request. Note when referral requests were made (first and last date), so periods are compared fairly.
- **Platforms** (from the `url` domain): LinkedIn (`linkedin.com`), Wellfound (`wellfound.com`), Hirist (`hirist.tech`), Instahyre (`instahyre.com`), Cutshort (`cutshort.io`), and Direct / Company ATS (everything else). Per platform: applications, callbacks, callback rate, interviews, offers.

---

## 6. Report Format

Save the report as `job-analysis-<start_date>-to-<end_date>.md` in the workspace `plans/` folder. Keep it short and to the point: tables and bullets, no long prose, main findings only. Sections, numbered from 1:

1. **Scope** — date range and filters in 2-3 bullets (soft-deleted rows excluded; only `Applied`, `In Progress`, `Rejected`, `Not considering` counted).
2. **Summary** — one table:

   | Metric | Value |
   |---|---|
   | Total applications | X |
   | Total callbacks | X / X (X%) |
   | Reached interview | X / X (X%) |
   | Offers | X |

3. **Callback breakdown** — one table, each callback counted once:

   | Furthest stage | Count | % of callbacks | Companies |
   |---|---|---|---|
   | Offer | X | X% | ... |
   | Interview | X | X% | ... |
   | Test / assignment | X | X% | ... |
   | HR / screening only | X | X% | ... |
   | **Total** | **X** | 100% | |

4. **Referrals & platforms** — one platform table plus 1-2 referral bullets.
5. **Insights & next steps** — at most 5 bullets: what's working, what's not (with reasons from `notes`), and the top actions, including open leads to follow up on.

Show percentages to 1 decimal place with the count and denominator visible (e.g. `22 / 634 (3.5%)`).
