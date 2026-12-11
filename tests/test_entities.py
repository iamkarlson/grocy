"""
Entity tests for sensors, binary sensors, todo lists, and coordinator data.

Features: stock_management, shopping_list, chore_management, task_management,
          battery_tracking, meal_planning
See: docs/FEATURES.md
"""

from __future__ import annotations

import datetime as dt
from types import SimpleNamespace

import pytest
from grocy.data_models.task import Task
from homeassistant.components.todo import TodoItemStatus

from custom_components.grocy.binary_sensor import (
    BINARY_SENSORS,
    GrocyBinarySensorEntity,
)
from custom_components.grocy.const import (
    ATTR_BATTERIES,
    ATTR_CHORES,
    ATTR_EXPIRED_PRODUCTS,
    ATTR_EXPIRING_PRODUCTS,
    ATTR_LOCATIONS,
    ATTR_MEAL_PLAN,
    ATTR_MEAL_PLAN_SECTIONS,
    ATTR_MISSING_PRODUCTS,
    ATTR_OVERDUE_BATTERIES,
    ATTR_OVERDUE_CHORES,
    ATTR_OVERDUE_PRODUCTS,
    ATTR_OVERDUE_TASKS,
    ATTR_PRODUCT_GROUPS,
    ATTR_QUANTITY_UNITS,
    ATTR_RECIPES,
    ATTR_SHOPPING_LIST,
    ATTR_SHOPPING_LISTS,
    ATTR_SHOPPING_LOCATIONS,
    ATTR_STOCK,
    ATTR_TASKS,
)
from custom_components.grocy.coordinator import GrocyCoordinatorData
from custom_components.grocy.helpers import product_picture_url
from custom_components.grocy.sensor import SENSORS, GrocySensorEntity
from custom_components.grocy.todo import TODOS, GrocyTodoListEntity
from tests.factories import (
    DummyBattery,
    DummyChore,
    DummyMealPlanItem,
    DummyProduct,
    DummyShoppingListProduct,
    DummyTask,
)


def _build_sensor(key: str, data) -> GrocySensorEntity:
    description = next(description for description in SENSORS if description.key == key)
    entity = GrocySensorEntity.__new__(GrocySensorEntity)
    entity.entity_description = description
    entity.coordinator = SimpleNamespace(data=GrocyCoordinatorData())
    entity.coordinator.data[key] = data
    return entity


def _build_binary_sensor(
    key: str, data, *, due_soon_days: int | None = None
) -> GrocyBinarySensorEntity:
    description = next(
        description for description in BINARY_SENSORS if description.key == key
    )
    entity = GrocyBinarySensorEntity.__new__(GrocyBinarySensorEntity)
    entity.entity_description = description
    grocy_data = SimpleNamespace(due_soon_days=due_soon_days)
    entity.coordinator = SimpleNamespace(
        data=GrocyCoordinatorData(), grocy_data=grocy_data
    )
    entity.coordinator.data[key] = data
    return entity


def _build_todo(key: str, data) -> GrocyTodoListEntity:
    description = next(description for description in TODOS if description.key == key)
    entity = GrocyTodoListEntity.__new__(GrocyTodoListEntity)
    entity.entity_description = description
    entity.coordinator = SimpleNamespace(data=GrocyCoordinatorData())
    entity.coordinator.data[key] = data
    entity.hass = SimpleNamespace()
    entity._attr_supported_features = 0
    return entity


@pytest.mark.feature("stock_management")
def test_sensor_native_value_counts_entities() -> None:
    """Verify stock sensor counts the number of products."""
    entity = _build_sensor(ATTR_STOCK, [DummyProduct(), DummyProduct(id=2)])
    assert entity.native_value == 2


@pytest.mark.feature("stock_management")
def test_sensor_extra_state_attributes_are_json_safe() -> None:
    """Verify stock sensor attributes are JSON-serializable."""
    entity = _build_sensor(ATTR_STOCK, [DummyProduct(id=99)])
    attributes = entity.extra_state_attributes
    assert attributes["count"] == 1
    assert attributes["products"][0]["id"] == 99


