"""Response models for the Kavik.email API."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Generic, List, Literal, Optional, TypeVar

import httpx

# ── Literal union types ─────────────────────────────────────────

Risk = Literal["safe", "risky", "catchall", "invalid", "unknown"]
SmtpCheck = Literal["deliverable", "undeliverable", "risky", "unknown"]
SpamTrapRisk = Literal["low", "medium", "high"]
Grade = Literal["A", "B", "C", "D", "F"]
BulkJobStatus = Literal["pending", "processing", "paused", "completed", "cancelled", "failed"]
DomainAuditCheck = Literal["spf", "dmarc", "dkim"]
ErrorCode = Literal[
    "INVALID_INPUT",
    "UNAUTHORIZED",
    "FORBIDDEN",
    "PAID_PLAN_REQUIRED",
    "LIVE_KEY_REQUIRED",
    "RATE_LIMITED",
    "QUOTA_EXCEEDED",
    "DAILY_LIMIT",
    "NOT_FOUND",
    "BULK_LIMIT_EXCEEDED",
    "RESULTS_LOCKED",
    "RERUN_COOLDOWN",
    "INVALID_STATE",
    "INVALID_DOMAIN",
    "INVALID_CHECKS",
    "INVALID_SELECTOR",
    "INTERNAL_ERROR",
]

# ── Rate limit info ─────────────────────────────────────────────

T = TypeVar("T")


@dataclass(frozen=True)
class RateLimitInfo:
    """Rate limit information parsed from response headers."""

    limit: Optional[int] = None
    """Requests allowed per minute."""
    remaining: Optional[int] = None
    """Requests remaining in current window."""
    reset: Optional[datetime] = None
    """When the rate limit window resets."""
    retry_after: Optional[int] = None
    """Seconds to wait before retrying (from Retry-After header)."""
    credits_remaining: Optional[int] = None
    """PAYG credits remaining (only present when credits were deducted)."""


@dataclass(frozen=True)
class KavikResponse(Generic[T]):
    """Wrapper returned by every SDK method."""

    data: T
    """The parsed response payload."""
    rate_limit: RateLimitInfo
    """Rate limit information from response headers."""
    http_response: httpx.Response
    """The raw httpx Response for advanced use."""


# ── Verification result ─────────────────────────────────────────


@dataclass
class VerificationResult:
    """Full email verification result."""

    email: str
    score: int
    """Composite deliverability score (0–100)."""
    risk: str  # Risk literal
    syntax_valid: bool
    mx_found: bool
    smtp_check: str  # SmtpCheck literal
    is_disposable: bool
    is_role_account: bool
    is_catch_all: bool
    is_free_provider: bool
    spam_trap_risk: str  # SpamTrapRisk literal
    reason: Optional[str] = None
    """Why the verdict landed where it did (e.g. 'catch_all', 'no_mx',
    'greylisted'); None for a plain deliverable."""
    suggested_correction: Optional[str] = None
    """Suggested domain correction (e.g. 'gmail.com' for 'gmial.com')."""
    domain_reputation_score: Optional[int] = None
    mx_records: List[str] = field(default_factory=list)
    deliverability: Optional[DomainDeliverability] = None
    smtp_provider: Optional[str] = None
    is_disabled: Optional[bool] = None
    is_locked: Optional[bool] = None
    """The provider reported the account locked (temporary or permanent lockout)."""
    is_full_inbox: Optional[bool] = None
    is_tarpitted: Optional[bool] = None
    response_latency_ms: Optional[int] = None
    banner_provider: Optional[str] = None
    is_default_catch_all: Optional[bool] = None
    is_dbeb: Optional[bool] = None
    """Double Bounce Email Box detection."""
    is_accept_all: Optional[bool] = None
    livemode: bool = True
    """``False`` for a simulated answer to a test address at example.com; ``True`` for a real
    check, from a live or a test key. Older servers omit it, and then it is ``True``."""
    is_b2b: Optional[bool] = None
    """The domain is a business domain rather than a consumer mail provider."""
    has_sub_addressing: Optional[bool] = None
    """The address uses sub-addressing (plus addressing, such as ``user+tag@example.com``)."""
    sub_address_base: Optional[str] = None
    """The address without its sub-address, such as ``user@example.com``; None when there is none."""
    is_security_gateway: Optional[bool] = None
    """The domain's mail goes through a security gateway."""
    security_gateway: Optional[str] = None
    """The gateway family in front of the domain's mail server, such as ``"proofpoint"``."""
    has_gravatar: Optional[bool] = None
    """The address has a Gravatar profile image."""
    gravatar_url: Optional[str] = None
    """The Gravatar profile image URL; present only when ``has_gravatar`` is true."""
    domain_age: Optional[DomainAge] = None
    """When the domain was registered and how old it is; None when the lookup found nothing."""


