import hashlib
import json
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any


@dataclass
class AuditEvent:
    organization_id: str
    event_type: str
    entity_type: str
    entity_id: str
    payload_hash: str
    previous_event_hash: str
    event_hash: str
    timestamp: datetime


class AuditLog:
    def __init__(self) -> None:
        self._events_by_org: dict[str, list[AuditEvent]] = {}

    def append(
        self,
        organization_id: str,
        event_type: str,
        entity_type: str,
        entity_id: str,
        payload: dict[str, Any],
    ) -> AuditEvent:
        previous = self._events_by_org.get(organization_id, [])[-1].event_hash if self._events_by_org.get(organization_id) else ""
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        payload_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        timestamp = datetime.now(UTC)
        event_material = f"{previous}:{payload_hash}:{event_type}:{entity_type}:{entity_id}:{timestamp.isoformat()}"
        event_hash = hashlib.sha256(event_material.encode("utf-8")).hexdigest()
        event = AuditEvent(
            organization_id=organization_id,
            event_type=event_type,
            entity_type=entity_type,
            entity_id=entity_id,
            payload_hash=payload_hash,
            previous_event_hash=previous,
            event_hash=event_hash,
            timestamp=timestamp,
        )
        self._events_by_org.setdefault(organization_id, []).append(event)
        return event

    def events(self, organization_id: str) -> list[AuditEvent]:
        return list(self._events_by_org.get(organization_id, []))


audit_log = AuditLog()

