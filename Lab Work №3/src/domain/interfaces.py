from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Protocol

from domain.models import (
    DeviceCondition,
    DeviceType,
    EvaluationResult,
    InspectionAct,
    InspectionDecision,
    PriceRevision,
    RequestStatus,
    TradeInRequest,
)


class IDeviceRulePlugin(Protocol):
    """Контракт подключаемого плагина оценки и проверки конкретного типа электроники (OCP, LSP)."""

    @property
    def plugin_key(self) -> str: ...

    def evaluate(
        self,
        base_price: Decimal,
        actual_condition: DeviceCondition,
        checklist: dict[str, Any],
    ) -> EvaluationResult: ...


class ICatalogReader(Protocol):
    """Узкий интерфейс чтения активных типов электроники из каталога (ISP)."""

    def get_active_type(self, device_type_id: int) -> DeviceType | None: ...


class ITradeInRepository(Protocol):
    """Узкий интерфейс доступа к заявкам, актам инспекции и пересмотрам цены (ISP)."""

    def get_request_by_id(self, request_id: int) -> TradeInRequest | None: ...

    def save_inspection_act(self, act: InspectionAct) -> InspectionAct: ...

    def save_price_revision(self, revision: PriceRevision) -> PriceRevision: ...

    def update_request_status(
        self,
        request_id: int,
        status: RequestStatus,
        final_price: Decimal,
    ) -> TradeInRequest: ...


class IInspectionEventPublisher(Protocol):
    """Узкий интерфейс публикации событий инспекции в брокер сообщений (ISP, DIP)."""

    def publish_inspection_approved(
        self,
        request_id: int,
        final_price: Decimal,
        decision: InspectionDecision,
    ) -> None: ...

    def publish_price_revised(
        self,
        request_id: int,
        old_price: Decimal,
        new_price: Decimal,
        expires_at: datetime,
    ) -> None: ...