@dataclass
class DomainAge:
    """The domain's registration record."""

    domain_name: str
    risk_level: str
    """``high`` for a domain under 30 days old, ``medium`` under 90 days, otherwise ``low``."""
    source: str = ""
    """Where the registration record came from."""
    created_date: Optional[str] = None
    """Registration date (ISO 8601)."""
    updated_date: Optional[str] = None
    expires_date: Optional[str] = None
    age_days: Optional[int] = None
    """Days since registration."""
    registrar: Optional[str] = None


# ── Batch ────────────────────────────────────────────────────────


@dataclass
class BatchResult:
    """Result of a batch verification request."""

    total: int
    results: List[VerificationResult]
    livemode: bool = True
    """``False`` for a simulated answer to a test address at example.com; ``True`` for a real
    check, from a live or a test key. Older servers omit it, and then it is ``True``."""
    checking: List[str] = field(default_factory=list)
    """Addresses still being checked when the call answered (a mail server slow to
    answer, or a provider that takes checks a few at a time). They are not in
    ``results`` and not billed by this call. Call ``verify_batch`` again with them
    to get their results; the second call waits for the checks already running."""


# ── Bulk jobs ────────────────────────────────────────────────────


@dataclass
class BulkJob:
    """Async bulk verification job."""

    id: str
    api_key_id: str
    status: str  # BulkJobStatus literal
    total_count: int
    completed_count: int
    created_at: str
    completed_at: Optional[str] = None
    file_url: Optional[str] = None
    result_url: Optional[str] = None
    webhook_url: Optional[str] = None
    livemode: bool = True
    """``False`` for a sandbox job of test addresses at example.com, whose results are
    simulated; ``True`` for a job of real addresses, from a live or a test key. Older
    servers omit it, and then it is ``True``."""
    started_at: Optional[str] = None
    """When the job started processing; None while it waits."""
    last_rerun_at: Optional[str] = None
    """When ``rerun_bulk_job_unknowns`` last made a follow-up job from this job."""
    rerun_available_at: Optional[str] = None
    """When ``rerun_bulk_job_unknowns`` becomes available: 30 minutes after the job
    finishes, or after its last re-run."""
    free_sample: Optional[bool] = None
    """True for a job created while the account was on the Free plan without credits."""
    results_locked: Optional[bool] = None
    """True while the account is on the Free plan without credits: ``get_bulk_job_summary``
    gives the counts and up to 10 sample rows, and the full results unlock with any plan
    or credit pack."""


@dataclass
class BulkJobResult:
    """Single result from a bulk verification job."""

    email: str
    score: int
    risk: str
    smtp_check: str
    is_disposable: bool
    is_role_account: bool
    is_catch_all: bool
    is_free_provider: bool
    spam_trap_risk: str
    domain_reputation_score: Optional[int] = None
    suggested_correction: Optional[str] = None
    is_locked: Optional[bool] = None
    """The provider reported the account locked (temporary or permanent lockout).
    None on jobs that finished before Oct 14 2026."""
    livemode: bool = True
    """``False`` for a simulated answer to a test address at example.com; ``True`` for a real
    check, from a live or a test key. Older servers omit it, and then it is ``True``."""
    reason: Optional[str] = None
    """Why the verdict landed where it did (same codes as ``VerificationResult.reason``);
    None for a plain deliverable."""
    syntax_valid: Optional[bool] = None
    mx_found: Optional[bool] = None
    is_b2b: Optional[bool] = None
    """The domain is a business domain rather than a consumer mail provider."""
    smtp_provider: Optional[str] = None
    """The recipient's mailbox provider; None when it is not known."""
    is_disabled: Optional[bool] = None
    is_full_inbox: Optional[bool] = None
    has_sub_addressing: Optional[bool] = None
    sub_address_base: Optional[str] = None
    """The address without its sub-address; None when there is none."""
    has_gravatar: Optional[bool] = None
    is_security_gateway: Optional[bool] = None
    security_gateway: Optional[str] = None
    """The gateway family in front of the domain's mail server; None when there is none."""
    response_latency_ms: Optional[int] = None
    """Mail server response time in milliseconds."""
    deliverability_grade: Optional[str] = None
    deliverability_score: Optional[int] = None
    domain_age_days: Optional[int] = None
    """Days since the domain was registered."""
    domain_age_risk: Optional[str] = None


