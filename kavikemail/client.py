"""Kavik.email API client."""

from __future__ import annotations

from typing import Any, BinaryIO, Callable, Dict, List, Optional, Union
from urllib.parse import quote

import httpx

from . import _http
from .errors import KavikError
from .models import (
    Account,
    BatchResult,
    BulkJob,
    BulkJobControlResult,
    BulkJobResult,
    BulkJobSummary,
    DomainAuditReport,
    DomainDeliverability,
    KavikResponse,
    RateLimitInfo,
    VerificationResult,
    parse_account,
    parse_bulk_job,
    parse_bulk_job_result,
    parse_bulk_job_summary,
    parse_domain_audit,
    parse_verification_result,
    _parse_deliverability,
)
from .polling import poll_bulk_job

_DEFAULT_BASE_URL = "https://api.kavik.email"


class Kavik:
    """Kavik.email API client.

    Example::

        from kavikemail import Kavik

        kavik = Kavik("eva_...")
        result = kavik.verify("user@example.com")
        print(result.data.risk, result.data.score, result.rate_limit.remaining)

    Can also be used as a context manager::

        with Kavik("eva_...") as kavik:
            result = kavik.verify("user@example.com")
    """

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = _DEFAULT_BASE_URL,
        timeout: float = 100.0,
        max_retries: int = 3,
        retry_delay: float = 1000.0,
    ) -> None:
        """Initialize the Kavik.email client.

        Args:
            api_key: Your Kavik.email API key (starts with ``eva_``).
            base_url: API base URL. Default: ``https://api.kavik.email``.
            timeout: Request timeout in seconds. Default: ``100``: a check can
                take up to 90 s when the mail server holds its reply.
            max_retries: Max retries on 429/5xx. Default: ``3``.
            retry_delay: Base delay between retries in ms. Default: ``1000``.
        """
        if not api_key:
            raise ValueError("api_key is required")
        self._api_key = api_key
        # The API docs give the base URL as https://api.kavik.email/api/v1;
        # every request path already starts with /api/v1, so drop it here.
        base_url = base_url.rstrip("/")
        if base_url.endswith("/api/v1"):
            base_url = base_url[: -len("/api/v1")]
        self._base_url = base_url
        self._max_retries = max_retries
        self._retry_delay = retry_delay
        self._client = httpx.Client(timeout=timeout)

    def __enter__(self) -> Kavik:
        return self

    def __exit__(self, *args: Any) -> None:
        self.close()

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self._client.close()

    def _request(self, **kwargs: Any) -> KavikResponse[Any]:
        data, rate_limit, resp = _http.request(
            self._client,
            self._api_key,
            self._max_retries,
            self._retry_delay,
            base_url=self._base_url,
            **kwargs,
        )
        return KavikResponse(data=data, rate_limit=rate_limit, http_response=resp)

    # ── Single verification ─────────────────────────────────────

    def verify(self, email: str) -> KavikResponse[VerificationResult]:
        """Verify a single email address.

        Returns the full verification result with deliverability score,
        risk level, SMTP check, disposable/role/catch-all detection, and more.
        """
        raw = self._request(method="POST", path="/api/v1/verify", json_body={"email": email})
        return KavikResponse(
            data=parse_verification_result(raw.data),
            rate_limit=raw.rate_limit,
            http_response=raw.http_response,
        )

    # ── Batch verification ──────────────────────────────────────

    def verify_batch(self, emails: List[str]) -> KavikResponse[BatchResult]:
        """Verify a batch of emails synchronously (up to 100).

        Each email counts as one verification toward your quota.
        """
        if not emails:
            raise KavikError("At least one email is required", code="INVALID_INPUT", status=400)
        if len(emails) > 100:
            raise KavikError("Batch size cannot exceed 100 emails", code="INVALID_INPUT", status=400)

        raw = self._request(method="POST", path="/api/v1/verify/batch", json_body={"emails": emails})
        results = [parse_verification_result(r) for r in raw.data.get("results", [])]
        return KavikResponse(
            data=BatchResult(
                total=raw.data.get("total", len(results)),
                results=results,
                livemode=raw.data.get("livemode", True),
                checking=list(raw.data.get("checking") or []),
            ),
            rate_limit=raw.rate_limit,
            http_response=raw.http_response,
        )

    # ── Async bulk jobs ─────────────────────────────────────────

    def upload_bulk(
        self,
        file: Union[BinaryIO, bytes],
        *,
        webhook_url: Optional[str] = None,
        filename: str = "upload.csv",
    ) -> KavikResponse[BulkJob]:
        """Upload a CSV or XLSX file for async bulk verification.

        Args:
            file: File-like object or bytes containing the email list.
            webhook_url: HTTPS URL to receive a webhook when the job completes.
            filename: Override the filename in the multipart upload.

        Returns:
            The created bulk job (status will be ``pending``).
        """
        if isinstance(file, bytes):
            file_tuple = (filename, file, "text/csv")
        else:
            file_tuple = (filename, file, "text/csv")

        files = {"file": file_tuple}
        form_data: Optional[Dict[str, str]] = None
        if webhook_url:
            form_data = {"webhook_url": webhook_url}

        raw = self._request(
            method="POST",
            path="/api/v1/verify/async/upload",
            files=files,
            data=form_data,
        )
        return KavikResponse(
            data=parse_bulk_job(raw.data),
            rate_limit=raw.rate_limit,
            http_response=raw.http_response,
        )

    def list_bulk_jobs(self) -> KavikResponse[List[BulkJob]]:
        """List all bulk jobs for the current API key."""
        raw = self._request(method="GET", path="/api/v1/verify/async")
        jobs = [parse_bulk_job(j) for j in (raw.data or [])]
        return KavikResponse(
            data=jobs,
            rate_limit=raw.rate_limit,
            http_response=raw.http_response,
        )

    def get_bulk_job(self, job_id: str) -> KavikResponse[BulkJob]:
        """Get the status of a specific bulk job."""
        raw = self._request(method="GET", path=f"/api/v1/verify/async/{quote(job_id, safe='')}")
        return KavikResponse(
            data=parse_bulk_job(raw.data),
            rate_limit=raw.rate_limit,
            http_response=raw.http_response,
        )

    def get_bulk_job_results(
        self,
        job_id: str,
        format: str = "json",
    ) -> Union[KavikResponse[List[BulkJobResult]], str]:
        """Get the results of a completed bulk job.

        Args:
            job_id: The bulk job ID.
            format: ``"json"`` (default) returns typed results, ``"csv"`` returns raw CSV.
        """
        path = f"/api/v1/verify/async/{quote(job_id, safe='')}/result"
        if format == "csv":
            raw = self._request(method="GET", path=path, params={"format": "csv"}, raw=True)
            return raw.data
        raw = self._request(method="GET", path=path)
        results = [parse_bulk_job_result(r) for r in (raw.data or [])]
        return KavikResponse(
            data=results,
            rate_limit=raw.rate_limit,
            http_response=raw.http_response,
        )

    def get_bulk_job_summary(self, job_id: str) -> KavikResponse[BulkJobSummary]:
        """Get a bulk job's verdict counts.

        While the account is on the Free plan without credits, ``results_locked``
        is true and ``sample`` holds up to 10 result rows; any plan or credit
        pack unlocks the full results.
        """
        raw = self._request(method="GET", path=f"/api/v1/verify/async/{quote(job_id, safe='')}/summary")
        return KavikResponse(
            data=parse_bulk_job_summary(raw.data),
            rate_limit=raw.rate_limit,
            http_response=raw.http_response,
        )

    def pause_bulk_job(self, job_id: str) -> KavikResponse[BulkJobControlResult]:
        """Pause a bulk job. Continue it with ``resume_bulk_job``."""
        return self._control_bulk_job(job_id, "pause")

    def resume_bulk_job(self, job_id: str) -> KavikResponse[BulkJobControlResult]:
        """Resume a paused bulk job."""
        return self._control_bulk_job(job_id, "resume")

    def cancel_bulk_job(self, job_id: str) -> KavikResponse[BulkJobControlResult]:
        """Cancel a bulk job."""
        return self._control_bulk_job(job_id, "cancel")

    def _control_bulk_job(self, job_id: str, action: str) -> KavikResponse[BulkJobControlResult]:
        raw = self._request(method="POST", path=f"/api/v1/verify/async/{quote(job_id, safe='')}/{action}")
        data = raw.data or {}
        return KavikResponse(
            data=BulkJobControlResult(
                message=data.get("message", ""),
                livemode=data.get("livemode", True),
            ),
            rate_limit=raw.rate_limit,
            http_response=raw.http_response,
        )

    def rerun_bulk_job_unknowns(self, job_id: str) -> KavikResponse[BulkJob]:
        """Check again the addresses of a finished job that came back unknown,
        as a new job.

        Returns the new job: poll it with ``wait_for_bulk_job``. The original
        job's results do not change. Available 30 minutes after the job
        finishes and after each re-run of it (``rerun_available_at`` on the
        job); an earlier call raises a ``KavikError`` with code
        ``RERUN_COOLDOWN``, and ``rate_limit.retry_after`` gives the seconds to
        wait. Unknown and catch-all results are never billed.
        """
        raw = self._request(
            method="POST",
            path=f"/api/v1/verify/async/{quote(job_id, safe='')}/rerun-unknowns",
        )
        return KavikResponse(
            data=parse_bulk_job(raw.data),
            rate_limit=raw.rate_limit,
            http_response=raw.http_response,
        )

    def wait_for_bulk_job(
        self,
        job_id: str,
        *,
        interval: float = 5.0,
        timeout: float = 600.0,
        on_progress: Optional[Callable[[BulkJob], None]] = None,
    ) -> KavikResponse[BulkJob]:
        """Poll a bulk job until it completes, fails, or is cancelled. A paused
        job is waited on until it resumes.

        Args:
            job_id: The bulk job ID to poll.
            interval: Seconds between polls (default: 5).
            timeout: Max wait time in seconds (default: 600).
            on_progress: Called after each poll with the current job state.
        """
        return poll_bulk_job(self.get_bulk_job, job_id, interval, timeout, on_progress)

    # ── Domain deliverability ───────────────────────────────────

    def get_domain_deliverability(self, domain: str) -> KavikResponse[DomainDeliverability]:
        """Get a domain deliverability report.

        Checks SPF, DKIM, DMARC, MX records, and DNSBL blacklists.
        Counts as one verification toward your quota.
        """
        raw = self._request(
            method="GET",
            path=f"/api/v1/domain/{quote(domain, safe='')}/deliverability",
        )
        parsed = _parse_deliverability(raw.data)
        if parsed is None:
            raise KavikError("Failed to parse deliverability response", code="INTERNAL_ERROR", status=0)
        return KavikResponse(
            data=parsed,
            rate_limit=raw.rate_limit,
            http_response=raw.http_response,
        )

    # ── Domain authentication audit ─────────────────────────────

    def get_domain_audit(
        self,
        domain: str,
        *,
        checks: Optional[List[str]] = None,
        dkim_selectors: Optional[List[str]] = None,
    ) -> KavikResponse[DomainAuditReport]:
        """Check a domain's SPF, DMARC, and DKIM records the way receiving mail
        servers read them, and list what is wrong with each.

        Counts as one verification; free when every requested check could not
        finish. With a test key, example.com returns a fixed sample report and
        any other domain is checked for real.

        Args:
            domain: A bare domain, such as ``example.com``.
            checks: The records to check (``"spf"``, ``"dmarc"``, ``"dkim"``).
                Leave it out for all three.
            dkim_selectors: Up to 5 DKIM selectors to look at besides the common
                ones, such as ``selector1``. Used only when DKIM is checked.

        Example::

            report = kavik.get_domain_audit("example.com", dkim_selectors=["selector1"]).data
            for finding in report.findings:
                print(finding.severity, finding.title)
        """
        params: Dict[str, str] = {}
        if checks:
            params["checks"] = ",".join(checks)
        if dkim_selectors:
            params["dkim_selectors"] = ",".join(dkim_selectors)
        raw = self._request(
            method="GET",
            path=f"/api/v1/domain/{quote(domain, safe='')}/audit",
            params=params or None,
        )
        return KavikResponse(
            data=parse_domain_audit(raw.data),
            rate_limit=raw.rate_limit,
            http_response=raw.http_response,
        )

    # ── Account ─────────────────────────────────────────────────

    def account(self) -> KavikResponse[Account]:
        """Get the plan, period, usage and checks left for the calling key.

        Works with a live key and a test key (``data.livemode`` tells which).
        The call is never charged. A test key also gets ``data.sandbox`` with
        its limits.
        """
        raw = self._request(method="GET", path="/api/v1/account")
        return KavikResponse(
            data=parse_account(raw.data),
            rate_limit=raw.rate_limit,
            http_response=raw.http_response,
        )
