# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.1.0] - 2026-12-16

### Added

- `get_domain_audit(domain, checks=..., dkim_selectors=...)` checks a
  domain's SPF, DMARC, and DKIM records the way receiving mail servers read
  them and lists each finding with its fix, as a `DomainAuditReport`.
- Bulk job controls: `get_bulk_job_summary`, `pause_bulk_job`,
  `resume_bulk_job`, `cancel_bulk_job`, and `rerun_bulk_job_unknowns`.
- `account()` returns the plan, period, usage, and checks left for the
  calling key, and a test key's sandbox limits.
- `livemode` on every result, batch, bulk job, result row, deliverability
  report, and webhook payload: `False` for a simulated answer to a test
  address at example.com, `True` for a real check.
- `checking` on batch results: addresses still being checked when the call
  answered. Call `verify_batch` again with them to get their results.
- Fields the API already returns, which were dropped before: `is_b2b`,
  `has_sub_addressing`, `sub_address_base`, `is_security_gateway`,
  `security_gateway`, `has_gravatar`, `gravatar_url`, and `domain_age` on
  results; `started_at`, `last_rerun_at`, `rerun_available_at`,
  `free_sample`, and `results_locked` on bulk jobs; and the full set on bulk
  result rows.
- `LiveKeyRequiredError` for a 403 `LIVE_KEY_REQUIRED`.

### Fixed

- `wait_for_bulk_job` returns when a job is cancelled, instead of polling
  until its timeout. A paused job is waited on until it resumes.
- A re-run asked for before its 30-minute wait (`RERUN_COOLDOWN`) is not
  retried.

## [1.0.2] - 2026-11-12

### Changed

- The webhook module's docstring uses plain punctuation. The code is the
  same as 1.0.1.

## [1.0.1] - 2026-11-12

### Fixed

- README webhook samples import `os` and read the signature header with
  `.get()`, so a request without the header gets a failed check (401 in the
  Flask sample) instead of a `KeyError`.

## [1.0.0] - 2026-11-12

First release.

- `Kavik` client for single and batch checks, bulk jobs (upload a CSV or XLSX
  file, check status, fetch results as JSON or CSV, wait until done) and
  domain deliverability reports.
- Retries rate-limited and server errors with exponential backoff. A used-up
  daily or monthly allowance is never retried.
- `verify_webhook_signature` and `parse_webhook_event` for signed webhooks.
- Typed errors: `KavikError`, `RateLimitError`, `QuotaExceededError`,
  `DailyLimitError`, `AuthenticationError`, `NotFoundError`,
  `WebhookSignatureError`.