@dataclass
class BulkJobSummary:
    """A bulk job's verdict counts, from ``get_bulk_job_summary``."""

    job_id: str
    total: int
    safe: int
    risky: int
    catchall: int
    invalid: int
    unknown: int
    free_sample: bool = False
    """True for a job created while the account was on the Free plan without credits."""
    results_locked: bool = False
    """True while the account is on the Free plan without credits; any plan or credit
    pack unlocks the full results."""
    sample: List[BulkJobResult] = field(default_factory=list)
    """Up to 10 result rows; filled only while ``results_locked`` is true."""
    livemode: bool = True
    """``False`` for a sandbox job of test addresses at example.com; ``True`` for a job of
    real addresses. Older servers omit it, and then it is ``True``."""


@dataclass
class BulkJobControlResult:
    """The answer to ``pause_bulk_job``, ``resume_bulk_job``, and ``cancel_bulk_job``."""

    message: str
    """Such as ``"job paused"``."""
    livemode: bool = True


# ── Account ──────────────────────────────────────────────────────


@dataclass
class SandboxLimits:
    """The limits on a test key's requests for the test addresses at example.com.
    Present on ``account()`` for test keys only."""

    requests_per_minute: int
    max_bulk_rows: int
    max_running_jobs: int
    max_jobs_per_hour: int


@dataclass
class Account:
    """The plan, period and checks left for the pool the calling key is charged to."""

    plan: str
    livemode: bool
    """Describes the calling key: ``True`` for a live key, ``False`` for a test key."""
    period_start: str
    """Start of the current period (YYYY-MM-DD)."""
    period_end: str
    """End of the current period; empty on the Free plan."""
    allowance_renews: bool
    monthly_limit: int
    total_used: int
    remaining: int
    """Plan checks left plus credits; 0 for a Free account without credits."""
    pool_credits: int
    daily_used: int
    free_allowance_held: bool
    checks_per_minute: int
    """The account's per-minute check budget."""
    daily_limit: Optional[int] = None
    """The Free plan's daily cap; None when none applies."""
    sandbox: Optional[SandboxLimits] = None
    """The limits on requests for the test addresses; present for test keys only."""


# ── Domain deliverability ────────────────────────────────────────


@dataclass
class SPFResult:
    found: bool
    record: Optional[str] = None
    strictness: Optional[str] = None


@dataclass
class DKIMResult:
    found: bool
    selectors: Optional[List[str]] = None


@dataclass
class DMARCResult:
    found: bool
    record: Optional[str] = None
    policy: Optional[str] = None


@dataclass
class DomainAuth:
    spf: SPFResult
    dkim: DKIMResult
    dmarc: DMARCResult


@dataclass
class BlacklistEntry:
    zone: str
    ip: str


@dataclass
class BlacklistResult:
    listed: bool
    listed_count: int
    total_checks: int
    listings: Optional[List[BlacklistEntry]] = None


@dataclass
class DomainDeliverability:
    """Domain deliverability report."""

    domain: str
    score: int
    """Overall deliverability score (0–100)."""
    grade: str  # Grade literal
    has_mx: bool
    checked_at: str
    authentication: Optional[DomainAuth] = None
    blacklist: Optional[BlacklistResult] = None
    reputation_score: Optional[int] = None
    livemode: bool = True
    """``False`` for a simulated answer to a test address at example.com; ``True`` for a real
    check, from a live or a test key. Older servers omit it, and then it is ``True``."""


