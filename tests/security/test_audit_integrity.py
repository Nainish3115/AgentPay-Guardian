import pytest
from app.services.audit import AuditLog, InMemoryAuditStore


def test_audit_hash_chain_tampering_payload_modification_detected():
    store = InMemoryAuditStore()
    audit = AuditLog(store)
    org_id = "org-test-audit"

    audit.append(org_id, "TX_1", "tx", "id-1", {"amount": 100})
    audit.append(org_id, "TX_2", "tx", "id-2", {"amount": 200})
    audit.append(org_id, "TX_3", "tx", "id-3", {"amount": 300})

    # Baseline: Chain verifies True
    assert audit.verify_chain(org_id) is True

    # Adversary modifies payload hash of middle event
    events = store.get_all(org_id)
    events[1].payload_hash = "tampered_payload_hash"

    # Integrity verification must fail
    assert audit.verify_chain(org_id) is False


def test_audit_hash_chain_tampering_event_reordering_detected():
    store = InMemoryAuditStore()
    audit = AuditLog(store)
    org_id = "org-test-reorder"

    audit.append(org_id, "TX_1", "tx", "id-1", {"amount": 100})
    audit.append(org_id, "TX_2", "tx", "id-2", {"amount": 200})
    audit.append(org_id, "TX_3", "tx", "id-3", {"amount": 300})

    assert audit.verify_chain(org_id) is True

    # Reorder events in store
    store._events_by_org[org_id][1], store._events_by_org[org_id][2] = (
        store._events_by_org[org_id][2],
        store._events_by_org[org_id][1],
    )

    assert audit.verify_chain(org_id) is False


def test_audit_hash_chain_tampering_event_deletion_detected():
    store = InMemoryAuditStore()
    audit = AuditLog(store)
    org_id = "org-test-delete"

    audit.append(org_id, "TX_1", "tx", "id-1", {"amount": 100})
    audit.append(org_id, "TX_2", "tx", "id-2", {"amount": 200})
    audit.append(org_id, "TX_3", "tx", "id-3", {"amount": 300})

    assert audit.verify_chain(org_id) is True

    # Delete middle event
    del store._events_by_org[org_id][1]

    # Chain continuity is broken
    assert audit.verify_chain(org_id) is False


def test_audit_hash_chain_cross_tenant_isolation():
    store = InMemoryAuditStore()
    audit = AuditLog(store)

    audit.append("tenant-alpha", "TX_1", "tx", "id-1", {"amount": 100})
    audit.append("tenant-beta", "TX_2", "tx", "id-2", {"amount": 200})

    # Tampering alpha does not affect beta
    store._events_by_org["tenant-alpha"][0].payload_hash = "corrupted"

    assert audit.verify_chain("tenant-alpha") is False
    assert audit.verify_chain("tenant-beta") is True
