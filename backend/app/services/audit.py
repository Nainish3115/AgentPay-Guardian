import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from app.utils.canonical import stable_hash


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
        payload_hash = stable_hash(payload)
        timestamp = datetime.now(UTC)
        event_material = {
            "previous_event_hash": previous,
            "payload_hash": payload_hash,
            "event_type": event_type,
            "entity_type": entity_type,
            "entity_id": entity_id,
            "timestamp": timestamp.isoformat(),
        }
        event_hash = stable_hash(event_material)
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

    def verify_chain(self, organization_id: str) -> bool:
        previous = ""
        for event in self._events_by_org.get(organization_id, []):
            if event.previous_event_hash != previous:
                return False
            expected = stable_hash(
                {
                    "previous_event_hash": event.previous_event_hash,
                    "payload_hash": event.payload_hash,
                    "event_type": event.event_type,
                    "entity_type": event.entity_type,
                    "entity_id": event.entity_id,
                    "timestamp": event.timestamp.isoformat(),
                }
            )
            if event.event_hash != expected:
                return False
            previous = event.event_hash
        return True


audit_log = AuditLog()