# ── Domain authentication audit ──────────────────────────────────


@dataclass
class DomainAuditCounts:
    critical: int = 0
    warning: int = 0
    info: int = 0


@dataclass
class DomainAuditSPFLookups:
    count: int
    """DNS lookups the record needs. Keeps counting past the limit."""
    limit: int
    void: int
    """Lookups that returned no record."""
    void_limit: int
    partial: bool
    """True when the true count is at least ``count``."""


@dataclass
class DomainAuditSPFNode:
    """One term of the SPF record, with the terms it pulls in."""

    term: str
    """Such as ``include:_spf.example.com``."""
    lookups: int = 0
    """Lookups this term costs, its own and its children's."""
    domain: Optional[str] = None
    void: int = 0
    unexpanded: bool = False
    error: Optional[str] = None
    children: List[DomainAuditSPFNode] = field(default_factory=list)


@dataclass
class DomainAuditSPF:
    status: str
    """pass, warn, fail, missing, error, or skipped (not requested)."""
    record: Optional[str] = None
    """The SPF record as published; None when there is none."""
    lookups: Optional[DomainAuditSPFLookups] = None
    all: Optional[str] = None
    """How the record ends: ``-all``, ``~all``, ``?all``, or ``+all``; None when it has none."""
    ip4_addresses: int = 0
    """IPv4 addresses the record lists, counted through every include and redirect."""
    ip6_prefixes: int = 0
    tree: List[DomainAuditSPFNode] = field(default_factory=list)


@dataclass
class DomainAuditDMARCEffective:
    """The policy receivers apply, with defaults filled in."""

    p: str = ""
    sp: str = ""
    np: str = ""
    adkim: str = ""
    aspf: str = ""
    t: str = ""
    applied: str = ""
    """The policy receivers apply to mail from the audited domain."""


@dataclass
class DomainAuditDMARCTag:
    tag: str
    value: str
    default: bool = False
    """True when the record leaves the tag out and the value is the default."""


@dataclass
class DomainAuditReportURI:
    uri: str
    """Such as ``mailto:dmarc@example.com``."""
    external: bool = False
    """True when the address is outside the domain and its organizational domain."""
    authorized: Optional[bool] = None
    """For an external address, whether its domain agrees to receive the reports;
    None when not checked or not final."""


@dataclass
class DomainAuditDMARC:
    status: str
    """pass, warn, fail, missing, error, or skipped (not requested)."""
    record: Optional[str] = None
    """The DMARC record receivers use, as published; None when there is none."""
    found_at: Optional[str] = None
    """The name the record was found at, such as ``_dmarc.example.com``."""
    inherited: Optional[bool] = None
    """True when the record comes from a parent domain."""
    organizational_domain: Optional[str] = None
    legacy_organizational_domain: Optional[str] = None
    effective: Optional[DomainAuditDMARCEffective] = None
    tags: List[DomainAuditDMARCTag] = field(default_factory=list)
    """Every tag of the record, with the defaults receivers assume for tags it leaves out."""
    rua: Optional[List[DomainAuditReportURI]] = None
    """Aggregate report addresses; a list when a record is found."""
    ruf: Optional[List[DomainAuditReportURI]] = None
    """Failure report addresses; a list when a record is found."""


@dataclass
class DomainAuditDKIMKey:
    selector: str
    source: str
    """requested, common, or wildcard."""
    record: str
    """The key record as published, shortened when long."""
    key_type: str
    revoked: bool
    testing: bool
    strict: bool
    valid: bool
    """True when receivers can use the key to check a signature."""
    alias_of: Optional[str] = None
    """The name the selector points to, when it is an alias."""
    bits: Optional[int] = None
    """Key size in bits; None when it can't be read."""
    hashes: Optional[List[str]] = None
    """Hash algorithms the record allows; None when it allows every one."""
    services: Optional[List[str]] = None
    """Services the key is enabled for; ``*`` means all."""


