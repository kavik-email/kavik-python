"""Unit tests for the Kavik client's defaults and public names. No network:
requests go to an httpx.MockTransport. Run from sdk/python with
``py -3 -m pytest tests/test_client.py``."""

import httpx
import pytest

import kavikemail
from kavikemail import Kavik, KavikError, LiveKeyRequiredError, NotFoundError


def _recording(kv, status=200, body=None):
    """Point ``kv`` at a transport that answers every request with
    ``status``/``body`` and return the list of requests it saw."""
    seen = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(status, json={"data": []} if body is None else body)

    kv._client = httpx.Client(transport=httpx.MockTransport(handler))
    return seen


def test_bare_key_talks_to_api_kavik_email():
    kv = Kavik("eva_test")
    seen = _recording(kv)
    kv.list_bulk_jobs()
    assert str(seen[0].url) == "https://api.kavik.email/api/v1/verify/async"


def test_base_url_with_api_v1_is_accepted():
    kv = Kavik("eva_test", base_url="https://api.kavik.email/api/v1/")
    seen = _recording(kv)
    kv.list_bulk_jobs()
    assert str(seen[0].url) == "https://api.kavik.email/api/v1/verify/async"


def test_missing_key_raises():
    with pytest.raises(ValueError, match="api_key is required"):
        Kavik("")


def test_api_errors_are_kavik_errors():
    kv = Kavik("eva_test", max_retries=0)
    _recording(kv, 404, {"error": "not found", "code": "NOT_FOUND"})
    with pytest.raises(NotFoundError) as exc:
        kv.get_bulk_job("x")
    assert isinstance(exc.value, KavikError)


def test_public_names_carry_no_old_brand():
    assert {"Kavik", "KavikError", "KavikResponse"} <= set(kavikemail.__all__)
    # No export keeps the old client prefix (the old names all began "Ev").
    assert not [n for n in kavikemail.__all__ if n.lower().startswith("ev")]


# ── Sandbox: account(), livemode, LiveKeyRequiredError ──────────

_ACCOUNT = {
    "plan": "free",
    "livemode": False,
    "period_start": "2026-11-01",
    "period_end": "",
    "allowance_renews": False,
    "monthly_limit": 300,
    "total_used": 12,
    "remaining": 0,
    "pool_credits": 0,
    "daily_limit": 25,
    "daily_used": 3,
    "free_allowance_held": True,
    "checks_per_minute": 10,
    "sandbox": {
        "requests_per_minute": 60,
        "max_bulk_rows": 1000,
        "max_running_jobs": 3,
        "max_jobs_per_hour": 20,
    },
}


def test_account_reads_the_account_route_and_maps_every_field():
    kv = Kavik("eva_test_x")
    seen = _recording(kv, 200, {"data": _ACCOUNT})
    res = kv.account()
    assert str(seen[0].url) == "https://api.kavik.email/api/v1/account"
    a = res.data
    assert (a.plan, a.livemode, a.period_start, a.period_end) == ("free", False, "2026-11-01", "")
    assert (a.allowance_renews, a.monthly_limit, a.total_used, a.remaining) == (False, 300, 12, 0)
    assert (a.pool_credits, a.daily_limit, a.daily_used) == (0, 25, 3)
    assert (a.free_allowance_held, a.checks_per_minute) == (True, 10)
    assert a.sandbox.requests_per_minute == 60
    assert a.sandbox.max_bulk_rows == 1000
    assert a.sandbox.max_running_jobs == 3
    assert a.sandbox.max_jobs_per_hour == 20


def test_account_on_a_live_key_has_no_sandbox_block():
    live = {k: v for k, v in _ACCOUNT.items() if k not in ("sandbox", "daily_limit")}
    live["livemode"] = True
    kv = Kavik("eva_your_live_key")
    _recording(kv, 200, {"data": live})
    a = kv.account().data
    assert a.livemode is True
    assert a.sandbox is None
    assert a.daily_limit is None


