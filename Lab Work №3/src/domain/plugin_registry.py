from __future__ import annotations

from typing import Any

from domain.interfaces import ICatalogReader, IDeviceRulePlugin
from domain.models import DeviceCondition, EvaluationResult


class CatalogPluginRegistry:
    """Микроядро системы: хранит реестр плагинов и делегирует оценку нужному плагину (SRP, OCP, DIP)."""

    def __init__(self, catalog_repo: ICatalogReader) -> None:
        self._catalog_repo = catalog_repo
        self._plugins: dict[str, IDeviceRulePlugin] = {}

    def register(self, plugin: IDeviceRulePlugin) -> None:
        """OCP: новые типы электроники подключаются регистрацией плагина без правки кода ядра."""
        self._plugins[plugin.plugin_key] = plugin

    def evaluate_device(
        self,
        device_type_id: int,
        actual_condition: DeviceCondition,
        checklist: dict[str, Any],
    ) -> EvaluationResult:
        device_type = self._catalog_repo.get_active_type(device_type_id)
        if device_type is None:
            raise ValueError(f"Активный тип устройства с id={device_type_id} не найден")

        plugin = self._plugins.get(device_type.plugin_key)
        if plugin is None:
            raise KeyError(f"Плагин '{device_type.plugin_key}' не зарегистрирован")

        return plugin.evaluate(
            base_price=device_type.base_price,
            actual_condition=actual_condition,
            checklist=checklist,
        )
