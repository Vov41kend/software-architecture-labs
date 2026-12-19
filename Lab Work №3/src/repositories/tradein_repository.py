from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from domain.models import (
    DeviceCondition,
    InspectionAct,
    PriceRevision,
    RequestStatus,
    TradeInRequest,
)
from infrastructure.database import InspectionActORM, PriceRevisionORM, TradeInRequestORM


class SqlAlchemyTradeInRepository:
    """Репозиторий заявок, актов инспекции и пересмотров цены (SRP, реализация ITradeInRepository)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def get_request_by_id(self, request_id: int) -> TradeInRequest | None:
        row = self._session.get(TradeInRequestORM, request_id)
        if row is None:
            return None
        return self._to_domain(row)

    def save_inspection_act(self, act: InspectionAct) -> InspectionAct:
        orm_act = InspectionActORM(
            request_id=act.request_id,
            inspector_id=act.inspector_id,
            actual_condition=act.actual_condition.value,
            checklist_json=act.checklist,
            decision=act.decision.value,
            inspected_at=act.inspected_at,
        )
        self._session.add(orm_act)
        self._session.commit()
        self._session.refresh(orm_act)
        act.id = orm_act.id
        return act

    def save_price_revision(self, revision: PriceRevision) -> PriceRevision:
        orm_rev = PriceRevisionORM(
            request_id=revision.request_id,
            old_price=revision.old_price,
            new_price=revision.new_price,
            reason=revision.reason,
            customer_decision=revision.customer_decision,
            expires_at=revision.expires_at,
        )
        self._session.add(orm_rev)
        self._session.commit()
        self._session.refresh(orm_rev)
        revision.id = orm_rev.id
        return revision

    def update_request_status(
        self,
        request_id: int,
        status: RequestStatus,
        final_price: Decimal,
    ) -> TradeInRequest:
        row = self._session.get(TradeInRequestORM, request_id)
        if row is None:
            raise ValueError(f"Заявка id={request_id} не найдена")
        row.status = status.value
        row.final_price = final_price
        self._session.commit()
        self._session.refresh(row)
        return self._to_domain(row)

    @staticmethod
    def _to_domain(row: TradeInRequestORM) -> TradeInRequest:
        return TradeInRequest(
            id=row.id,
            customer_id=row.customer_id,
            device_type_id=row.device_type_id,
            declared_condition=DeviceCondition(row.declared_condition),
            estimated_price=Decimal(str(row.estimated_price)),
            final_price=Decimal(str(row.final_price)) if row.final_price is not None else None,
            status=RequestStatus(row.status),
            created_at=row.created_at,
        )