def test_live_key_required_is_raised_and_not_retried():
    kv = Kavik("eva_test_x", max_retries=3, retry_delay=1)
    seen = _recording(
        kv, 403, {"error": "jane@acmecorp.com is a real address", "code": "LIVE_KEY_REQUIRED"}
    )
    with pytest.raises(LiveKeyRequiredError) as exc:
        kv.verify("jane@acmecorp.com")
    assert isinstance(exc.value, KavikError)
    assert exc.value.code == "LIVE_KEY_REQUIRED"
    assert exc.value.status == 403
    assert len(seen) == 1


def test_result_with_livemode_false_parses_and_old_servers_default():
    kv = Kavik("eva_test_x")
    _recording(kv, 200, {"data": {"email": "safe@example.com", "score": 99, "risk": "safe", "livemode": False}})
    assert kv.verify("safe@example.com").data.livemode is False
    # An older server omits the field: parsing still works, and the default is live.
    _recording(kv, 200, {"data": {"email": "a@b.com", "score": 80, "risk": "safe"}})
    assert kv.verify("a@b.com").data.livemode is True


def test_deliverability_livemode_parses_and_defaults_to_live():
    base = {"domain": "example.com", "score": 90, "grade": "A", "has_mx": True, "checked_at": "2026-11-14T00:00:00Z"}
    kv = Kavik("eva_test_x")
    _recording(kv, 200, {"data": {**base, "livemode": False}})
    assert kv.get_domain_deliverability("example.com").data.livemode is False
    _recording(kv, 200, {"data": base})
    assert kv.get_domain_deliverability("example.com").data.livemode is True


def _sequence(kv, bodies):
    """Point ``kv`` at a transport that answers 200 with each body in turn
    (the last one repeats) and return the list of requests it saw."""
    seen = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        return httpx.Response(200, json=bodies[min(len(seen), len(bodies)) - 1])

    kv._client = httpx.Client(transport=httpx.MockTransport(handler))
    return seen


# ── Domain authentication audit ─────────────────────────────────

_AUDIT = {
    "domain": "example.com",
    "checked_at": "2026-12-16T00:00:00Z",
    "status": "warn",
    "counts": {"critical": 0, "warning": 1, "info": 0},
    "incomplete": [],
    "spf": {
        "status": "pass",
        "record": "v=spf1 -all",
        "lookups": {"count": 0, "limit": 10, "void": 0, "void_limit": 2, "partial": False},
        "all": "-all",
    },
    "dmarc": {
        "status": "warn",
        "record": "v=DMARC1; p=none",
        "found_at": "_dmarc.example.com",
        "inherited": False,
        "rua": [],
        "ruf": [],
    },
    "dkim": {"status": "warn", "selectors_checked": 30},
    "findings": [
        {
            "id": "dmarc.policy_none",
            "check": "dmarc",
            "severity": "warning",
            "title": "DMARC policy is none",
            "detail": "Receivers take no action on mail that fails DMARC.",
            "fix": "Move to p=quarantine once reports look clean.",
        }
    ],
    "livemode": True,
}


def test_get_domain_audit_reads_the_audit_route():
    kv = Kavik("eva_test_x")
    seen = _recording(kv, 200, {"data": _AUDIT})
    rep = kv.get_domain_audit("example.com").data
    assert seen[0].method == "GET"
    assert str(seen[0].url) == "https://api.kavik.email/api/v1/domain/example.com/audit"
    assert (rep.domain, rep.status, rep.livemode) == ("example.com", "warn", True)
    assert rep.counts.warning == 1
    assert rep.spf.lookups.limit == 10
    assert rep.dmarc.found_at == "_dmarc.example.com"
    assert rep.dkim.selectors_checked == 30
    assert rep.findings[0].severity == "warning"


def test_get_domain_audit_sends_checks_and_selectors_as_comma_lists():
    kv = Kavik("eva_test_x")
    seen = _recording(kv, 200, {"data": _AUDIT})
    kv.get_domain_audit("example.com", checks=["dmarc", "dkim"], dkim_selectors=["selector1", "s2"])
    assert seen[0].url.path == "/api/v1/domain/example.com/audit"
    assert seen[0].url.params["checks"] == "dmarc,dkim"
    assert seen[0].url.params["dkim_selectors"] == "selector1,s2"


