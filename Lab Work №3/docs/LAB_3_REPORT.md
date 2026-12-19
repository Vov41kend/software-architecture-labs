# Лабораторная работа №3. Принципы проектирования на уровне методов и классов

## Титульный блок

| Поле | Значение |
|---|---|
| **Учащийся** | Емельянов Владимир Александрович |
| **Группа** | РИС-23-4 |
| **Вариант** | №8 — Система скупки и переработки электроники |
| **Ссылка на работу №1** | Не выполнялась (требования, акторы, FR и NFR зафиксированы в [readme.md](https://github.com/Vov41kend/software-architecture-labs/blob/lab-0-init/readme.md)) |
| **Ссылка на работу №2** | [Отчёт ЛР №2 (C4 model)](https://github.com/Vov41kend/software-architecture-labs/blob/lab-2/Lab%20Work%20%E2%84%962/docs/LAB_2_REPORT.md) |
| **Хранилище** | https://github.com/Vov41kend/software-architecture-labs |
| **Выбранный вариант использования** | UC-03 [FR-03] Провести инспекцию по правилам типа (с веткой пересмотра цены UC-04 [FR-04]) |

**Тема:** Использование принципов проектирования на уровне методов и классов.

**Цель:** Получить опыт проектирования и реализации модулей с использованием принципов KISS, YAGNI, DRY, SOLID и других.

---

## Краткое описание выбранного варианта использования

Для сквозной реализации выбран сценарий **UC-03 [FR-03] «Провести инспекцию по правилам типа»** с альтернативной веткой **UC-04 [FR-04] «Пересмотр ценового предложения»**. Это самый насыщенный бизнес-логикой сценарий системы: после приёмки устройства инспектор вводит фактическое состояние и результаты чек-листа, ядро системы подбирает изолированный плагин правил для конкретного типа техники, пересчитывает цену и определяет дальнейшую судьбу устройства (перепродажа или утилизация). Если фактическое состояние совпадает с заявленным — заявка одобряется, иначе фиксируется пересмотр цены с окном подтверждения 72 часа и публикацией события на уведомление клиента. В сценарии участвуют 7 компонентов контейнера `Core Trade-In API`: контроллер, служба приложения, реестр плагинов, модули правил, два репозитория и публикатор событий.

---

## Оглавление

1. [Диаграмма контейнеров](#1-диаграмма-контейнеров)
2. [Диаграмма компонентов](#2-диаграмма-компонентов)
3. [Диаграмма последовательности](#3-диаграмма-последовательности)
4. [Модель базы данных](#4-модель-базы-данных)
5. [Применение основных принципов разработки](#5-применение-основных-принципов-разработки)
6. [Подтверждение сборки и запуска кода](#6-подтверждение-сборки-и-запуска-кода)

---

## 1. Диаграмма контейнеров

Ниже представлена диаграмма контейнеров (C4-L2) из лабораторной работы №2 с явным выделением контейнера, для которого реализован программный код (исходник: [02-containers-highlighted.puml](../src/diagrams/02-containers-highlighted.puml)).

![Диаграмма контейнеров](./c4/02-containers-highlighted.png)

**Детализируемый контейнер:** `Core Trade-In API` (`Python 3.12 / FastAPI`) — микроядро системы с подключаемыми плагинами правил оценки и инспекции.

---

## 2. Диаграмма компонентов

На диаграмме компонентов (C4-L3) контейнера `Core Trade-In API` выделены 7 компонентов, участвующих в реализации сквозного среза `UC-03 [FR-03]` / `UC-04 [FR-04]` (исходник: [03-components-highlighted.puml](../src/diagrams/03-components-highlighted.puml)).

![Диаграмма компонентов](./c4/03-components-highlighted.png)

| № | Компонент | Роль | Функциональное требование | Файл с кодом |
|---|---|---|---|---|
| [1] | `InspectionController` | Controller (FastAPI Router) | FR-03 | `Lab Work №3/src/api/inspection_controller.py` |
| [2] | `InspectionAppService` | Application Service | FR-03, FR-04, FR-06 | `Lab Work №3/src/services/inspection_service.py` |
| [3] | `CatalogPluginRegistry` | Domain Microkernel | FR-03, FR-07 | `Lab Work №3/src/domain/plugin_registry.py` |
| [4] | `DeviceRulePlugins` | Domain Plugins | FR-03, FR-07 | `Lab Work №3/src/domain/plugins.py` |
| [5] | `CatalogRepository` | Repository (SQLAlchemy ORM) | FR-07 | `Lab Work №3/src/repositories/catalog_repository.py` |
| [6] | `TradeInRepository` | Repository (SQLAlchemy ORM) | FR-03, FR-04 | `Lab Work №3/src/repositories/tradein_repository.py` |
| [7] | `EventPublisher` | Message Publisher | FR-04, FR-06 | `Lab Work №3/src/infrastructure/event_publisher.py` |

---

## 3. Диаграмма последовательности

Ниже показан полный жизненный цикл HTTP-запроса для сценария **UC-03 [FR-03] «Провести инспекцию по правилам типа»** через действительные компоненты C4-L3 с указанием методов, параметров и ветвления `alt` для пересмотра цены **FR-04** (исходник: [sequence.mmd](../src/diagrams/sequence.mmd)).

```mermaid
sequenceDiagram
    autonumber
    actor Inspector as Web SPA (Инспектор)
    participant Ctrl as InspectionController
    participant Svc as InspectionAppService
    participant Reg as CatalogPluginRegistry
    participant Plugin as DeviceRulePlugins
    participant CatRepo as CatalogRepository
    participant TrRepo as TradeInRepository
    participant DB as Main Database (PostgreSQL 16)
    participant Pub as EventPublisher
    participant Broker as Message Broker (RabbitMQ 3.13)

    Inspector->>Ctrl: POST /api/inspections submit_inspection(request_id, inspector_id, actual_condition, checklist)
    Ctrl->>Svc: conduct_inspection(cmd: InspectionCommand)

    Svc->>TrRepo: get_request_by_id(request_id)
    TrRepo->>DB: SELECT * FROM trade_in_requests WHERE id = request_id
    DB-->>TrRepo: request_row
    TrRepo-->>Svc: TradeInRequest

    Svc->>Reg: evaluate_device(device_type_id, actual_condition, checklist)
    Reg->>CatRepo: get_active_type(device_type_id)
    CatRepo->>DB: SELECT * FROM device_types WHERE id = device_type_id AND is_active = true
    DB-->>CatRepo: device_type_row
    CatRepo-->>Reg: DeviceType

    Reg->>Plugin: evaluate(base_price, actual_condition, checklist)
    Plugin-->>Reg: EvaluationResult(final_price, decision)
    Reg-->>Svc: EvaluationResult(final_price, decision)

    Svc->>TrRepo: save_inspection_act(act: InspectionAct)
    TrRepo->>DB: INSERT INTO inspection_acts (...)
    DB-->>TrRepo: act_id
    TrRepo-->>Svc: InspectionAct

    alt actual_condition == request.declared_condition (цена подтверждена)
        Svc->>TrRepo: update_request_status(request_id, "APPROVED", final_price)
        TrRepo->>DB: UPDATE trade_in_requests SET status='APPROVED', final_price=...
        DB-->>TrRepo: rows_affected=1
        TrRepo-->>Svc: TradeInRequest

        Svc->>Pub: publish_inspection_approved(request_id, final_price, decision)
        Pub->>Broker: publish(routing_key="inspection.approved", payload)
        Broker-->>Pub: ack
        Pub-->>Svc: None

        Svc-->>Ctrl: InspectionResponse(status="APPROVED", final_price, decision)
        Ctrl-->>Inspector: 200 OK (status="APPROVED", final_price, decision)
    else actual_condition != request.declared_condition (пересмотр цены — FR-04)
        Svc->>TrRepo: save_price_revision(revision: PriceRevision)
        TrRepo->>DB: INSERT INTO price_revisions (...)
        DB-->>TrRepo: revision_id
        TrRepo-->>Svc: PriceRevision

        Svc->>TrRepo: update_request_status(request_id, "PRICE_REVISION_PENDING", final_price)
        TrRepo->>DB: UPDATE trade_in_requests SET status='PRICE_REVISION_PENDING', final_price=...
        DB-->>TrRepo: rows_affected=1
        TrRepo-->>Svc: TradeInRequest

        Svc->>Pub: publish_price_revised(request_id, old_price, new_price, expires_at)
        Pub->>Broker: publish(routing_key="price.revised", payload)
        Broker-->>Pub: ack
        Pub-->>Svc: None

        Svc-->>Ctrl: InspectionResponse(status="PRICE_REVISION_PENDING", final_price, decision)
        Ctrl-->>Inspector: 200 OK (status="PRICE_REVISION_PENDING", final_price, decision)
    end
```

**Пояснения к сценарию:**

Инспектор из веб-интерфейса отправляет `POST /api/inspections` в `InspectionController`, который валидирует входные данные и передаёт команду в `InspectionAppService`. Служба загружает заявку через `TradeInRepository`, после чего обращается к микроядру `CatalogPluginRegistry`: реестр получает активный тип устройства из `CatalogRepository` и вызывает нужный плагин из `DeviceRulePlugins` для расчёта итоговой цены и решения (`RESALE` / `RECYCLE`). После сохранения акта инспекции в БД срабатывает точка ветвления `alt`: если фактическое состояние совпадает с заявленным и цена не снизилась, заявка получает статус `APPROVED` и в брокер уходит событие `inspection.approved`; если выявлено расхождение, создаётся запись `PriceRevision` (FR-04), статус меняется на `PRICE_REVISION_PENDING` и публикуется событие `price.revised` для уведомления клиента. В обоих случаях контроллер возвращает клиенту ответ `200 OK` с итоговым статусом, рассчитанной ценой, решением и флагом пересмотра цены.

---

## 4. Модель базы данных

Ниже приведена ER-диаграмма хранилища данных в нотации Crow's Foot (исходник: [erd.mmd](../src/diagrams/erd.mmd)). В модели описано 6 сущностей с типами атрибутов, первичными (`PK`), внешними (`FK`) и уникальными (`UK`) ключами, а также ограничениями обязательности (`NOT NULL` / `NULLABLE`).

```mermaid
erDiagram
    CUSTOMERS {
        int id PK "NOT NULL"
        varchar phone UK "NOT NULL, UNIQUE"
        varchar email UK "NOT NULL, UNIQUE"
        varchar full_name "NOT NULL"
        timestamp created_at "NOT NULL"
    }

    DEVICE_TYPES {
        int id PK "NOT NULL"
        varchar code UK "NOT NULL, UNIQUE"
        varchar name "NOT NULL"
        varchar plugin_key "NOT NULL"
        decimal base_price "NOT NULL"
        timestamp last_received_at "NULLABLE"
        boolean is_active "NOT NULL"
    }

    TRADE_IN_REQUESTS {
        int id PK "NOT NULL"
        int customer_id FK "NOT NULL"
        int device_type_id FK "NOT NULL"
        varchar declared_condition "NOT NULL"
        decimal estimated_price "NOT NULL"
        decimal final_price "NULLABLE"
        varchar status "NOT NULL"
        timestamp created_at "NOT NULL"
    }

    INSPECTION_ACTS {
        int id PK "NOT NULL"
        int request_id FK "NOT NULL, UNIQUE"
        int inspector_id "NOT NULL"
        varchar actual_condition "NOT NULL"
        jsonb checklist_json "NOT NULL"
        varchar decision "NOT NULL"
        timestamp inspected_at "NOT NULL"
    }

    PRICE_REVISIONS {
        int id PK "NOT NULL"
        int request_id FK "NOT NULL"
        decimal old_price "NOT NULL"
        decimal new_price "NOT NULL"
        varchar reason "NOT NULL"
        varchar customer_decision "NULLABLE"
        timestamp expires_at "NOT NULL"
    }

    PAYOUTS {
        int id PK "NOT NULL"
        int request_id FK "NOT NULL, UNIQUE"
        decimal amount "NOT NULL"
        varchar status "NOT NULL"
        varchar external_tx_id UK "NULLABLE, UNIQUE"
        timestamp created_at "NOT NULL"
    }

    CUSTOMERS ||--o{ TRADE_IN_REQUESTS : "creates (1..*)"
    DEVICE_TYPES ||--o{ TRADE_IN_REQUESTS : "classifies (1..*)"
    TRADE_IN_REQUESTS ||--o| INSPECTION_ACTS : "verified_by (0..1)"
    TRADE_IN_REQUESTS ||--o{ PRICE_REVISIONS : "has_revision (0..*)"
    TRADE_IN_REQUESTS ||--o| PAYOUTS : "settled_by (0..1)"
```

**Пояснения:**

Центральной сущностью является заявка `TRADE_IN_REQUESTS`, связанная «многие к одному» с клиентом (`CUSTOMERS`) и типом устройства (`DEVICE_TYPES`), что позволяет одному клиенту оформлять множество заявок, а каждому типу техники участвовать в неограниченном числе приёмок. Связи заявки с актом инспекции (`INSPECTION_ACTS`) и выплатой (`PAYOUTS`) имеют кратность `0..1` (через ограничение `UNIQUE` на `request_id`), поскольку до проведения проверки акта и выплаты ещё не существует, а после завершения для одной заявки возможен только один акт и одна выплата. Сущность `PRICE_REVISIONS` связана с заявкой как `0..*`, так как при совпадении состояния пересмотра цены не происходит, а при расхождениях фиксируется история предложений; поле `checklist_json` хранит гибкий набор проверок, уникальный для каждого плагина электроники.

---

## 5. Применение основных принципов разработки

### Сводная таблица принципов

| Принцип | Где применён (файл) | Ключевой элемент / фрагмент | Что даёт |
|---|---|---|---|
| **KISS** | `src/domain/plugins.py` | Словарь коэффициентов `CONDITION_MULTIPLIERS` | Убирает громоздкий движок правил и ветвления `if/elif`, делает расчёт стоимости прозрачным и легко читаемым. |
| **YAGNI** | `src/domain/models.py` | Класс `InspectionCommand` без полей мультивалютности, филиалов и цепочек согласования | Не перегружает доменную модель и схему БД функционалом, которого нет в требованиях варианта №8. |
| **DRY** | `src/domain/plugins.py` | Метод `BaseDeviceRulePlugin._calculate_price()` | Выносит общую формулу расчёта цены, защиту от отрицательной суммы и банковское округление в одно место для всех плагинов. |
| **SRP** | `src/api/inspection_controller.py`, `src/services/inspection_service.py`, `src/repositories/tradein_repository.py` | Разделение HTTP-роутера, оркестрации сценария и SQL-доступа | Изменение протокола API, бизнес-правил или ORM затрагивает только один конкретный класс. |
| **OCP** | `src/domain/plugin_registry.py`, `src/domain/plugins.py` | Метод `CatalogPluginRegistry.register()` + плагины `SmartphoneRulePlugin`, `CameraRulePlugin` | Позволяет добавлять 5–10 новых типов техники в месяц без изменения кода микроядра (прямое выполнение NFR-01). |
| **LSP** | `src/domain/plugins.py` | Наследники `BaseDeviceRulePlugin` (`SmartphoneRulePlugin`, `CameraRulePlugin`) | Любой плагин взаимозаменяемо подставляется в `CatalogPluginRegistry.evaluate_device()` без нарушения контракта и скрытых исключений. |
| **ISP** | `src/domain/interfaces.py` | Раздельные протоколы `ICatalogReader`, `ITradeInRepository`, `IInspectionEventPublisher` | Компоненты зависят только от нужных им методов: реестру плагинов передаётся лишь чтение каталога, без доступа к записям заявок и выплат. |
| **DIP** | `src/services/inspection_service.py`, `src/main.py` | Внедрение протоколов `ITradeInRepository`, `IInspectionEventPublisher` через конструктор | Бизнес-логика не зависит от SQLAlchemy и RabbitMQ — для демонстрации и тестов подставляются SQLite и `InMemoryEventPublisher` без правки сервиса. |

---

### 5.1 KISS — «делай проще»

**Где:** `Lab Work №3/src/domain/plugins.py`.

```python
CONDITION_MULTIPLIERS: dict[DeviceCondition, Decimal] = {
    DeviceCondition.EXCELLENT: Decimal("1.00"),
    DeviceCondition.GOOD: Decimal("0.80"),
    DeviceCondition.FAIR: Decimal("0.55"),
    DeviceCondition.BROKEN: Decimal("0.00"),
}
```

**Что даёт:** Вместо разработки собственного DSL-парсера или многоуровневой цепочки обработчиков базовый коэффициент состояния задан простым словарём. Любой разработчик за секунду видит логику уценки, а риск логической ошибки сведён к минимуму.

### 5.2 YAGNI — «не понадобится — не делай»

**Где:** `Lab Work №3/src/domain/models.py` (сознательно не реализованы мультивалютность, многоступенчатые согласования пересмотра цены, кэширование каталога в Redis и привязка к филиалам).

```python
@dataclass(frozen=True)
class InspectionCommand:
    """Команда инспекции (YAGNI: только поля, нужные для UC-03/UC-04,
    без спекулятивных полей мультивалютности, филиалов или цепочек согласования)."""
    request_id: int
    inspector_id: int
    actual_condition: DeviceCondition
    checklist: dict[str, Any] = field(default_factory=dict)
```

**Что даёт:** Команда и таблицы БД содержат только те поля, которые реально требуются текущими требованиями (FR-03, FR-04). Это сокращает объём кода, упрощает тестирование и позволяет быстрее вывести MVP на высококонкурентный рынок.

### 5.3 DRY — «не повторяйся»

**Где:** `Lab Work №3/src/domain/plugins.py`.

```python
class BaseDeviceRulePlugin(ABC):
    def _calculate_price(
        self,
        base_price: Decimal,
        actual_condition: DeviceCondition,
        penalty: Decimal = Decimal("0.00"),
    ) -> Decimal:
        multiplier = CONDITION_MULTIPLIERS[actual_condition]
        raw_price = base_price * multiplier - penalty
        clamped = max(Decimal("0.00"), raw_price)
        return clamped.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
```

**Что даёт:** При добавлении 5–10 новых плагинов ежемесячно ни один из них не дублирует формулу уценки, защиту от ухода цены в минус и правила округления `Decimal`. Если бизнес изменит политику округления, правка потребуется ровно в одном методе.

### 5.4 SRP — принцип единственной ответственности

**Где:** `Lab Work №3/src/api/inspection_controller.py`, `Lab Work №3/src/services/inspection_service.py`, `Lab Work №3/src/repositories/tradein_repository.py`.

```python
# api/inspection_controller.py — только HTTP-слой, валидация Pydantic и маппинг ошибок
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
    return SubmitInspectionResponse(...)
```

**Что даёт:** Контроллер отвечает исключительно за HTTP и DTO, `InspectionAppService` — только за оркестрацию бизнес-сценария и ветку `alt`, а `SqlAlchemyTradeInRepository` — только за операции с БД. Изменение формата REST-ответа не затрагивает бизнес-логику и SQL-запросы.

### 5.5 OCP — принцип открытости/закрытости

**Где:** `Lab Work №3/src/domain/plugin_registry.py` и `Lab Work №3/src/domain/plugins.py`.

```python
class CatalogPluginRegistry:
    def __init__(self, catalog_repo: ICatalogReader) -> None:
        self._catalog_repo = catalog_repo
        self._plugins: dict[str, IDeviceRulePlugin] = {}

    def register(self, plugin: IDeviceRulePlugin) -> None:
        self._plugins[plugin.plugin_key] = plugin

    def evaluate_device(self, device_type_id: int, actual_condition: DeviceCondition, checklist: dict[str, Any]) -> EvaluationResult:
        device_type = self._catalog_repo.get_active_type(device_type_id)
        plugin = self._plugins.get(device_type.plugin_key)
        return plugin.evaluate(device_type.base_price, actual_condition, checklist)
```

**Что даёт:** Реестр открыт для расширения (подключение нового типа техники вроде ноутбука или умных часов — это создание нового класса-плагина и один вызов `register()`), но закрыт для модификации. Это напрямую реализует требование **NFR-01** о ежемесячном добавлении 5–10 новых категорий без правок ядра.

### 5.6 LSP — принцип подстановки Барбары Лисков

**Где:** `Lab Work №3/src/domain/plugins.py`.

```python
class SmartphoneRulePlugin(BaseDeviceRulePlugin):
    @property
    def plugin_key(self) -> str:
        return "smartphone"

    def evaluate(self, base_price: Decimal, actual_condition: DeviceCondition, checklist: dict[str, Any]) -> EvaluationResult:
        if actual_condition == DeviceCondition.BROKEN or not checklist.get("turns_on", True):
            return EvaluationResult(final_price=Decimal("0.00"), decision=InspectionDecision.RECYCLE)
        ...
        return EvaluationResult(final_price=final_price, decision=decision)
```

**Что даёт:** И `SmartphoneRulePlugin`, и `CameraRulePlugin` строго соблюдают единый контракт `BaseDeviceRulePlugin` / `IDeviceRulePlugin`: принимают одинаковый набор аргументов, безопасно обрабатывают отсутствие необязательных ключей в `checklist` через `.get(...)` и всегда возвращают валидный `EvaluationResult` с неотрицательной ценой `Decimal`. Микроядро работает с любым плагином без проверок `isinstance(...)`.

### 5.7 ISP — принцип разделения интерфейсов

**Где:** `Lab Work №3/src/domain/interfaces.py`.

```python
class ICatalogReader(Protocol):
    """Узкий интерфейс чтения активных типов электроники из каталога (ISP)."""
    def get_active_type(self, device_type_id: int) -> DeviceType | None: ...


class IInspectionEventPublisher(Protocol):
    """Узкий интерфейс публикации событий инспекции в брокер сообщений (ISP)."""
    def publish_inspection_approved(self, request_id: int, final_price: Decimal, decision: InspectionDecision) -> None: ...
    def publish_price_revised(self, request_id: int, old_price: Decimal, new_price: Decimal, expires_at: datetime) -> None: ...
```

**Что даёт:** Вместо одного «толстого» интерфейса хранилища на всю систему контракты разбиты по ролям. `CatalogPluginRegistry` получает только `ICatalogReader` с единственным методом чтения активного типа и не зависит от методов сохранения актов, заявок или публикации событий.

### 5.8 DIP — принцип инверсии зависимостей

**Где:** `Lab Work №3/src/services/inspection_service.py` и `Lab Work №3/src/main.py`.

```python
class InspectionAppService:
    def __init__(
        self,
        tradein_repo: ITradeInRepository,
        plugin_registry: CatalogPluginRegistry,
        event_publisher: IInspectionEventPublisher,
    ) -> None:
        self._tradein_repo = tradein_repo
        self._plugin_registry = plugin_registry
        self._event_publisher = event_publisher
```

**Что даёт:** Модуль верхнего уровня (`InspectionAppService`) зависит только от абстракций (`Protocol`), а конкретные реализации (`SqlAlchemyTradeInRepository`, `InMemoryEventPublisher` / `RabbitMQEventPublisher`) собираются и передаются снаружи в точке сборки `main.py`. Благодаря этому демонстрационный скрипт и тесты запускаются локально на SQLite in-memory без поднятия PostgreSQL и RabbitMQ и без единой правки в коде службы.

---

## 6. Подтверждение сборки и запуска кода

Локальный запуск демонстрационного сценария (`python run_demo.py` из папки `Lab Work №3/src/`) подтверждает работоспособность всех слоёв — от HTTP-запроса FastAPI до сохранения записей в БД через SQLAlchemy и публикации событий `inspection.approved` и `price.revised`:

![Запуск демонстрации](./run-demo.png)