@dataclass
class DomainAuditDKIM:
    status: str
    """pass, warn, fail, error, or skipped (not requested); warn when no key is found."""
    selectors_checked: int = 0
    """Selectors looked at: the common ones plus yours."""
    requested: List[str] = field(default_factory=list)
    """Your selectors, cleaned up and sorted."""
    keys: List[DomainAuditDKIMKey] = field(default_factory=list)
    selector_unknown: bool = False
    """True when something is published under ``_domainkey`` at a name that was not checked."""
    wildcard: bool = False
    """True when a wildcard answers any selector with a DKIM key record."""
    wildcard_matched: List[str] = field(default_factory=list)
    """Your selectors that the wildcard answered."""


@dataclass
class DomainAuditFinding:
    id: str
    """Such as ``spf.lookup_limit_exceeded``."""
    check: str
    """spf, dmarc, or dkim; ``auth`` marks a finding that reads more than one record."""
    severity: str
    """critical, warning, or info."""
    title: str
    detail: str
    fix: str
    evidence: List[str] = field(default_factory=list)
    ref: Optional[str] = None
    """The standard the finding rests on."""
    doc_url: Optional[str] = None
    """A page that explains the finding and how to fix it, when one exists."""


@dataclass
class DomainAuditReport:
    """A domain's SPF, DMARC, and DKIM records, read the way receiving mail servers read them."""

    domain: str
    checked_at: str
    status: str
    """``fail`` when any finding is critical, ``warn`` when any is a warning, ``incomplete``
    when a requested check could not finish, otherwise ``pass``."""
    counts: DomainAuditCounts
    spf: DomainAuditSPF
    dmarc: DomainAuditDMARC
    dkim: DomainAuditDKIM
    incomplete: List[str] = field(default_factory=list)
    """The checks that could not finish."""
    findings: List[DomainAuditFinding] = field(default_factory=list)
    domain_unicode: Optional[str] = None
    """The domain in Unicode; present only for an internationalized domain."""
    livemode: bool = True
    """``False`` for the fixed example.com report a test key gets; ``True`` for a real check."""


# ── Webhook events ───────────────────────────────────────────────


@dataclass
class WebhookSummary:
    safe: int
    risky: int
    catchall: int
    invalid: int
    unknown: int


@dataclass
class BulkJobCompletedEvent:
    """Webhook payload for bulk job completion."""

    event: str
    job_id: str
    status: str
    total_count: int
    completed_count: int
    summary: WebhookSummary
    result_url: str
    timestamp: str
    livemode: bool = True
    """``False`` for a sandbox job of test addresses at example.com, whose results are
    simulated; ``True`` for a job of real addresses, from a live or a test key. Older
    servers omit it, and then it is ``True``."""


# ── Parsing helpers ──────────────────────────────────────────────


def _parse_spf(data: Optional[dict[str, Any]]) -> Optional[SPFResult]:
    if not data:
        return None
    return SPFResult(
        found=data.get("found", False),
        record=data.get("record"),
        strictness=data.get("strictness"),
    )


def _parse_dkim(data: Optional[dict[str, Any]]) -> Optional[DKIMResult]:
    if not data:
        return None
    return DKIMResult(
        found=data.get("found", False),
        selectors=data.get("selectors"),
    )


def _parse_dmarc(data: Optional[dict[str, Any]]) -> Optional[DMARCResult]:
    if not data:
        return None
    return DMARCResult(
        found=data.get("found", False),
        record=data.get("record"),
        policy=data.get("policy"),
    )


def _parse_domain_auth(data: Optional[dict[str, Any]]) -> Optional[DomainAuth]:
    if not data:
        return None
    return DomainAuth(
        spf=_parse_spf(data.get("spf")) or SPFResult(found=False),
        dkim=_parse_dkim(data.get("dkim")) or DKIMResult(found=False),
        dmarc=_parse_dmarc(data.get("dmarc")) or DMARCResult(found=False),
    )


def _parse_blacklist(data: Optional[dict[str, Any]]) -> Optional[BlacklistResult]:
    if not data:
        return None
    listings = None
    if data.get("listings"):
        listings = [
            BlacklistEntry(zone=e.get("zone", ""), ip=e.get("ip", ""))
            for e in data["listings"]
        ]
    return BlacklistResult(
        listed=data.get("listed", False),
        listed_count=data.get("listed_count", 0),
        total_checks=data.get("total_checks", 0),
        listings=listings,
    )


