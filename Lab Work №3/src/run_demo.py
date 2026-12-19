from __future__ import annotations

import json
import warnings
from datetime import datetime, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.exc import SAWarning

from infrastructure.database import (
    CustomerORM,
    DeviceTypeORM,
    TradeInRequestORM,
    create_session_factory,
)
from main import create_app

warnings.filterwarnings("ignore", category=SAWarning)


def seed_demo_data(session) -> tuple[int, int]:
    now = datetime.now(timezone.utc)
    customer = CustomerORM(
        phone="+79990001122",
        email="client@example.com",
        full_name="Иван Петров",
        created_at=now,
    )
    phone_type = DeviceTypeORM(
        code="IPHONE_14",
        name="Apple iPhone 14 128GB",
        plugin_key="smartphone",
        base_price=Decimal("40000.00"),
        last_received_at=now,
        is_active=True,
    )
    camera_type = DeviceTypeORM(
        code="SONY_A6400",
        name="Sony Alpha a6400",
        plugin_key="camera",
        base_price=Decimal("60000.00"),
        last_received_at=now,
        is_active=True,
    )
    session.add_all([customer, phone_type, camera_type])
    session.flush()

    req_match = TradeInRequestORM(
        customer_id=customer.id,
        device_type_id=phone_type.id,
        declared_condition="GOOD",
        estimated_price=Decimal("32000.00"),
        status="PENDING_INSPECTION",
        created_at=now,
    )
    req_mismatch = TradeInRequestORM(
        customer_id=customer.id,
        device_type_id=camera_type.id,
        declared_condition="EXCELLENT",
        estimated_price=Decimal("60000.00"),
        status="PENDING_INSPECTION",
        created_at=now,
    )
    session.add_all([req_match, req_mismatch])
    session.commit()
    return req_match.id, req_mismatch.id


def main() -> None:
    session_factory = create_session_factory("sqlite:///:memory:")
    session = session_factory()
    req_ok_id, req_revise_id = seed_demo_data(session)

    app, publisher = create_app(session)
    client = TestClient(app)

    print("=== Сценарий 1: Состояние совпало с заявленным (APPROVED) ===")
    resp1 = client.post(
        "/api/inspections",
        json={
            "request_id": req_ok_id,
            "inspector_id": 101,
            "actual_condition": "GOOD",
            "checklist": {"turns_on": True, "screen_cracked": False, "battery_health": 91},
        },
    )
    print(f"HTTP {resp1.status_code}:", json.dumps(resp1.json(), ensure_ascii=False))

    print("\n=== Сценарий 2: Состояние хуже заявленного — пересмотр цены (FR-04) ===")
    resp2 = client.post(
        "/api/inspections",
        json={
            "request_id": req_revise_id,
            "inspector_id": 101,
            "actual_condition": "FAIR",
            "checklist": {"sensor_damaged": False, "shutter_count": 62000, "lens_scratched": False},
        },
    )
    print(f"HTTP {resp2.status_code}:", json.dumps(resp2.json(), ensure_ascii=False))

    print("\n=== Опубликованные события в брокер (RabbitMQ / InMemory) ===")
    print(json.dumps(publisher.published_events, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