@pytest.mark.feature("stock_management")
@pytest.mark.parametrize(
    ("entity_key", "attribute_key"),
    [
        (ATTR_LOCATIONS, "locations"),
        (ATTR_SHOPPING_LOCATIONS, "shopping_locations"),
        (ATTR_PRODUCT_GROUPS, "product_groups"),
        (ATTR_QUANTITY_UNITS, "quantity_units"),
    ],
)
def test_reference_sensors_expose_object_collections(
    entity_key: str, attribute_key: str
) -> None:
    """Verify each reference sensor exposes its objects and count."""
    objects = [{"id": 1, "name": "Example"}]
    entity = _build_sensor(entity_key, objects)

    assert entity.native_value == 1
    assert entity.extra_state_attributes == {
        attribute_key: objects,
        "count": 1,
    }
    empty_entity = _build_sensor(entity_key, [])
    assert empty_entity.native_value == 0
    assert empty_entity.extra_state_attributes == {
        attribute_key: [],
        "count": 0,
    }


@pytest.mark.feature("stock_management")
def test_sensor_stock_attributes_include_picture_url() -> None:
    """Verify stock sensor products carry the proxy URL of their picture."""
    entity = _build_sensor(ATTR_STOCK, [DummyProduct(picture_file_name="apple.jpg")])
    product = entity.extra_state_attributes["products"][0]
    assert product["picture_url"] == product_picture_url("apple.jpg")


@pytest.mark.feature("stock_management")
def test_sensor_stock_attributes_picture_url_none_without_picture() -> None:
    """Verify a stock product without a picture reports no URL."""
    entity = _build_sensor(ATTR_STOCK, [DummyProduct()])
    assert entity.extra_state_attributes["products"][0]["picture_url"] is None


@pytest.mark.feature("stock_management")
def test_sensor_native_value_defaults_to_zero() -> None:
    """Verify stock sensor returns 0 when data is None."""
    entity = _build_sensor(ATTR_STOCK, None)
    assert entity.native_value == 0


@pytest.mark.feature("stock_management")
def test_binary_sensor_reports_on_state() -> None:
    """Verify binary sensor reports ON when overdue products exist."""
    entity = _build_binary_sensor(ATTR_OVERDUE_PRODUCTS, [DummyProduct()])
    assert entity.is_on is True
    attributes = entity.extra_state_attributes
    assert attributes["count"] == 1


@pytest.mark.feature("stock_management")
def test_binary_sensor_reports_off_state() -> None:
    """Verify binary sensor reports OFF when no overdue products."""
    entity = _build_binary_sensor(ATTR_OVERDUE_PRODUCTS, [])
    assert entity.is_on is False


@pytest.mark.feature("task_management")
def test_todo_list_entity_exposes_items() -> None:
    """Verify task todo items are exposed with correct fields."""
    due_date = dt.date.today() + dt.timedelta(days=1)
    tasks = [
        Task(
            id=7,
            name="Task",
            description="Task description",
            due_date=dt.datetime.combine(due_date, dt.time.min),
        )
    ]
    entity = _build_todo(ATTR_TASKS, tasks)

    todo_items = entity.todo_items
    assert len(todo_items) == 1
    item = todo_items[0]
    assert item.uid == "7"
    assert item.summary == "Task"
    assert item.status == TodoItemStatus.NEEDS_ACTION


@pytest.mark.feature("task_management")
def test_todo_list_entity_handles_empty_data() -> None:
    """Verify empty task list returns empty todo items."""
    entity = _build_todo(ATTR_CHORES, [])
    assert entity.todo_items == []


# ─── Sensor coverage for each entity type ─────────────────────────────────────


@pytest.mark.feature("chore_management")
def test_sensor_chores_counts() -> None:
    """Verify chores sensor counts correctly."""
    entity = _build_sensor(ATTR_CHORES, [DummyChore(), DummyChore(id=2)])
    assert entity.native_value == 2
    attrs = entity.extra_state_attributes
    assert attrs["count"] == 2
    assert "chores" in attrs


@pytest.mark.feature("task_management")
def test_sensor_tasks_counts() -> None:
    """Verify tasks sensor counts correctly."""
    entity = _build_sensor(ATTR_TASKS, [DummyTask()])
    assert entity.native_value == 1
    attrs = entity.extra_state_attributes
    assert attrs["count"] == 1
    assert "tasks" in attrs