def _parse_deliverability(data: Optional[dict[str, Any]]) -> Optional[DomainDeliverability]:
    if not data:
        return None
    return DomainDeliverability(
        domain=data.get("domain", ""),
        score=data.get("score", 0),
        grade=data.get("grade", "F"),
        has_mx=data.get("has_mx", False),
        checked_at=data.get("checked_at", ""),
        authentication=_parse_domain_auth(data.get("authentication")),
        blacklist=_parse_blacklist(data.get("blacklist")),
        reputation_score=data.get("reputation_score"),
        livemode=data.get("livemode", True),
    )


def parse_account(data: dict[str, Any]) -> Account:
    """Parse a raw JSON dict into an Account."""
    sb = data.get("sandbox")
    sandbox = None
    if sb:
        sandbox = SandboxLimits(
            requests_per_minute=sb.get("requests_per_minute", 0),
            max_bulk_rows=sb.get("max_bulk_rows", 0),
            max_running_jobs=sb.get("max_running_jobs", 0),
            max_jobs_per_hour=sb.get("max_jobs_per_hour", 0),
        )
    return Account(
        plan=data.get("plan", ""),
        livemode=data.get("livemode", True),
        period_start=data.get("period_start", ""),
        period_end=data.get("period_end", ""),
        allowance_renews=data.get("allowance_renews", False),
        monthly_limit=data.get("monthly_limit", 0),
        total_used=data.get("total_used", 0),
        remaining=data.get("remaining", 0),
        pool_credits=data.get("pool_credits", 0),
        daily_used=data.get("daily_used", 0),
        free_allowance_held=data.get("free_allowance_held", False),
        checks_per_minute=data.get("checks_per_minute", 0),
        daily_limit=data.get("daily_limit"),
        sandbox=sandbox,
    )


def parse_verification_result(data: dict[str, Any]) -> VerificationResult:
    """Parse a raw JSON dict into a VerificationResult."""
    return VerificationResult(
        email=data.get("email", ""),
        score=data.get("score", 0),
        risk=data.get("risk", "invalid"),
        syntax_valid=data.get("syntax_valid", False),
        mx_found=data.get("mx_found", False),
        smtp_check=data.get("smtp_check", "unknown"),
        is_disposable=data.get("is_disposable", False),
        is_role_account=data.get("is_role_account", False),
        is_catch_all=data.get("is_catch_all", False),
        is_free_provider=data.get("is_free_provider", False),
        spam_trap_risk=data.get("spam_trap_risk", "low"),
        reason=data.get("reason"),
        suggested_correction=data.get("suggested_correction"),
        domain_reputation_score=data.get("domain_reputation_score"),
        mx_records=data.get("mx_records") or [],
        deliverability=_parse_deliverability(data.get("deliverability")),
        smtp_provider=data.get("smtp_provider"),
        is_disabled=data.get("is_disabled"),
        is_locked=data.get("is_locked"),
        is_full_inbox=data.get("is_full_inbox"),
        is_tarpitted=data.get("is_tarpitted"),
        response_latency_ms=data.get("response_latency_ms"),
        banner_provider=data.get("banner_provider"),
        is_default_catch_all=data.get("is_default_catch_all"),
        is_dbeb=data.get("is_dbeb"),
        is_accept_all=data.get("is_accept_all"),
        livemode=data.get("livemode", True),
        is_b2b=data.get("is_b2b"),
        has_sub_addressing=data.get("has_sub_addressing"),
        sub_address_base=data.get("sub_address_base"),
        is_security_gateway=data.get("is_security_gateway"),
        security_gateway=data.get("security_gateway"),
        has_gravatar=data.get("has_gravatar"),
        gravatar_url=data.get("gravatar_url"),
        domain_age=_parse_domain_age(data.get("domain_age")),
    )


def _parse_domain_age(data: Optional[dict[str, Any]]) -> Optional[DomainAge]:
    if not data:
        return None
    return DomainAge(
        domain_name=data.get("domain_name", ""),
        risk_level=data.get("risk_level", ""),
        source=data.get("source", ""),
        created_date=data.get("created_date"),
        updated_date=data.get("updated_date"),
        expires_date=data.get("expires_date"),
        age_days=data.get("age_days"),
        registrar=data.get("registrar"),
    )


