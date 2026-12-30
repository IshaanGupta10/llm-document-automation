"""Schema and business-rule validation for extracted certificate records."""
from datetime import date

REQUIRED = ["supplier_name", "certificate_id", "jurisdiction", "expiry_date"]
# Example jurisdiction codes (US states used in the synthetic samples).
KNOWN_JURISDICTIONS = {"CA", "TX", "NY", "WA", "IL", "OH", "PA", "FL", "GA", "NC"}

def _parse_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None

def validate_record(record, today=None):
    """Return (status, issues). status is 'ok' or 'needs_review'."""
    today = today or date.today()
    issues = []
    for field in REQUIRED:
        if not record.get(field):
            issues.append(f"missing:{field}")
    issue = _parse_date(record.get("issue_date")) if record.get("issue_date") else None
    expiry = _parse_date(record.get("expiry_date")) if record.get("expiry_date") else None
    if record.get("issue_date") and issue is None:
        issues.append("invalid_date:issue_date")
    if record.get("expiry_date") and expiry is None:
        issues.append("invalid_date:expiry_date")
    if issue and expiry and expiry <= issue:
        issues.append("expiry_not_after_issue")
    if expiry and expiry < today:
        issues.append("expired")
    jurisdiction = (record.get("jurisdiction") or "").strip().upper()
    if jurisdiction and jurisdiction not in KNOWN_JURISDICTIONS:
        issues.append(f"unknown_jurisdiction:{jurisdiction}")
    if record.get("verified") is not True:
        issues.append("not_verified")
    return ("ok" if not issues else "needs_review"), issues
