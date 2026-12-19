from __future__ import annotations

from datetime import datetime, timedelta, timezone

from domain.interfaces import IInspectionEventPublisher, ITradeInRepository
from domain.models import (
    InspectionAct,
    InspectionCommand,
    InspectionResponse,
    PriceRevision,
    RequestStatus,
)
from domain.plugin_registry import CatalogPluginRegistry


class InspectionAppService:
    """Служба приложения для сценария инспекции UC-03 [FR-03] и пересмотра цены UC-04 [FR-04].
    Соблюдает SRP (только оркестрация сценария) и DIP (зависит от абстракций, а не БД/RabbitMQ).
    """

    PRICE_REVISION_TTL_HOURS = 72

    def __init__(
        self,
        tradein_repo: ITradeInRepository,
        plugin_registry: CatalogPluginRegistry,
        event_publisher: IInspectionEventPublisher,
    ) -> None:
        self._tradein_repo = tradein_repo
        self._plugin_registry = plugin_registry
        self._event_publisher = event_publisher

    def conduct_inspection(self, cmd: InspectionCommand) -> InspectionResponse:
        request = self._tradein_repo.get_request_by_id(cmd.request_id)
        if request is None:
            raise ValueError(f"Заявка id={cmd.request_id} не найдена")

        evaluation = self._plugin_registry.evaluate_device(
            device_type_id=request.device_type_id,
            actual_condition=cmd.actual_condition,
            checklist=cmd.checklist,
        )

        now = datetime.now(timezone.utc)
        act = InspectionAct(
            request_id=request.id,
            inspector_id=cmd.inspector_id,
            actual_condition=cmd.actual_condition,
            checklist=cmd.checklist,
            decision=evaluation.decision,
            inspected_at=now,
        )
        self._tradein_repo.save_inspection_act(act)

        # Ветка alt из диаграммы последовательности:
        # 1) Состояние совпало с заявленным и цена не снизилась -> APPROVED
        # 2) Состояние отличается от заявленного -> пересмотр цены (FR-04)
        if cmd.actual_condition == request.declared_condition and evaluation.final_price >= request.estimated_price:
            self._tradein_repo.update_request_status(
                request_id=request.id,
                status=RequestStatus.APPROVED,
                final_price=evaluation.final_price,
            )
            self._event_publisher.publish_inspection_approved(
                request_id=request.id,
                final_price=evaluation.final_price,
                decision=evaluation.decision,
            )
            return InspectionResponse(
                request_id=request.id,
                status=RequestStatus.APPROVED,
                final_price=evaluation.final_price,
                decision=evaluation.decision,
                price_revised=False,
            )

        expires_at = now + timedelta(hours=self.PRICE_REVISION_TTL_HOURS)
        revision = PriceRevision(
            request_id=request.id,
            old_price=request.estimated_price,
            new_price=evaluation.final_price,
            reason=(
                f"Фактическое состояние ({cmd.actual_condition.value}) или чек-лист "
                f"отличаются от заявленного ({request.declared_condition.value})"
            ),
            expires_at=expires_at,
        )
        self._tradein_repo.save_price_revision(revision)
        self._tradein_repo.update_request_status(
            request_id=request.id,
            status=RequestStatus.PRICE_REVISION_PENDING,
            final_price=evaluation.final_price,
        )
        self._event_publisher.publish_price_revised(
            request_id=request.id,
            old_price=request.estimated_price,
            new_price=evaluation.final_price,
            expires_at=expires_at,
        )
        return InspectionResponse(
            request_id=request.id,
            status=RequestStatus.PRICE_REVISION_PENDING,
            final_price=evaluation.final_price,
            decision=evaluation.decision,
            price_revised=True,
        )
