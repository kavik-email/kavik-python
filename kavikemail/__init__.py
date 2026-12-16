"""Kavik.email API: official Python SDK.

Example::

    from kavikemail import Kavik

    kavik = Kavik("eva_...")
    result = kavik.verify("user@example.com")
    print(result.data.risk, result.data.score)
"""

from .client import Kavik
from .errors import (
    AuthenticationError,
    DailyLimitError,
    KavikError,
    LiveKeyRequiredError,
    NotFoundError,
    QuotaExceededError,
    RateLimitError,
    WebhookSignatureError,
)
from .models import (
    Account,
    BatchResult,
    BlacklistEntry,
    BlacklistResult,
    BulkJob,
    BulkJobCompletedEvent,
    BulkJobControlResult,
    BulkJobResult,
    BulkJobSummary,
    DKIMResult,
    DMARCResult,
    DomainAge,
    DomainAuditCounts,
    DomainAuditDKIM,
    DomainAuditDKIMKey,
    DomainAuditDMARC,
    DomainAuditDMARCEffective,
    DomainAuditDMARCTag,
    DomainAuditFinding,
    DomainAuditReport,
    DomainAuditReportURI,
    DomainAuditSPF,
    DomainAuditSPFLookups,
    DomainAuditSPFNode,
    DomainAuth,
    DomainDeliverability,
    KavikResponse,
    RateLimitInfo,
    SandboxLimits,
    SPFResult,
    VerificationResult,
    WebhookSummary,
)
from .webhook import parse_webhook_event, verify_webhook_signature

__all__ = [
    # Client
    "Kavik",
    # Models
    "Account",
    "BatchResult",
    "BlacklistEntry",
    "BlacklistResult",
    "BulkJob",
    "BulkJobCompletedEvent",
    "BulkJobControlResult",
    "BulkJobResult",
    "BulkJobSummary",
    "DKIMResult",
    "DMARCResult",
    "DomainAge",
    "DomainAuditCounts",
    "DomainAuditDKIM",
    "DomainAuditDKIMKey",
    "DomainAuditDMARC",
    "DomainAuditDMARCEffective",
    "DomainAuditDMARCTag",
    "DomainAuditFinding",
    "DomainAuditReport",
    "DomainAuditReportURI",
    "DomainAuditSPF",
    "DomainAuditSPFLookups",
    "DomainAuditSPFNode",
    "DomainAuth",
    "DomainDeliverability",
    "KavikResponse",
    "RateLimitInfo",
    "SandboxLimits",
    "SPFResult",
    "VerificationResult",
    "WebhookSummary",
    # Errors
    "AuthenticationError",
    "DailyLimitError",
    "KavikError",
    "LiveKeyRequiredError",
    "NotFoundError",
    "QuotaExceededError",
    "RateLimitError",
    "WebhookSignatureError",
    # Webhook utilities
    "parse_webhook_event",
    "verify_webhook_signature",
]
