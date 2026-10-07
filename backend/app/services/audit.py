import json
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any, Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models import AuditLogRecord as DBAudit
from app.database.session import build_session_factory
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


class AuditStore(Protocol):
    def append(self, event: AuditEvent) -> None: ...
    def get_all(self, organization_id: str) -> list[AuditEvent]: ...


class InMemoryAuditStore:
    def __init__(self) -> None:
        self._events_by_org: dict[str, list[AuditEvent]] = {}

    def append(self, event: AuditEvent) -> None:
        self._events_by_org.setdefault(event.organization_id, []).append(event)

    def get_all(self, organization_id: str) -> list[AuditEvent]:
        return list(self._events_by_org.get(organization_id, []))


class PostgresAuditStore:
    def __init__(self, database_url: str | None = None) -> None:
        self.session_factory = build_session_factory(database_url)

    def append(self, event: AuditEvent) -> None:
        with self.session_factory() as session:
            db_event = DBAudit(
                organization_id=event.organization_id,
                event_type=event.event_type,
                entity_type=event.entity_type,
                entity_id=event.entity_id,
                event_hash=event.event_hash,
                previous_event_hash=event.previous_event_hash,
                payload_hash=event.payload_hash,
                timestamp=event.timestamp,
            )
            session.add(db_event)
            session.commit()

    def get_all(self, organization_id: str) -> list[AuditEvent]:
        with self.session_factory() as session:
            results = session.scalars(
                select(DBAudit).where(DBAudit.organization_id == organization_id).order_by(DBAudit.timestamp.asc())
            ).all()
            return [
                AuditEvent(
                    organization_id=db.organization_id,
                    event_type=db.event_type,
                    entity_type=db.entity_type,
                    entity_id=db.entity_id,
                    payload_hash=db.payload_hash,
                    previous_event_hash=db.previous_event_hash,
                    event_hash=db.event_hash,
                    timestamp=db.timestamp.replace(tzinfo=UTC) if db.timestamp.tzinfo is None else db.timestamp,
                )
                for db in results
            ]


from threading import Lock


class AuditLog:
    def __init__(self, store: AuditStore) -> None:
        self.store = store
        self._locks: dict[str, Lock] = {}
        self._meta_lock = Lock()

    def _get_org_lock(self, organization_id: str) -> Lock:
        with self._meta_lock:
            if organization_id not in self._locks:
                self._locks[organization_id] = Lock()
            return self._locks[organization_id]

    def append(
        self,
        organization_id: str,
        event_type: str,
        entity_type: str,
        entity_id: str,
        payload: dict[str, Any],
    ) -> AuditEvent:
        with self._get_org_lock(organization_id):
            events = self.store.get_all(organization_id)
            previous = events[-1].event_hash if events else ""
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
            self.store.append(event)
            return event

    def events(self, organization_id: str) -> list[AuditEvent]:
        return self.store.get_all(organization_id)

    def verify_chain(self, organization_id: str) -> bool:
        previous = ""
        events = self.store.get_all(organization_id)
        for event in events:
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


def get_audit_log(database_url: str | None = None) -> AuditLog:
    from app.config import get_settings
    db_url = database_url or get_settings().database_url
    if db_url.startswith("postgres"):
        store = PostgresAuditStore(db_url)
    else:
        store = InMemoryAuditStore()
    return AuditLog(store)

audit_log = get_audit_log()
