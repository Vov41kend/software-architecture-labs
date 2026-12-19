from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

from domain.models import DeviceCondition, EvaluationResult, InspectionDecision

# KISS: простая и прозрачная таблица коэффициентов вместо сложного движка правил
CONDITION_MULTIPLIERS: dict[DeviceCondition, Decimal] = {
    DeviceCondition.EXCELLENT: Decimal("1.00"),
    DeviceCondition.GOOD: Decimal("0.80"),
    DeviceCondition.FAIR: Decimal("0.55"),
    DeviceCondition.BROKEN: Decimal("0.00"),
}


class BaseDeviceRulePlugin(ABC):
    """Базовый класс плагинов правил оценки (DRY + LSP)."""

    @property
    @abstractmethod
    def plugin_key(self) -> str:
        raise NotImplementedError

    def _calculate_price(
        self,
        base_price: Decimal,
        actual_condition: DeviceCondition,
        penalty: Decimal = Decimal("0.00"),
    ) -> Decimal:
        """DRY: единый расчёт цены с коэффициентом состояния, штрафом и защитой от отрицательной суммы."""
        multiplier = CONDITION_MULTIPLIERS[actual_condition]
        raw_price = base_price * multiplier - penalty
        clamped = max(Decimal("0.00"), raw_price)
        return clamped.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @abstractmethod
    def evaluate(
        self,
        base_price: Decimal,
        actual_condition: DeviceCondition,
        checklist: dict[str, Any],
    ) -> EvaluationResult:
        raise NotImplementedError


class SmartphoneRulePlugin(BaseDeviceRulePlugin):
    """Плагин правил проверки смартфонов (LSP: полностью соблюдает контракт BaseDeviceRulePlugin)."""

    @property
    def plugin_key(self) -> str:
        return "smartphone"

    def evaluate(
        self,
        base_price: Decimal,
        actual_condition: DeviceCondition,
        checklist: dict[str, Any],
    ) -> EvaluationResult:
        if actual_condition == DeviceCondition.BROKEN or not checklist.get("turns_on", True):
            return EvaluationResult(
                final_price=Decimal("0.00"),
                decision=InspectionDecision.RECYCLE,
            )

        penalty = Decimal("0.00")
        if checklist.get("screen_cracked", False):
            penalty += base_price * Decimal("0.25")
        if checklist.get("battery_health", 100) < 80:
            penalty += base_price * Decimal("0.10")

        final_price = self._calculate_price(base_price, actual_condition, penalty)
        decision = (
            InspectionDecision.RESALE
            if final_price > Decimal("0.00")
            else InspectionDecision.RECYCLE
        )
        return EvaluationResult(final_price=final_price, decision=decision)


class CameraRulePlugin(BaseDeviceRulePlugin):
    """Плагин правил проверки фотоаппаратов (OCP: добавляется без правки ядра)."""

    @property
    def plugin_key(self) -> str:
        return "camera"

    def evaluate(
        self,
        base_price: Decimal,
        actual_condition: DeviceCondition,
        checklist: dict[str, Any],
    ) -> EvaluationResult:
        if actual_condition == DeviceCondition.BROKEN or checklist.get("sensor_damaged", False):
            return EvaluationResult(
                final_price=Decimal("0.00"),
                decision=InspectionDecision.RECYCLE,
            )

        penalty = Decimal("0.00")
        if checklist.get("shutter_count", 0) > 50_000:
            penalty += base_price * Decimal("0.15")
        if checklist.get("lens_scratched", False):
            penalty += base_price * Decimal("0.20")

        final_price = self._calculate_price(base_price, actual_condition, penalty)
        decision = (
            InspectionDecision.RESALE
            if final_price > Decimal("0.00")
            else InspectionDecision.RECYCLE
        )
        return EvaluationResult(final_price=final_price, decision=decision)
