from __future__ import annotations

from decimal import Decimal
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from domain.models import DeviceCondition, InspectionCommand, InspectionDecision, RequestStatus
from services.inspection_service import InspectionAppService


class SubmitInspectionRequest(BaseModel):
    request_id: int = Field(..., gt=0)
    inspector_id: int = Field(..., gt=0)
    actual_condition: DeviceCondition
    checklist: dict[str, Any] = Field(default_factory=dict)


class SubmitInspectionResponse(BaseModel):
    request_id: int
    status: RequestStatus
    final_price: Decimal
    decision: InspectionDecision
    price_revised: bool


def build_inspection_router(service: InspectionAppService) -> APIRouter:
    """InspectionController (SRP: только разбор HTTP-запросов, валидация DTO и коды ответа)."""
    router = APIRouter(prefix="/api/inspections", tags=["Inspections"])

    @router.post("", response_model=SubmitInspectionResponse)
    def submit_inspection(payload: SubmitInspectionRequest) -> SubmitInspectionResponse:
        cmd = InspectionCommand(
            request_id=payload.request_id,
            inspector_id=payload.inspector_id,
            actual_condition=payload.actual_condition,
            checklist=payload.checklist,
        )
        try:
            result = service.conduct_inspection(cmd)
        except (ValueError, KeyError) as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        return SubmitInspectionResponse(
            request_id=result.request_id,
            status=result.status,
            final_price=result.final_price,
            decision=result.decision,
            price_revised=result.price_revised,
        )

    return router
