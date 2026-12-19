from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from domain.models import InspectionDecision


class InMemoryEventPublisher:
    """Локальная реализация IInspectionEventPublisher для демонстрации и тестов (DIP).
    В продакшене заменяется на RabbitMQEventPublisher (aio-pika) без изменений в InspectionAppService.
    """

    def __init__(self) -> None:
        self.published_events: list[dict[str, Any]] = []

    def publish_inspection_approved(
        self,
        request_id: int,
        final_price: Decimal,
        decision: InspectionDecision,
    ) -> None:
        self.published_events.append(
            {
                "routing_key": "inspection.approved",
                "payload": {
                    "request_id": request_id,
                    "final_price": str(final_price),
                    "decision": decision.value,
                },
            }
        )

    def publish_price_revised(
        self,
        request_id: int,
        old_price: Decimal,
        new_price: Decimal,
        expires_at: datetime,
    ) -> None:
        self.published_events.append(
            {
                "routing_key": "price.revised",
                "payload": {
                    "request_id": request_id,
                    "old_price": str(old_price),
                    "new_price": str(new_price),
                    "expires_at": expires_at.isoformat(),
                },
            }
        )