def parse_bulk_job(data: dict[str, Any]) -> BulkJob:
    """Parse a raw JSON dict into a BulkJob."""
    return BulkJob(
        id=data.get("id", ""),
        api_key_id=data.get("api_key_id", ""),
        status=data.get("status", "pending"),
        total_count=data.get("total_count", 0),
        completed_count=data.get("completed_count", 0),
        created_at=data.get("created_at", ""),
        completed_at=data.get("completed_at"),
        file_url=data.get("file_url"),
        result_url=data.get("result_url"),
        webhook_url=data.get("webhook_url"),
        livemode=data.get("livemode", True),
        started_at=data.get("started_at"),
        last_rerun_at=data.get("last_rerun_at"),
        rerun_available_at=data.get("rerun_available_at"),
        free_sample=data.get("free_sample"),
        results_locked=data.get("results_locked"),
    )


def parse_bulk_job_result(data: dict[str, Any]) -> BulkJobResult:
    """Parse a raw JSON dict into a BulkJobResult."""
    return BulkJobResult(
        email=data.get("email", ""),
        score=data.get("score", 0),
        risk=data.get("risk", "invalid"),
        smtp_check=data.get("smtp_check", "unknown"),
        is_disposable=data.get("is_disposable", False),
        is_role_account=data.get("is_role_account", False),
        is_catch_all=data.get("is_catch_all", False),
        is_free_provider=data.get("is_free_provider", False),
        spam_trap_risk=data.get("spam_trap_risk", "low"),
        domain_reputation_score=data.get("domain_reputation_score"),
        suggested_correction=data.get("suggested_correction"),
        is_locked=data.get("is_locked"),
        livemode=data.get("livemode", True),
        reason=data.get("reason") or None,
        syntax_valid=data.get("syntax_valid"),
        mx_found=data.get("mx_found"),
        is_b2b=data.get("is_b2b"),
        smtp_provider=data.get("smtp_provider"),
        is_disabled=data.get("is_disabled"),
        is_full_inbox=data.get("is_full_inbox"),
        has_sub_addressing=data.get("has_sub_addressing"),
        sub_address_base=data.get("sub_address_base"),
        has_gravatar=data.get("has_gravatar"),
        is_security_gateway=data.get("is_security_gateway"),
        security_gateway=data.get("security_gateway"),
        response_latency_ms=data.get("response_latency_ms"),
        deliverability_grade=data.get("deliverability_grade"),
        deliverability_score=data.get("deliverability_score"),
        domain_age_days=data.get("domain_age_days"),
        domain_age_risk=data.get("domain_age_risk"),
    )


def parse_bulk_job_summary(data: dict[str, Any]) -> BulkJobSummary:
    """Parse a raw JSON dict into a BulkJobSummary."""
    return BulkJobSummary(
        job_id=data.get("job_id", ""),
        total=data.get("total", 0),
        safe=data.get("safe", 0),
        risky=data.get("risky", 0),
        catchall=data.get("catchall", 0),
        invalid=data.get("invalid", 0),
        unknown=data.get("unknown", 0),
        free_sample=data.get("free_sample", False),
        results_locked=data.get("results_locked", False),
        sample=[parse_bulk_job_result(r) for r in (data.get("sample") or [])],
        livemode=data.get("livemode", True),
    )


def _parse_spf_node(data: dict[str, Any]) -> DomainAuditSPFNode:
    return DomainAuditSPFNode(
        term=data.get("term", ""),
        lookups=data.get("lookups", 0),
        domain=data.get("domain"),
        void=data.get("void", 0),
        unexpanded=data.get("unexpanded", False),
        error=data.get("error"),
        children=[_parse_spf_node(c) for c in (data.get("children") or [])],
    )


