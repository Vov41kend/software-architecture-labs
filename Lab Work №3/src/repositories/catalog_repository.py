from __future__ import annotations

from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.models import DeviceType
from infrastructure.database import DeviceTypeORM


class SqlAlchemyCatalogRepository:
    """Репозиторий каталога типов электроники (SRP, реализация ICatalogReader)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_active_type(self, device_type_id: int) -> DeviceType | None:
        stmt = select(DeviceTypeORM).where(
            DeviceTypeORM.id == device_type_id,
            DeviceTypeORM.is_active.is_(True),
        )
        row = self._session.scalar(stmt)
        if row is None:
            return None
        return DeviceType(
            id=row.id,
            code=row.code,
            name=row.name,
            plugin_key=row.plugin_key,
            base_price=Decimal(str(row.base_price)),
            is_active=row.is_active,
            last_received_at=row.last_received_at,
        )
