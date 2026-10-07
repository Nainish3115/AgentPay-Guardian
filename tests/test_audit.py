from app.services.audit import AuditLog, InMemoryAuditStore


def test_audit_log_hash_chains_per_organization() -> None:
    audit = AuditLog(InMemoryAuditStore())
    first = audit.append("org-a", "DECISION_CREATED", "transaction", "tx-1", {"decision": "ALLOW"})
    second = audit.append("org-a", "DECISION_CREATED", "transaction", "tx-2", {"decision": "DENY"})
    other_org = audit.append("org-b", "DECISION_CREATED", "transaction", "tx-3", {"decision": "ALLOW"})

    assert second.previous_event_hash == first.event_hash
    assert other_org.previous_event_hash == ""
    assert first.event_hash != second.event_hash

