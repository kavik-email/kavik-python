"""Unit tests for the result parser. No network. Run from sdk/python with
``py -3 -m pytest tests/test_models.py`` (tests/test_live.py needs a live API
and exits at import without KAVIK_API_KEY, so name this file explicitly)."""

from kavikemail.models import parse_bulk_job_result, parse_verification_result

BASE = {
    "email": "karl@t-online.de",
    "score": 45,
    "risk": "risky",
    "syntax_valid": True,
    "mx_found": True,
    "smtp_check": "risky",
    "reason": "account_recovery",
    "is_disposable": False,
    "is_role_account": False,
    "is_catch_all": False,
    "is_free_provider": True,
    "spam_trap_risk": "low",
    "mx_records": ["mx00.t-online.de"],
}


def test_parse_is_locked():
    result = parse_verification_result({**BASE, "is_locked": True})
    assert result.is_locked is True
    assert result.reason == "account_recovery"
    assert result.score == 45


def test_parse_is_locked_absent_is_none():
    assert parse_verification_result(BASE).is_locked is None


def test_parse_ignores_unknown_keys():
    # A payload may carry keys this version does not know; they are dropped.
    result = parse_verification_result({**BASE, "some_new_field": True})
    assert not hasattr(result, "some_new_field")
    assert result.score == 45


BULK_ROW = {
    "email": "karl@t-online.de",
    "score": 45,
    "risk": "risky",
    "smtp_check": "risky",
    "is_disposable": False,
    "is_role_account": False,
    "is_catch_all": False,
    "is_free_provider": True,
    "spam_trap_risk": "low",
}


def test_parse_bulk_job_result_is_locked():
    assert parse_bulk_job_result({**BULK_ROW, "is_locked": True}).is_locked is True


def test_parse_bulk_job_result_is_locked_absent_is_none():
    # Rows from jobs that finished before the column existed carry no key.
    assert parse_bulk_job_result(BULK_ROW).is_locked is None


def test_livemode_parses_on_every_model_and_defaults_to_live():
    from kavikemail.models import parse_bulk_job

    assert parse_verification_result({"email": "a@b.com", "livemode": False}).livemode is False
    assert parse_verification_result({"email": "a@b.com"}).livemode is True
    assert parse_bulk_job({"id": "j", "livemode": False}).livemode is False
    assert parse_bulk_job({"id": "j"}).livemode is True
    assert parse_bulk_job_result({"email": "a@b.com", "livemode": False}).livemode is False
    assert parse_bulk_job_result({"email": "a@b.com"}).livemode is True


def test_result_fields_from_the_api_reference_parse():
    from kavikemail.models import parse_bulk_job

    r = parse_verification_result({
        **BASE,
        "is_b2b": True,
        "has_sub_addressing": True,
        "sub_address_base": "karl@example.com",
        "is_security_gateway": True,
        "security_gateway": "proofpoint",
        "has_gravatar": True,
        "gravatar_url": "https://gravatar.com/avatar/x",
        "domain_age": {"domain_name": "example.com", "age_days": 11180, "risk_level": "low", "source": "rdap"},
    })
    assert (r.is_b2b, r.has_sub_addressing, r.sub_address_base) == (True, True, "karl@example.com")
    assert (r.is_security_gateway, r.security_gateway) == (True, "proofpoint")
    assert (r.has_gravatar, r.gravatar_url) == (True, "https://gravatar.com/avatar/x")
    assert (r.domain_age.domain_name, r.domain_age.age_days, r.domain_age.risk_level) == ("example.com", 11180, "low")

    bare = parse_verification_result(BASE)
    assert (bare.is_b2b, bare.domain_age, bare.gravatar_url) == (None, None, None)

    j = parse_bulk_job({
        "id": "j", "status": "paused", "started_at": "2026-12-16T00:00:00Z",
        "last_rerun_at": None, "rerun_available_at": "2026-12-16T01:00:00Z",
        "free_sample": True, "results_locked": True,
    })
    assert (j.status, j.started_at, j.rerun_available_at) == ("paused", "2026-12-16T00:00:00Z", "2026-12-16T01:00:00Z")
    assert (j.last_rerun_at, j.free_sample, j.results_locked) == (None, True, True)


