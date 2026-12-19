from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any


class DeviceCondition(str, Enum):
    EXCELLENT = "EXCELLENT"
    GOOD = "GOOD"
    FAIR = "FAIR"
    BROKEN = "BROKEN"


class RequestStatus(str, Enum):
    PENDING_INSPECTION = "PENDING_INSPECTION"
    APPROVED = "APPROVED"
    PRICE_REVISION_PENDING = "PRICE_REVISION_PENDING"


class InspectionDecision(str, Enum):
    RESALE = "RESALE"
    RECYCLE = "RECYCLE"


@dataclass(frozen=True)
class DeviceType:
    id: int
    code: str
    name: str
    plugin_key: str
    base_price: Decimal
    is_active: bool = True
    last_received_at: datetime | None = None


@dataclass
class TradeInRequest:
    id: int
    customer_id: int
    device_type_id: int
    declared_condition: DeviceCondition
    estimated_price: Decimal
    status: RequestStatus
    created_at: datetime
    final_price: Decimal | None = None


@dataclass(frozen=True)
class EvaluationResult:
    final_price: Decimal
    decision: InspectionDecision


@dataclass(frozen=True)
class InspectionCommand:
    """Команда инспекции (YAGNI: только поля, нужные для UC-03/UC-04,
    без спекулятивных полей мультивалютности, филиалов или цепочек согласования)."""
    request_id: int
    inspector_id: int
    actual_condition: DeviceCondition
    checklist: dict[str, Any] = field(default_factory=dict)


@dataclass
class InspectionAct:
    request_id: int
    inspector_id: int
    actual_condition: DeviceCondition
    checklist: dict[str, Any]
    decision: InspectionDecision
    inspected_at: datetime
    id: int | None = None


@dataclass
class PriceRevision:
    request_id: int
    old_price: Decimal
    new_price: Decimal
    reason: str
    expires_at: datetime
    customer_decision: str | None = None
    id: int | None = None


@dataclass(frozen=True)
class InspectionResponse:
    request_id: int
    status: RequestStatus
    final_price: Decimal
    decision: InspectionDecision
    price_revised: bool