@pytest.mark.feature("battery_tracking")
def test_sensor_batteries_counts() -> None:
    """Verify batteries sensor counts correctly."""
    entity = _build_sensor(ATTR_BATTERIES, [DummyBattery()])
    assert entity.native_value == 1
    attrs = entity.extra_state_attributes
    assert "batteries" in attrs


@pytest.mark.feature("meal_planning")
def test_sensor_meal_plan_counts() -> None:
    """Verify meal plan sensor counts correctly."""
    entity = _build_sensor(ATTR_MEAL_PLAN, [DummyMealPlanItem()])
    assert entity.native_value == 1
    attrs = entity.extra_state_attributes
    assert "meals" in attrs


@pytest.mark.feature("meal_planning")
def test_sensor_meal_plan_sections_counts() -> None:
    """Verify configured meal sections are exposed by the sensor."""
    entity = _build_sensor(
        ATTR_MEAL_PLAN_SECTIONS,
        [{"id": 1, "name": "Breakfast"}, {"id": 2, "name": "Lunch"}],
    )
    assert entity.native_value == 2
    attrs = entity.extra_state_attributes
    assert attrs["count"] == 2
    assert attrs["sections"][0]["name"] == "Breakfast"


@pytest.mark.feature("meal_planning")
def test_sensor_recipes_counts() -> None:
    """Verify recipes sensor counts correctly."""
    from custom_components.grocy.helpers import RecipeWrapper

    recipe_wrap = RecipeWrapper(
        {"id": 1, "name": "Pizza", "picture_file_name": "pizza.jpg"},
        True,
        "http://example.com/",
    )
    entity = _build_sensor(ATTR_RECIPES, [recipe_wrap])
    assert entity.native_value == 1
    attrs = entity.extra_state_attributes
    assert attrs["count"] == 1
    assert "recipes" in attrs
    assert attrs["recipes"][0]["all_ingredients_in_stock"] is True


@pytest.mark.feature("shopping_list")
def test_sensor_shopping_list_counts() -> None:
    """Verify shopping list sensor counts items."""
    entity = _build_sensor(ATTR_SHOPPING_LIST, [DummyShoppingListProduct()])
    assert entity.native_value == 1
    attrs = entity.extra_state_attributes
    assert "products" in attrs


@pytest.mark.feature("shopping_list")
def test_sensor_shopping_lists_counts() -> None:
    """Verify shopping-list catalog sensor exposes IDs and names."""
    entity = _build_sensor(ATTR_SHOPPING_LISTS, [{"id": 2, "name": "Weekly"}])
    assert entity.native_value == 1
    attrs = entity.extra_state_attributes
    assert attrs["count"] == 1
    assert attrs["shopping_lists"] == [{"id": 2, "name": "Weekly"}]


# ─── Binary sensor for each entity type ───────────────────────────────────────


@pytest.mark.feature("stock_management")
def test_binary_sensor_expired_products_on() -> None:
    """Verify expired products binary sensor detects expiry."""
    entity = _build_binary_sensor(ATTR_EXPIRED_PRODUCTS, [DummyProduct()])
    assert entity.is_on is True
    assert entity.extra_state_attributes["count"] == 1


@pytest.mark.feature("stock_management")
def test_binary_sensor_expiring_products_off() -> None:
    """Verify expiring products binary sensor OFF when empty."""
    entity = _build_binary_sensor(ATTR_EXPIRING_PRODUCTS, [])
    assert entity.is_on is False


@pytest.mark.feature("stock_management")
def test_binary_sensor_expiring_products_shows_due_soon_days() -> None:
    """Verify expiring products sensor exposes due_soon_days attribute."""
    entity = _build_binary_sensor(
        ATTR_EXPIRING_PRODUCTS, [DummyProduct()], due_soon_days=7
    )
    attrs = entity.extra_state_attributes
    assert attrs["due_soon_days"] == 7


@pytest.mark.feature("stock_management")
def test_binary_sensor_expiring_products_due_soon_days_none() -> None:
    """Verify due_soon_days is None when not configured."""
    entity = _build_binary_sensor(ATTR_EXPIRING_PRODUCTS, [DummyProduct()])
    attrs = entity.extra_state_attributes
    assert attrs["due_soon_days"] is None