def test_bulk_row_fields_from_the_api_reference_parse():
    row = parse_bulk_job_result({
        **BULK_ROW,
        "reason": "mailbox_full", "syntax_valid": True, "mx_found": True, "is_b2b": False,
        "smtp_provider": "example", "is_disabled": False, "is_full_inbox": True,
        "has_sub_addressing": False, "has_gravatar": False, "is_security_gateway": True,
        "security_gateway": "mimecast", "response_latency_ms": 412,
        "deliverability_grade": "B", "deliverability_score": 81,
        "domain_age_days": 9000, "domain_age_risk": "low",
    })
    assert (row.reason, row.syntax_valid, row.mx_found, row.is_b2b) == ("mailbox_full", True, True, False)
    assert (row.smtp_provider, row.is_disabled, row.is_full_inbox) == ("example", False, True)
    assert (row.is_security_gateway, row.security_gateway, row.response_latency_ms) == (True, "mimecast", 412)
    assert (row.deliverability_grade, row.deliverability_score) == ("B", 81)
    assert (row.domain_age_days, row.domain_age_risk) == (9000, "low")
    assert parse_bulk_job_result(BULK_ROW).reason is None


def test_domain_audit_report_parses_every_section():
    from kavikemail.models import parse_domain_audit

    rep = parse_domain_audit({
        "domain": "xn--bcher-kva.example",
        "domain_unicode": "bücher.example",
        "checked_at": "2026-12-16T00:00:00Z",
        "status": "fail",
        "counts": {"critical": 1, "warning": 0, "info": 1},
        "incomplete": ["dkim"],
        "spf": {
            "status": "fail", "record": "v=spf1 include:_spf.example.net ~all", "all": "~all",
            "lookups": {"count": 11, "limit": 10, "void": 0, "void_limit": 2, "partial": False},
            "ip4_addresses": 4,
            "tree": [{"term": "include:_spf.example.net", "domain": "_spf.example.net", "lookups": 11,
                      "children": [{"term": "a", "lookups": 1}]}],
        },
        "dmarc": {
            "status": "pass", "record": "v=DMARC1; p=reject; rua=mailto:r@example.net",
            "found_at": "_dmarc.bücher.example", "inherited": False,
            "organizational_domain": "xn--bcher-kva.example",
            "effective": {"p": "reject", "sp": "reject", "np": "reject", "adkim": "r", "aspf": "r", "t": "n", "applied": "reject"},
            "tags": [{"tag": "p", "value": "reject"}, {"tag": "adkim", "value": "r", "default": True}],
            "rua": [{"uri": "mailto:r@example.net", "external": True, "authorized": None}],
            "ruf": [],
        },
        "dkim": {
            "status": "error", "selectors_checked": 31, "requested": ["s1"],
            "keys": [{"selector": "s1", "source": "requested", "record": "v=DKIM1; k=rsa; p=MIIB",
                      "key_type": "rsa", "bits": 2048, "revoked": False, "testing": False,
                      "strict": False, "valid": True}],
            "wildcard": False,
        },
        "findings": [{"id": "spf.lookup_limit_exceeded", "check": "spf", "severity": "critical",
                      "title": "Too many lookups", "detail": "11 of 10", "evidence": ["include:_spf.example.net"],
                      "fix": "Flatten one include.", "ref": "RFC 7208 4.6.4", "doc_url": "https://kavik.email/x"}],
        "livemode": False,
    })
    assert (rep.domain_unicode, rep.status, rep.incomplete, rep.livemode) == ("bücher.example", "fail", ["dkim"], False)
    assert rep.counts.critical == 1
    assert (rep.spf.all, rep.spf.lookups.count, rep.spf.ip4_addresses) == ("~all", 11, 4)
    assert rep.spf.tree[0].children[0].term == "a"
    assert rep.dmarc.effective.applied == "reject"
    assert rep.dmarc.tags[1].default is True
    assert rep.dmarc.rua[0].external is True and rep.dmarc.rua[0].authorized is None
    assert rep.dkim.keys[0].bits == 2048 and rep.dkim.keys[0].valid is True
    assert rep.dkim.requested == ["s1"]
    f = rep.findings[0]
    assert (f.id, f.check, f.severity, f.ref, f.evidence) == ("spf.lookup_limit_exceeded", "spf", "critical", "RFC 7208 4.6.4", ["include:_spf.example.net"])


def test_domain_audit_report_with_no_records_parses():
    from kavikemail.models import parse_domain_audit

    rep = parse_domain_audit({
        "domain": "example.com", "checked_at": "2026-12-16T00:00:00Z", "status": "warn",
        "counts": {"critical": 0, "warning": 2, "info": 0}, "incomplete": [],
        "spf": {"status": "missing"}, "dmarc": {"status": "missing"},
        "dkim": {"status": "warn", "selectors_checked": 30}, "findings": [],
    })
    assert rep.spf.record is None and rep.spf.lookups is None and rep.spf.tree == []
    assert rep.dmarc.effective is None and rep.dmarc.rua is None
    assert rep.dkim.keys == []
    assert rep.livemode is True