def _parse_audit_spf(data: Optional[dict[str, Any]]) -> DomainAuditSPF:
    data = data or {}
    lk = data.get("lookups")
    return DomainAuditSPF(
        status=data.get("status", "skipped"),
        record=data.get("record"),
        lookups=DomainAuditSPFLookups(
            count=lk.get("count", 0),
            limit=lk.get("limit", 0),
            void=lk.get("void", 0),
            void_limit=lk.get("void_limit", 0),
            partial=lk.get("partial", False),
        ) if lk else None,
        all=data.get("all"),
        ip4_addresses=data.get("ip4_addresses", 0),
        ip6_prefixes=data.get("ip6_prefixes", 0),
        tree=[_parse_spf_node(n) for n in (data.get("tree") or [])],
    )


def _parse_report_uris(items: Optional[List[dict[str, Any]]]) -> Optional[List[DomainAuditReportURI]]:
    if items is None:
        return None
    return [
        DomainAuditReportURI(
            uri=u.get("uri", ""),
            external=u.get("external", False),
            authorized=u.get("authorized"),
        )
        for u in items
    ]


def _parse_audit_dmarc(data: Optional[dict[str, Any]]) -> DomainAuditDMARC:
    data = data or {}
    eff = data.get("effective")
    return DomainAuditDMARC(
        status=data.get("status", "skipped"),
        record=data.get("record"),
        found_at=data.get("found_at"),
        inherited=data.get("inherited"),
        organizational_domain=data.get("organizational_domain"),
        legacy_organizational_domain=data.get("legacy_organizational_domain"),
        effective=DomainAuditDMARCEffective(
            p=eff.get("p", ""),
            sp=eff.get("sp", ""),
            np=eff.get("np", ""),
            adkim=eff.get("adkim", ""),
            aspf=eff.get("aspf", ""),
            t=eff.get("t", ""),
            applied=eff.get("applied", ""),
        ) if eff else None,
        tags=[
            DomainAuditDMARCTag(tag=t.get("tag", ""), value=t.get("value", ""), default=t.get("default", False))
            for t in (data.get("tags") or [])
        ],
        rua=_parse_report_uris(data.get("rua")),
        ruf=_parse_report_uris(data.get("ruf")),
    )


def _parse_audit_dkim(data: Optional[dict[str, Any]]) -> DomainAuditDKIM:
    data = data or {}
    return DomainAuditDKIM(
        status=data.get("status", "skipped"),
        selectors_checked=data.get("selectors_checked", 0),
        requested=list(data.get("requested") or []),
        keys=[
            DomainAuditDKIMKey(
                selector=k.get("selector", ""),
                source=k.get("source", ""),
                record=k.get("record", ""),
                key_type=k.get("key_type", ""),
                revoked=k.get("revoked", False),
                testing=k.get("testing", False),
                strict=k.get("strict", False),
                valid=k.get("valid", False),
                alias_of=k.get("alias_of"),
                bits=k.get("bits"),
                hashes=k.get("hashes"),
                services=k.get("services"),
            )
            for k in (data.get("keys") or [])
        ],
        selector_unknown=data.get("selector_unknown", False),
        wildcard=data.get("wildcard", False),
        wildcard_matched=list(data.get("wildcard_matched") or []),
    )


def parse_domain_audit(data: dict[str, Any]) -> DomainAuditReport:
    """Parse a raw JSON dict into a DomainAuditReport."""
    counts = data.get("counts") or {}
    return DomainAuditReport(
        domain=data.get("domain", ""),
        checked_at=data.get("checked_at", ""),
        status=data.get("status", ""),
        counts=DomainAuditCounts(
            critical=counts.get("critical", 0),
            warning=counts.get("warning", 0),
            info=counts.get("info", 0),
        ),
        spf=_parse_audit_spf(data.get("spf")),
        dmarc=_parse_audit_dmarc(data.get("dmarc")),
        dkim=_parse_audit_dkim(data.get("dkim")),
        incomplete=list(data.get("incomplete") or []),
        findings=[
            DomainAuditFinding(
                id=f.get("id", ""),
                check=f.get("check", ""),
                severity=f.get("severity", ""),
                title=f.get("title", ""),
                detail=f.get("detail", ""),
                fix=f.get("fix", ""),
                evidence=list(f.get("evidence") or []),
                ref=f.get("ref"),
                doc_url=f.get("doc_url"),
            )
            for f in (data.get("findings") or [])
        ],
        domain_unicode=data.get("domain_unicode"),
        livemode=data.get("livemode", True),
    )