@pytest.mark.feature("stock_management")
def test_binary_sensor_missing_products() -> None:
    """Verify missing products binary sensor detects low stock."""
    entity = _build_binary_sensor(ATTR_MISSING_PRODUCTS, [DummyProduct()])
    assert entity.is_on is True


@pytest.mark.feature("chore_management")
def test_binary_sensor_overdue_chores() -> None:
    """Verify overdue chores binary sensor detects overdue."""
    entity = _build_binary_sensor(ATTR_OVERDUE_CHORES, [DummyChore()])
    assert entity.is_on is True
    assert entity.extra_state_attributes["count"] == 1


@pytest.mark.feature("task_management")
def test_binary_sensor_overdue_tasks() -> None:
    """Verify overdue tasks binary sensor."""
    entity = _build_binary_sensor(ATTR_OVERDUE_TASKS, [DummyTask()])
    assert entity.is_on is True


@pytest.mark.feature("battery_tracking")
def test_binary_sensor_overdue_batteries() -> None:
    """Verify overdue batteries binary sensor."""
    entity = _build_binary_sensor(ATTR_OVERDUE_BATTERIES, [DummyBattery()])
    assert entity.is_on is True


@pytest.mark.feature("stock_management")
def test_binary_sensor_none_data() -> None:
    """Verify binary sensor handles None data gracefully."""
    entity = _build_binary_sensor(ATTR_OVERDUE_PRODUCTS, None)
    assert entity.is_on is False


# ─── Sensor / binary_sensor extra_state_attributes when data is None ──────────


@pytest.mark.feature("stock_management")
def test_sensor_extra_state_attributes_none_data() -> None:
    """Verify sensor attributes return None when data is None."""
    entity = _build_sensor(ATTR_STOCK, None)
    assert entity.extra_state_attributes is None


# ─── exists_fn coverage for sensor and binary sensor descriptions ─────────────


@pytest.mark.feature("cross_cutting")
def test_sensor_exists_fn() -> None:
    """Verify all sensor descriptions have correct exists_fn."""
    for desc in SENSORS:
        assert desc.exists_fn([desc.key]) is True
        assert desc.exists_fn([]) is False


@pytest.mark.feature("cross_cutting")
def test_binary_sensor_exists_fn() -> None:
    """Verify all binary sensor descriptions have correct exists_fn."""
    for desc in BINARY_SENSORS:
        assert desc.exists_fn([desc.key]) is True
        assert desc.exists_fn([]) is False


# ─── GrocyCoordinatorData dict-like access ────────────────────────────────────


@pytest.mark.feature("cross_cutting")
def test_coordinator_data_setitem_getitem() -> None:
    """Verify CoordinatorData supports dict-like access."""
    data = GrocyCoordinatorData()
    data["stock"] = ["item1", "item2"]
    assert data["stock"] == ["item1", "item2"]
    assert data.stock == ["item1", "item2"]


@pytest.mark.feature("cross_cutting")
def test_coordinator_data_defaults_to_none() -> None:
    """Verify CoordinatorData defaults all fields to None."""
    data = GrocyCoordinatorData()
    assert data.stock is None
    assert data.tasks is None
    assert data.batteries is None


# ─── Recorder ────────────────────────────────────────────────────────────────


@pytest.mark.feature("cross_cutting")
@pytest.mark.parametrize(
    ("entity_class", "description"),
    [(GrocySensorEntity, d) for d in SENSORS]
    + [(GrocyBinarySensorEntity, d) for d in BINARY_SENSORS],
    ids=lambda value: getattr(value, "key", getattr(value, "__name__", "")),
)
def test_list_attributes_are_not_recorded(entity_class, description) -> None:
    """Verify the recorder skips the list attributes and keeps the count."""
    attributes = description.attributes_fn([])
    lists = {key for key, value in attributes.items() if isinstance(value, list)}
    unrecorded = entity_class._Entity__combined_unrecorded_attributes

    assert lists
    assert lists <= unrecorded
    assert "count" not in unrecorded
    assert "due_soon_days" not in unrecorded
