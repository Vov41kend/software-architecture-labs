from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy.orm import Session

from api.inspection_controller import build_inspection_router
from domain.plugin_registry import CatalogPluginRegistry
from domain.plugins import CameraRulePlugin, SmartphoneRulePlugin
from infrastructure.event_publisher import InMemoryEventPublisher
from repositories.catalog_repository import SqlAlchemyCatalogRepository
from repositories.tradein_repository import SqlAlchemyTradeInRepository
from services.inspection_service import InspectionAppService


def create_app(
    session: Session,
    event_publisher: InMemoryEventPublisher | None = None,
) -> tuple[FastAPI, InMemoryEventPublisher]:
    """Composition Root: собирает зависимости через интерфейсы (DIP) и регистрирует плагины (OCP)."""
    publisher = event_publisher or InMemoryEventPublisher()
    catalog_repo = SqlAlchemyCatalogRepository(session)
    tradein_repo = SqlAlchemyTradeInRepository(session)

    plugin_registry = CatalogPluginRegistry(catalog_repo)
    plugin_registry.register(SmartphoneRulePlugin())
    plugin_registry.register(CameraRulePlugin())

    inspection_service = InspectionAppService(
        tradein_repo=tradein_repo,
        plugin_registry=plugin_registry,
        event_publisher=publisher,
    )

    app = FastAPI(title="Core Trade-In API — UC-03 [FR-03] / UC-04 [FR-04]")
    app.include_router(build_inspection_router(inspection_service))
    return app, publisher