def test_get_domain_audit_leaves_out_empty_checks_and_selectors():
    kv = Kavik("eva_test_x")
    seen = _recording(kv, 200, {"data": _AUDIT})
    kv.get_domain_audit("example.com", checks=[], dkim_selectors=[])
    assert str(seen[0].url) == "https://api.kavik.email/api/v1/domain/example.com/audit"


# ── Bulk job controls ───────────────────────────────────────────


@pytest.mark.parametrize("route", ["pause", "resume", "cancel"])
def test_job_controls_post_to_the_job_routes(route):
    kv = Kavik("eva_test_x")
    seen = _recording(kv, 200, {"data": {"message": f"job {route}d", "livemode": True}})
    res = getattr(kv, f"{route}_bulk_job")("job 1")
    assert seen[0].method == "POST"
    assert str(seen[0].url) == f"https://api.kavik.email/api/v1/verify/async/job%201/{route}"
    assert res.data.message == f"job {route}d"
    assert res.data.livemode is True


def test_get_bulk_job_summary_reads_the_summary_route():
    summary = {
        "job_id": "j1", "total": 3, "safe": 1, "risky": 0, "catchall": 1,
        "invalid": 1, "unknown": 0, "free_sample": True, "results_locked": True,
        "sample": [{"email": "a@b.com", "score": 95, "risk": "safe", "mx_found": True}],
        "livemode": True,
    }
    kv = Kavik("eva_test_x")
    seen = _recording(kv, 200, {"data": summary})
    s = kv.get_bulk_job_summary("j1").data
    assert seen[0].method == "GET"
    assert str(seen[0].url) == "https://api.kavik.email/api/v1/verify/async/j1/summary"
    assert (s.job_id, s.total, s.safe, s.catchall, s.invalid) == ("j1", 3, 1, 1, 1)
    assert (s.free_sample, s.results_locked) == (True, True)
    assert s.sample[0].email == "a@b.com"
    assert s.sample[0].mx_found is True


def test_rerun_bulk_job_unknowns_posts_and_returns_the_follow_up_job():
    job = {"id": "j2", "status": "pending", "total_count": 4, "completed_count": 0,
           "created_at": "2026-12-16T00:00:00Z"}
    kv = Kavik("eva_test_x")
    seen = _recording(kv, 201, {"data": job})
    res = kv.rerun_bulk_job_unknowns("j1")
    assert seen[0].method == "POST"
    assert str(seen[0].url) == "https://api.kavik.email/api/v1/verify/async/j1/rerun-unknowns"
    assert res.data.id == "j2"


# ── wait_for_bulk_job ───────────────────────────────────────────

_JOB = {"id": "j1", "total_count": 2, "completed_count": 1, "created_at": "2026-12-16T00:00:00Z"}


def test_wait_for_bulk_job_stops_on_a_cancelled_job():
    kv = Kavik("eva_test_x")
    seen = _sequence(kv, [{"data": {**_JOB, "status": "cancelled"}}])
    res = kv.wait_for_bulk_job("j1", interval=0, timeout=2)
    assert res.data.status == "cancelled"
    assert len(seen) == 1


def test_wait_for_bulk_job_keeps_waiting_through_a_pause():
    kv = Kavik("eva_test_x")
    seen = _sequence(kv, [
        {"data": {**_JOB, "status": "paused"}},
        {"data": {**_JOB, "status": "processing"}},
        {"data": {**_JOB, "status": "completed", "completed_count": 2}},
    ])
    res = kv.wait_for_bulk_job("j1", interval=0, timeout=2)
    assert res.data.status == "completed"
    assert len(seen) == 3


def test_new_public_names_are_exported():
    for name in ("BulkJobSummary", "BulkJobControlResult", "DomainAge", "DomainAuditReport",
                 "DomainAuditFinding", "DomainAuditSPF", "DomainAuditDMARC", "DomainAuditDKIM"):
        assert name in kavikemail.__all__, name
        assert hasattr(kavikemail, name), name
