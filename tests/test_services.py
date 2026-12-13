"""
Service handler tests.

Features: stock_management, shopping_list, chore_management, task_management,
          battery_tracking, meal_planning, generic_crud, calendar
See: docs/FEATURES.md
"""

from __future__ import annotations

import datetime as dt
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import requests
import voluptuous as vol
from grocy.data_models.generic import EntityType
from grocy.data_models.product import Product, QuantityUnit
from grocy.errors import GrocyError
from grocy.grocy_api_client import TransactionType
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import SupportsResponse
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError

from custom_components.grocy import services
from custom_components.grocy.const import DOMAIN


@pytest.fixture
def coordinator(mock_grocy) -> SimpleNamespace:
    return SimpleNamespace(grocy_api=mock_grocy, entities=[])


@pytest.fixture(autouse=True)
async def stub_executor(hass):
    hass.async_add_executor_job = AsyncMock(side_effect=lambda func, *args: func(*args))


# ─── Stock services ─────────────────────────────────────────────────────────


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_add_product_service_converts_price(hass, coordinator) -> None:
    """Verify price string is converted to float when adding product."""
    data = {
        services.SERVICE_PRODUCT_ID: 5,
        services.SERVICE_AMOUNT: 2.0,
        services.SERVICE_PRICE: "1.25",
    }

    await services.async_add_product_service(hass, coordinator, data)

    coordinator.grocy_api.stock.add.assert_called_once_with(
        5, 2.0, 1.25, best_before_date=None
    )


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_add_product_service_empty_price_sends_no_price(
    hass, coordinator
) -> None:
    """Verify an empty price sends no price."""
    data = {
        services.SERVICE_PRODUCT_ID: 8,
        services.SERVICE_AMOUNT: 1.0,
        services.SERVICE_PRICE: "",
    }

    await services.async_add_product_service(hass, coordinator, data)

    coordinator.grocy_api.stock.add.assert_called_once_with(
        8, 1.0, None, best_before_date=None
    )


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_open_product_service_uses_defaults(hass, coordinator) -> None:
    """Verify open product uses default parameter values."""
    data = {
        services.SERVICE_PRODUCT_ID: 4,
        services.SERVICE_AMOUNT: 3.0,
    }

    await services.async_open_product_service(hass, coordinator, data)

    coordinator.grocy_api.stock.open.assert_called_once_with(4, 3.0, False)


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_consume_product_service_handles_transaction_type(
    hass, coordinator
) -> None:
    """Verify consume product converts transaction type string to enum."""
    data = {
        services.SERVICE_PRODUCT_ID: 2,
        services.SERVICE_AMOUNT: 1.0,
        services.SERVICE_TRANSACTION_TYPE: "INVENTORY_CORRECTION",
        services.SERVICE_SPOILED: True,
        services.SERVICE_SUBPRODUCT_SUBSTITUTION: True,
    }

    await services.async_consume_product_service(hass, coordinator, data)

    coordinator.grocy_api.stock.consume.assert_called_once()
    _, args, kwargs = coordinator.grocy_api.stock.consume.mock_calls[0]
    assert args == (2, 1.0)
    assert kwargs["spoiled"] is True
    assert kwargs["allow_subproduct_substitution"] is True
    assert kwargs["transaction_type"] == TransactionType.INVENTORY_CORRECTION


# ─── Chore / Task / Battery services ────────────────────────────────────────


@pytest.mark.feature("chore_management")
@pytest.mark.asyncio
async def test_execute_chore_service_triggers_refresh(hass, coordinator) -> None:
    """Verify execute chore calls API and refreshes entity."""
    data = {
        services.SERVICE_CHORE_ID: 3,
        services.SERVICE_DONE_BY: "1",
        services.SERVICE_SKIPPED: False,
    }

    with patch(
        "custom_components.grocy.services._async_force_update_entity",
        new_callable=AsyncMock,
    ) as mock_refresh:
        await services.async_execute_chore_service(hass, coordinator, data)

    coordinator.grocy_api.chores.execute.assert_called_once_with(3, 1, skipped=False)
    mock_refresh.assert_awaited_once_with(coordinator, services.ATTR_CHORES)


@pytest.mark.feature("task_management")
@pytest.mark.asyncio
async def test_complete_task_service_triggers_refresh(hass, coordinator) -> None:
    """Verify complete task calls API and refreshes entity."""
    data = {
        services.SERVICE_TASK_ID: 11,
    }

    with patch(
        "custom_components.grocy.services._async_force_update_entity",
        new_callable=AsyncMock,
    ) as mock_refresh:
        await services.async_complete_task_service(hass, coordinator, data)

    coordinator.grocy_api.tasks.complete.assert_called_once_with(11)
    mock_refresh.assert_awaited_once_with(coordinator, services.ATTR_TASKS)


# ─── Generic CRUD services ──────────────────────────────────────────────────


@pytest.mark.feature("generic_crud")
@pytest.mark.asyncio
async def test_add_generic_service_refreshes_tasks(hass, coordinator) -> None:
    """Verify add_generic creates entity and refreshes tasks."""
    data = {
        services.SERVICE_ENTITY_TYPE: "tasks",
        services.SERVICE_DATA: {"name": "Task"},
    }

    with patch(
        "custom_components.grocy.services._post_generic_refresh",
        new_callable=AsyncMock,
    ) as mock_post:
        await services.async_add_generic_service(hass, coordinator, data)

    coordinator.grocy_api.generic.create.assert_called_once_with(
        EntityType.TASKS, data[services.SERVICE_DATA]
    )
    mock_post.assert_awaited_once_with(coordinator, EntityType.TASKS)


@pytest.mark.feature("generic_crud")
@pytest.mark.asyncio
async def test_update_generic_service_refreshes_entity(hass, coordinator) -> None:
    """Verify update_generic updates entity and refreshes."""
    data = {
        services.SERVICE_ENTITY_TYPE: "chores",
        services.SERVICE_OBJECT_ID: 12,
        services.SERVICE_DATA: {"name": "Updated"},
    }

    with patch(
        "custom_components.grocy.services._post_generic_refresh",
        new_callable=AsyncMock,
    ) as mock_post:
        await services.async_update_generic_service(hass, coordinator, data)

    coordinator.grocy_api.generic.update.assert_called_once_with(
        EntityType.CHORES, 12, data[services.SERVICE_DATA]
    )
    mock_post.assert_awaited_once_with(coordinator, EntityType.CHORES)


@pytest.mark.feature("generic_crud")
@pytest.mark.asyncio
async def test_delete_generic_service_defaults_to_tasks(hass, coordinator) -> None:
    """Verify delete_generic defaults entity_type to tasks."""
    data = {
        services.SERVICE_OBJECT_ID: 9,
    }

    with patch(
        "custom_components.grocy.services._post_generic_refresh",
        new_callable=AsyncMock,
    ) as mock_post:
        await services.async_delete_generic_service(hass, coordinator, data)

    coordinator.grocy_api.generic.delete.assert_called_once_with(EntityType.TASKS, 9)
    mock_post.assert_awaited_once_with(coordinator, EntityType.TASKS)


@pytest.mark.feature("generic_crud")
@pytest.mark.asyncio
async def test_post_generic_refresh_updates_relevant_entities(coordinator) -> None:
    """Verify refresh only updates tasks/chores entities."""
    with patch(
        "custom_components.grocy.services._async_force_update_entity",
        new_callable=AsyncMock,
    ) as mock_refresh:
        await services._post_generic_refresh(coordinator, EntityType.TASKS)
        mock_refresh.assert_awaited_once_with(coordinator, EntityType.TASKS.value)

    with patch(
        "custom_components.grocy.services._async_force_update_entity",
        new_callable=AsyncMock,
    ) as mock_refresh:
        await services._post_generic_refresh(coordinator, EntityType.USERFIELDS)
        mock_refresh.assert_not_awaited()


# ─── Recipe / Battery services ──────────────────────────────────────────────


@pytest.mark.feature("meal_planning")
@pytest.mark.asyncio
async def test_consume_recipe_service(hass, coordinator) -> None:
    """Verify consume recipe calls API."""
    data = {services.SERVICE_RECIPE_ID: 21}

    await services.async_consume_recipe_service(hass, coordinator, data)

    coordinator.grocy_api.recipes.consume.assert_called_once_with(21)


@pytest.mark.feature("battery_tracking")
@pytest.mark.asyncio
async def test_track_battery_service(hass, coordinator) -> None:
    """Verify track battery calls charge API."""
    data = {services.SERVICE_BATTERY_ID: 6}

    await services.async_track_battery_service(hass, coordinator, data)

    coordinator.grocy_api.batteries.charge.assert_called_once_with(6)


# ─── Shopping list services ─────────────────────────────────────────────────


@pytest.mark.feature("shopping_list")
@pytest.mark.asyncio
async def test_add_missing_products_to_shopping_list_defaults_list(
    hass, coordinator
) -> None:
    """Verify defaults to list ID 1."""
    data: dict[str, int] = {}

    await services.async_add_missing_products_to_shopping_list(hass, coordinator, data)

    coordinator.grocy_api.shopping_list.add_missing_products.assert_called_once_with(1)


@pytest.mark.feature("shopping_list")
@pytest.mark.asyncio
async def test_remove_product_in_shopping_list_defaults(hass, coordinator) -> None:
    """Verify remove product defaults to list 1."""
    data = {
        services.SERVICE_PRODUCT_ID: 4,
        services.SERVICE_AMOUNT: 2.0,
    }

    await services.async_remove_product_in_shopping_list(hass, coordinator, data)

    coordinator.grocy_api.shopping_list.remove_product.assert_called_once_with(
        4, 1, 2.0
    )


@pytest.mark.feature("shopping_list")
@pytest.mark.asyncio
async def test_remove_product_in_shopping_list_service_prefers_payload(
    hass, coordinator
) -> None:
    """Verify prefers payload list_id over default."""
    data = {
        services.SERVICE_PRODUCT_ID: 3,
        services.SERVICE_AMOUNT: 1.0,
        services.SERVICE_LIST_ID: 5,
    }

    await services.async_remove_product_in_shopping_list_service(
        hass, coordinator, data
    )

    coordinator.grocy_api.shopping_list.remove_product.assert_called_once_with(
        3, 5, 1.0
    )


@pytest.mark.feature("shopping_list")
@pytest.mark.asyncio
async def test_mark_shopping_list_item_done(hass, coordinator) -> None:
    """Verify mark item as done."""
    data = {
        services.SERVICE_OBJECT_ID: 42,
        "done": True,
    }

    await services.async_mark_shopping_list_item_done(hass, coordinator, data)

    coordinator.grocy_api.shopping_list.mark_item_done.assert_called_once_with(42, True)


@pytest.mark.feature("shopping_list")
@pytest.mark.asyncio
async def test_mark_shopping_list_item_undone(hass, coordinator) -> None:
    """Verify mark item as not done."""
    data = {
        services.SERVICE_OBJECT_ID: 42,
        "done": False,
    }

    await services.async_mark_shopping_list_item_done(hass, coordinator, data)

    coordinator.grocy_api.shopping_list.mark_item_done.assert_called_once_with(
        42, False
    )


# ─── Force update ───────────────────────────────────────────────────────────


@pytest.mark.feature("cross_cutting")
@pytest.mark.asyncio
async def test_async_force_update_entity_updates_matching_entity() -> None:
    """Verify force update targets correct entity."""
    entity = SimpleNamespace(
        entity_description=SimpleNamespace(key=services.ATTR_TASKS),
        async_update_ha_state=AsyncMock(),
    )
    coordinator = SimpleNamespace(entities=[entity])

    await services._async_force_update_entity(coordinator, services.ATTR_TASKS)

    entity.async_update_ha_state.assert_awaited_once_with(force_refresh=True)


@pytest.mark.feature("cross_cutting")
@pytest.mark.asyncio
async def test_async_force_update_entity_skips_entity_without_hass() -> None:
    """Verify force update skips entities that are not attached to hass."""
    entity = SimpleNamespace(
        entity_description=SimpleNamespace(key=services.ATTR_TASKS),
        hass=None,
        async_update_ha_state=AsyncMock(),
    )
    coordinator = SimpleNamespace(entities=[entity])

    await services._async_force_update_entity(coordinator, services.ATTR_TASKS)

    entity.async_update_ha_state.assert_not_awaited()


@pytest.mark.feature("cross_cutting")
@pytest.mark.asyncio
async def test_async_force_update_entity_ignores_missing() -> None:
    """Verify force update handles missing entity."""
    coordinator = SimpleNamespace(entities=[])

    await services._async_force_update_entity(coordinator, services.ATTR_TASKS)


# ─── async_setup_services ────────────────────────────────────────────────────


def _setup_services(hass, entry, grocy_api, entities=()) -> None:
    """Register the actions and load the entry, as async_setup and setup do."""
    entry.add_to_hass(hass)
    entry.mock_state(hass, ConfigEntryState.LOADED)
    entry.runtime_data = SimpleNamespace(grocy_api=grocy_api, entities=list(entities))
    services.async_setup_services(hass)


@pytest.mark.feature("cross_cutting")
@pytest.mark.asyncio
async def test_async_setup_services_registers_all_services(hass) -> None:
    """Verify all actions are registered, also with no entry loaded."""
    services.async_setup_services(hass)

    registered = hass.services.async_services().get(DOMAIN, {})
    for service_name, _schema in services.SERVICES_WITH_ACCOMPANYING_SCHEMA:
        assert service_name in registered, f"Service {service_name} not registered"
    assert (
        hass.services.supports_response(DOMAIN, services.SERVICE_SCAN_BARCODE)
        == SupportsResponse.OPTIONAL
    )


@pytest.mark.feature("cross_cutting")
@pytest.mark.asyncio
async def test_action_without_loaded_entry_raises(hass, mock_config_entry) -> None:
    """An action call with no loaded entry gives a clear error, not a traceback."""
    mock_config_entry.add_to_hass(hass)
    services.async_setup_services(hass)

    with pytest.raises(ServiceValidationError, match="not loaded"):
        await hass.services.async_call(
            DOMAIN, services.SERVICE_COMPLETE_TASK, {"task_id": 1}, blocking=True
        )


@pytest.mark.feature("cross_cutting")
@pytest.mark.asyncio
async def test_action_uses_the_current_coordinator(
    hass, mock_config_entry, mock_grocy
) -> None:
    """After a reload, actions use the new coordinator, not the first one."""
    _setup_services(hass, mock_config_entry, mock_grocy)
    new_grocy = MagicMock()
    mock_config_entry.runtime_data = SimpleNamespace(grocy_api=new_grocy, entities=[])

    await hass.services.async_call(
        DOMAIN, services.SERVICE_COMPLETE_TASK, {"task_id": 1}, blocking=True
    )

    new_grocy.tasks.complete.assert_called_once_with(1)
    mock_grocy.tasks.complete.assert_not_called()


# ─── consume_product defaults to CONSUME transaction_type ─────────────────────


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_consume_product_defaults_transaction_type(hass, coordinator) -> None:
    """Verify consume product defaults to CONSUME type."""
    data = {
        services.SERVICE_PRODUCT_ID: 1,
        services.SERVICE_AMOUNT: 1.0,
    }

    await services.async_consume_product_service(hass, coordinator, data)

    _, _, kwargs = coordinator.grocy_api.stock.consume.mock_calls[0]
    assert kwargs["transaction_type"] == TransactionType.CONSUME


# ─── add_product with no price key ───────────────────────────────────────────


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_add_product_service_no_price_key(hass, coordinator) -> None:
    """Verify a missing price key sends no price."""
    data = {
        services.SERVICE_PRODUCT_ID: 10,
        services.SERVICE_AMOUNT: 5.0,
    }

    await services.async_add_product_service(hass, coordinator, data)

    coordinator.grocy_api.stock.add.assert_called_once_with(
        10, 5.0, None, best_before_date=None
    )


# ─── add_product best before date ────────────────────────────────────────────


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_add_product_service_passes_best_before_date(hass, coordinator) -> None:
    """Verify the best before date is forwarded to Grocy."""
    data = {
        services.SERVICE_PRODUCT_ID: 5,
        services.SERVICE_AMOUNT: 1.0,
        services.SERVICE_PRICE: "1.99",
        services.SERVICE_BEST_BEFORE_DATE: dt.date(2019, 1, 19),
    }

    await services.async_add_product_service(hass, coordinator, data)

    coordinator.grocy_api.stock.add.assert_called_once_with(
        5, 1.0, 1.99, best_before_date=dt.date(2019, 1, 19)
    )


@pytest.mark.feature("stock_management")
def test_add_product_schema_coerces_best_before_date() -> None:
    """Verify the schema turns a date string into the date grocy-py expects."""
    validated = services.SERVICE_ADD_PRODUCT_SCHEMA(
        {
            services.SERVICE_PRODUCT_ID: "3",
            services.SERVICE_AMOUNT: "1",
            services.SERVICE_BEST_BEFORE_DATE: "2019-01-19",
        }
    )

    assert validated[services.SERVICE_BEST_BEFORE_DATE] == dt.date(2019, 1, 19)


@pytest.mark.feature("stock_management")
@pytest.mark.parametrize("value", ["", "19-01-2019", "not-a-date"])
def test_add_product_schema_rejects_bad_best_before_date(value) -> None:
    """Verify an unparseable best before date is rejected, not silently dropped."""
    with pytest.raises(vol.Invalid):
        services.SERVICE_ADD_PRODUCT_SCHEMA(
            {
                services.SERVICE_PRODUCT_ID: "3",
                services.SERVICE_AMOUNT: "1",
                services.SERVICE_BEST_BEFORE_DATE: value,
            }
        )


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_add_product_service_no_best_before_date(hass, coordinator) -> None:
    """Verify an omitted best before date is sent as None."""
    data = {
        services.SERVICE_PRODUCT_ID: 7,
        services.SERVICE_AMOUNT: 1.0,
    }

    await services.async_add_product_service(hass, coordinator, data)

    coordinator.grocy_api.stock.add.assert_called_once_with(
        7, 1.0, None, best_before_date=None
    )


# ─── execute_chore with empty done_by ────────────────────────────────────────


@pytest.mark.feature("chore_management")
@pytest.mark.asyncio
async def test_execute_chore_empty_done_by(hass, coordinator) -> None:
    """Verify empty done_by is converted to None."""
    data = {
        services.SERVICE_CHORE_ID: 7,
        services.SERVICE_DONE_BY: "",
    }

    with patch(
        "custom_components.grocy.services._async_force_update_entity",
        new_callable=AsyncMock,
    ):
        await services.async_execute_chore_service(hass, coordinator, data)

    coordinator.grocy_api.chores.execute.assert_called_once_with(7, None, skipped=False)


# ─── open_product with substitution enabled ──────────────────────────────────


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_open_product_with_substitution(hass, coordinator) -> None:
    """Verify open product handles substitution flag."""
    data = {
        services.SERVICE_PRODUCT_ID: 6,
        services.SERVICE_AMOUNT: 1.0,
        services.SERVICE_SUBPRODUCT_SUBSTITUTION: True,
    }

    await services.async_open_product_service(hass, coordinator, data)

    coordinator.grocy_api.stock.open.assert_called_once_with(6, 1.0, True)


# ─── remove_product_in_shopping_list with shopping_list_id key ────────────────


@pytest.mark.feature("shopping_list")
@pytest.mark.asyncio
async def test_remove_product_shopping_list_id_key(hass, coordinator) -> None:
    """Verify accepts shopping_list_id key."""
    data = {
        services.SERVICE_PRODUCT_ID: 5,
        services.SERVICE_AMOUNT: 1.0,
        services.SERVICE_SHOPPING_LIST_ID: 3,
    }

    await services.async_remove_product_in_shopping_list(hass, coordinator, data)

    coordinator.grocy_api.shopping_list.remove_product.assert_called_once_with(
        5, 3, 1.0
    )


# ─── add_missing_products with explicit list_id ──────────────────────────────


@pytest.mark.feature("shopping_list")
@pytest.mark.asyncio
async def test_add_missing_products_explicit_list_id(hass, coordinator) -> None:
    """Verify accepts explicit list ID."""
    data = {services.SERVICE_LIST_ID: 7}

    await services.async_add_missing_products_to_shopping_list(hass, coordinator, data)

    coordinator.grocy_api.shopping_list.add_missing_products.assert_called_once_with(7)


# ─── delete_generic with explicit entity_type ────────────────────────────────


@pytest.mark.feature("generic_crud")
@pytest.mark.asyncio
async def test_delete_generic_with_explicit_entity_type(hass, coordinator) -> None:
    """Verify delete_generic accepts explicit entity_type."""
    data = {
        services.SERVICE_ENTITY_TYPE: "chores",
        services.SERVICE_OBJECT_ID: 5,
    }

    with patch(
        "custom_components.grocy.services._post_generic_refresh",
        new_callable=AsyncMock,
    ) as mock_post:
        await services.async_delete_generic_service(hass, coordinator, data)

    coordinator.grocy_api.generic.delete.assert_called_once_with(EntityType.CHORES, 5)
    mock_post.assert_awaited_once_with(coordinator, EntityType.CHORES)


# ─── _post_generic_refresh for chores ────────────────────────────────────────


@pytest.mark.feature("generic_crud")
@pytest.mark.asyncio
async def test_post_generic_refresh_for_chores(coordinator) -> None:
    """Verify refresh works for chores entity type."""
    with patch(
        "custom_components.grocy.services._async_force_update_entity",
        new_callable=AsyncMock,
    ) as mock_refresh:
        await services._post_generic_refresh(coordinator, EntityType.CHORES)
        mock_refresh.assert_awaited_once_with(coordinator, EntityType.CHORES.value)


# ─── async_call_grocy_service dispatcher ─────────────────────────────────────


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_dispatcher_routes_add_product(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes add_product correctly."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_ADD_PRODUCT,
        {services.SERVICE_PRODUCT_ID: 1, services.SERVICE_AMOUNT: 2.0},
        blocking=True,
    )

    mock_grocy.stock.add.assert_called_once()


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_dispatcher_routes_open_product(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes open_product correctly."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_OPEN_PRODUCT,
        {services.SERVICE_PRODUCT_ID: 1, services.SERVICE_AMOUNT: 1.0},
        blocking=True,
    )

    mock_grocy.stock.open.assert_called_once()


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_dispatcher_routes_consume_product(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes consume_product correctly."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_CONSUME_PRODUCT,
        {services.SERVICE_PRODUCT_ID: 1, services.SERVICE_AMOUNT: 1.0},
        blocking=True,
    )

    mock_grocy.stock.consume.assert_called_once()


@pytest.mark.feature("chore_management")
@pytest.mark.asyncio
async def test_dispatcher_routes_execute_chore(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes execute_chore correctly."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_EXECUTE_CHORE,
        {services.SERVICE_CHORE_ID: 1},
        blocking=True,
    )

    mock_grocy.chores.execute.assert_called_once()


@pytest.mark.feature("task_management")
@pytest.mark.asyncio
async def test_dispatcher_routes_complete_task(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes complete_task."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_COMPLETE_TASK,
        {services.SERVICE_TASK_ID: 1},
        blocking=True,
    )

    mock_grocy.tasks.complete.assert_called_once()


@pytest.mark.feature("meal_planning")
@pytest.mark.asyncio
async def test_dispatcher_routes_consume_recipe(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes consume_recipe."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_CONSUME_RECIPE,
        {services.SERVICE_RECIPE_ID: 1},
        blocking=True,
    )

    mock_grocy.recipes.consume.assert_called_once()


@pytest.mark.feature("battery_tracking")
@pytest.mark.asyncio
async def test_dispatcher_routes_track_battery(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes track_battery."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_TRACK_BATTERY,
        {services.SERVICE_BATTERY_ID: 1},
        blocking=True,
    )

    mock_grocy.batteries.charge.assert_called_once()


@pytest.mark.feature("generic_crud")
@pytest.mark.asyncio
async def test_dispatcher_routes_add_generic(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes add_generic."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_ADD_GENERIC,
        {services.SERVICE_ENTITY_TYPE: "tasks", services.SERVICE_DATA: {"name": "T"}},
        blocking=True,
    )

    mock_grocy.generic.create.assert_called_once()


@pytest.mark.feature("generic_crud")
@pytest.mark.asyncio
async def test_dispatcher_routes_update_generic(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes update_generic."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_UPDATE_GENERIC,
        {
            services.SERVICE_ENTITY_TYPE: "tasks",
            services.SERVICE_OBJECT_ID: 1,
            services.SERVICE_DATA: {"name": "U"},
        },
        blocking=True,
    )

    mock_grocy.generic.update.assert_called_once()


@pytest.mark.feature("generic_crud")
@pytest.mark.asyncio
async def test_dispatcher_routes_delete_generic(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes delete_generic."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_DELETE_GENERIC,
        {services.SERVICE_ENTITY_TYPE: "tasks", services.SERVICE_OBJECT_ID: 1},
        blocking=True,
    )

    mock_grocy.generic.delete.assert_called_once()


@pytest.mark.feature("shopping_list")
@pytest.mark.asyncio
async def test_dispatcher_routes_add_missing_products(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes add_missing_products."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_ADD_MISSING_PRODUCTS_TO_SHOPPING_LIST,
        {},
        blocking=True,
    )

    mock_grocy.shopping_list.add_missing_products.assert_called_once()


@pytest.mark.feature("shopping_list")
@pytest.mark.asyncio
async def test_dispatcher_routes_remove_product_in_shopping_list(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes remove_product."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_REMOVE_PRODUCT_IN_SHOPPING_LIST,
        {services.SERVICE_PRODUCT_ID: 1, services.SERVICE_AMOUNT: 1.0},
        blocking=True,
    )

    mock_grocy.shopping_list.remove_product.assert_called_once()


# ─── Calendar service ────────────────────────────────────────────────────────


@pytest.mark.feature("calendar")
@pytest.mark.asyncio
async def test_sync_calendar_service_calls_calendar_update(hass, coordinator) -> None:
    """Verify sync_calendar service triggers calendar update."""
    mock_calendar_entity = MagicMock()
    mock_calendar_entity.entity_description = SimpleNamespace(key="calendar")
    mock_calendar_entity._async_update_calendar = AsyncMock()

    coordinator.entities = [mock_calendar_entity]

    await services.async_sync_calendar_service(coordinator)

    mock_calendar_entity._async_update_calendar.assert_awaited_once()


@pytest.mark.feature("calendar")
@pytest.mark.asyncio
async def test_sync_calendar_service_handles_no_calendar_entity(
    hass, coordinator
) -> None:
    """Verify sync_calendar handles missing calendar entity gracefully."""
    coordinator.entities = []

    # Should not raise an error
    await services.async_sync_calendar_service(coordinator)


@pytest.mark.feature("calendar")
@pytest.mark.asyncio
async def test_dispatcher_routes_sync_calendar(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify dispatcher routes sync_calendar service calls."""
    mock_calendar_entity = MagicMock()
    mock_calendar_entity.entity_description = SimpleNamespace(key="calendar")
    mock_calendar_entity._async_update_calendar = AsyncMock()

    _setup_services(hass, mock_config_entry, mock_grocy, [mock_calendar_entity])

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_SYNC_CALENDAR,
        {},
        blocking=True,
    )

    mock_calendar_entity._async_update_calendar.assert_awaited_once()


# ─── inventory_product ──────────────────────────────────────────────────────


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_inventory_product_service(hass, coordinator) -> None:
    """Verify inventory sets the counted amount with the optional fields."""
    data = services.SERVICE_INVENTORY_PRODUCT_SCHEMA(
        {
            services.SERVICE_PRODUCT_ID: "5",
            services.SERVICE_NEW_AMOUNT: "4",
            services.SERVICE_BEST_BEFORE_DATE: "2026-12-31",
            services.SERVICE_LOCATION_ID: "2",
            services.SERVICE_PRICE: "1.50",
        }
    )

    await services.async_inventory_product_service(hass, coordinator, data)

    coordinator.grocy_api.stock.inventory.assert_called_once_with(
        5,
        4.0,
        best_before_date=dt.date(2026, 12, 31),
        location_id=2,
        price=1.5,
        get_details=False,
    )


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_inventory_product_service_only_amount(hass, coordinator) -> None:
    """Verify inventory without optional fields sends no values for them."""
    data = services.SERVICE_INVENTORY_PRODUCT_SCHEMA(
        {services.SERVICE_PRODUCT_ID: 5, services.SERVICE_NEW_AMOUNT: 0}
    )

    await services.async_inventory_product_service(hass, coordinator, data)

    coordinator.grocy_api.stock.inventory.assert_called_once_with(
        5, 0.0, best_before_date=None, location_id=None, price=None, get_details=False
    )


@pytest.mark.feature("stock_management")
def test_inventory_product_schema_rejects_a_negative_amount() -> None:
    """Verify a negative counted amount is not accepted."""
    with pytest.raises(vol.Invalid):
        services.SERVICE_INVENTORY_PRODUCT_SCHEMA(
            {services.SERVICE_PRODUCT_ID: 5, services.SERVICE_NEW_AMOUNT: -1}
        )


# ─── transfer_product_between_locations ──────────────────────────────────────


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_transfer_product_between_locations_service(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify a transfer action sends the product, amount, and both locations."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_TRANSFER_PRODUCT_BETWEEN_LOCATIONS,
        {
            services.SERVICE_PRODUCT_ID: "5",
            services.SERVICE_AMOUNT: "2.5",
            services.SERVICE_LOCATION_ID_FROM: "2",
            services.SERVICE_LOCATION_ID_TO: "3",
        },
        blocking=True,
    )

    mock_grocy.stock.transfer_product.assert_called_once_with(5, 2.5, 2, 3)


@pytest.mark.feature("stock_management")
def test_transfer_product_between_locations_schema_rejects_invalid_values() -> None:
    """Verify transfers require a positive amount and valid location IDs."""
    base_data = {
        services.SERVICE_PRODUCT_ID: 5,
        services.SERVICE_AMOUNT: 1,
        services.SERVICE_LOCATION_ID_FROM: 1,
        services.SERVICE_LOCATION_ID_TO: 2,
    }

    for invalid_data in (
        {**base_data, services.SERVICE_AMOUNT: 0},
        {**base_data, services.SERVICE_AMOUNT: -1},
        {**base_data, services.SERVICE_LOCATION_ID_FROM: 0},
        {**base_data, services.SERVICE_LOCATION_ID_TO: 0},
    ):
        with pytest.raises(vol.Invalid):
            services.SERVICE_TRANSFER_PRODUCT_BETWEEN_LOCATIONS_SCHEMA(invalid_data)


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_transfer_product_between_locations_rejects_same_location(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify a transfer cannot use the same source and destination."""
    _setup_services(hass, mock_config_entry, mock_grocy)

    with pytest.raises(ServiceValidationError, match="must be different"):
        await hass.services.async_call(
            DOMAIN,
            services.SERVICE_TRANSFER_PRODUCT_BETWEEN_LOCATIONS,
            {
                services.SERVICE_PRODUCT_ID: 5,
                services.SERVICE_AMOUNT: 1,
                services.SERVICE_LOCATION_ID_FROM: 2,
                services.SERVICE_LOCATION_ID_TO: 2,
            },
            blocking=True,
        )

    mock_grocy.stock.transfer_product.assert_not_called()


# ─── scan_barcode ────────────────────────────────────────────────────────────


def _grocy_error(status: int, message: str) -> GrocyError:
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps({"error_message": message}).encode()
    return GrocyError(response)


def _scanned_product(amount: float) -> Product:
    return Product(
        id=8,
        name="Milk",
        available_amount=amount,
        amount_opened=1,
        best_before_date=dt.datetime(2026, 12, 1, tzinfo=dt.UTC),
        quantity_unit_stock=QuantityUnit(id=3, name="Bottle", name_plural="Bottles"),
    )


def _scan(data: dict) -> dict:
    return services.SERVICE_SCAN_BARCODE_SCHEMA(data)


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_scan_barcode_lookup_changes_no_stock(hass, coordinator) -> None:
    """Verify lookup only returns the product."""
    stock = coordinator.grocy_api.stock
    stock.product_by_barcode.return_value = _scanned_product(4)

    response = await services.async_scan_barcode_service(
        hass, coordinator, _scan({"barcode": " 4105250022331 ", "mode": "lookup"})
    )

    stock.product_by_barcode.assert_called_once_with("4105250022331")
    stock.add_by_barcode.assert_not_called()
    stock.consume_by_barcode.assert_not_called()
    stock.open_by_barcode.assert_not_called()
    assert response == {
        "mode": "lookup",
        "barcode": "4105250022331",
        "product_id": 8,
        "name": "Milk",
        "amount": 4,
        "amount_opened": 1,
        "unit": "Bottle",
        "unit_plural": "Bottles",
        "best_before_date": "2026-12-01",
    }


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_scan_barcode_add_returns_the_new_amount(hass, coordinator) -> None:
    """Verify add sends no price when none is given, and returns the new stock."""
    stock = coordinator.grocy_api.stock
    stock.product_by_barcode.side_effect = [_scanned_product(4), _scanned_product(6)]

    response = await services.async_scan_barcode_service(
        hass,
        coordinator,
        _scan({"barcode": "grcy:p:8", "mode": "add", "amount": "2"}),
    )

    stock.add_by_barcode.assert_called_once_with(
        "grcy:p:8", 2.0, None, None, get_details=False
    )
    assert response["amount"] == 6


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_scan_barcode_add_with_price_and_date(hass, coordinator) -> None:
    """Verify add passes the price and the best before date."""
    stock = coordinator.grocy_api.stock
    stock.product_by_barcode.return_value = _scanned_product(1)

    await services.async_scan_barcode_service(
        hass,
        coordinator,
        _scan(
            {
                "barcode": "123",
                "mode": "add",
                "price": "1.99",
                "best_before_date": "2026-12-31",
            }
        ),
    )

    stock.add_by_barcode.assert_called_once_with(
        "123", 1.0, 1.99, dt.date(2026, 12, 31), get_details=False
    )


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_scan_barcode_consume_and_open(hass, coordinator) -> None:
    """Verify consume (with spoiled) and open use the barcode calls."""
    stock = coordinator.grocy_api.stock
    stock.product_by_barcode.return_value = _scanned_product(3)

    await services.async_scan_barcode_service(
        hass, coordinator, _scan({"barcode": "123", "mode": "consume", "spoiled": True})
    )
    await services.async_scan_barcode_service(
        hass, coordinator, _scan({"barcode": "123", "mode": "open", "amount": 0.5})
    )

    stock.consume_by_barcode.assert_called_once_with(
        "123", 1.0, spoiled=True, get_details=False
    )
    stock.open_by_barcode.assert_called_once_with("123", 0.5)


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_scan_barcode_unknown_barcode(hass, coordinator) -> None:
    """Verify an unknown barcode gives a clear error and changes no stock."""
    stock = coordinator.grocy_api.stock
    stock.product_by_barcode.side_effect = _grocy_error(
        400, "No product with barcode nope found"
    )

    with pytest.raises(ServiceValidationError, match="no product with the barcode"):
        await services.async_scan_barcode_service(
            hass, coordinator, _scan({"barcode": "nope", "mode": "consume"})
        )

    stock.consume_by_barcode.assert_not_called()


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_scan_barcode_grocy_refuses_the_change(hass, coordinator) -> None:
    """Verify a refused change (for example not enough stock) gives Grocy's message."""
    stock = coordinator.grocy_api.stock
    stock.product_by_barcode.return_value = _scanned_product(0)
    stock.consume_by_barcode.side_effect = _grocy_error(
        400, "Amount to be consumed cannot be > current stock amount"
    )

    with pytest.raises(HomeAssistantError, match="cannot be > current stock"):
        await services.async_scan_barcode_service(
            hass, coordinator, _scan({"barcode": "123", "mode": "consume"})
        )


@pytest.mark.feature("stock_management")
@pytest.mark.parametrize(
    "data",
    [
        {"barcode": "123", "mode": "transfer"},
        {"barcode": "123", "mode": "add", "amount": 0},
        {"barcode": " ", "mode": "lookup"},
        {"mode": "lookup"},
    ],
)
def test_scan_barcode_schema_rejects_bad_data(data) -> None:
    """Verify an unknown mode, a zero amount and an empty barcode are rejected."""
    with pytest.raises(vol.Invalid):
        _scan(data)


@pytest.mark.feature("stock_management")
@pytest.mark.asyncio
async def test_scan_barcode_action_returns_the_product(
    hass, mock_config_entry, mock_grocy
) -> None:
    """Verify the registered action returns the product as response data."""
    _setup_services(hass, mock_config_entry, mock_grocy)
    mock_grocy.stock.product_by_barcode.return_value = _scanned_product(2)

    response = await hass.services.async_call(
        DOMAIN,
        services.SERVICE_SCAN_BARCODE,
        {"barcode": "123", "mode": "lookup"},
        blocking=True,
        return_response=True,
    )

    assert response["name"] == "Milk"
    assert response["amount"] == 2

    # Without return_response the action still works.
    await hass.services.async_call(
        DOMAIN,
        services.SERVICE_SCAN_BARCODE,
        {"barcode": "123", "mode": "open"},
        blocking=True,
    )
    mock_grocy.stock.open_by_barcode.assert_called_once_with("123", 1.0)


# ─── reschedule_chore ───────────────────────────────────────────────────────


@pytest.mark.feature("chore_management")
@pytest.mark.asyncio
async def test_reschedule_chore_service_uses_home_assistant_time(
    hass, coordinator
) -> None:
    """Verify a time without a zone is Home Assistant local time."""
    await hass.config.async_set_time_zone("Europe/Amsterdam")
    data = services.SERVICE_RESCHEDULE_CHORE_SCHEMA(
        {
            services.SERVICE_CHORE_ID: "3",
            services.SERVICE_RESCHEDULED_DATE: "2026-11-20 10:00:00",
            services.SERVICE_ASSIGNED_TO: "1",
        }
    )

    with patch(
        "custom_components.grocy.services._async_force_update_entity",
        new_callable=AsyncMock,
    ) as mock_refresh:
        await services.async_reschedule_chore_service(hass, coordinator, data)

    chore_id, rescheduled_date, assigned_to = (
        coordinator.grocy_api.chores.reschedule.call_args.args
    )
    assert (chore_id, assigned_to) == (3, 1)
    # 10:00 in Amsterdam (UTC+1 in November) is 09:00 UTC.
    assert rescheduled_date.utcoffset() == dt.timedelta(hours=1)
    assert rescheduled_date == dt.datetime(2026, 11, 20, 9, 0, tzinfo=dt.UTC)
    mock_refresh.assert_awaited_once_with(coordinator, services.ATTR_CHORES)


@pytest.mark.feature("chore_management")
@pytest.mark.asyncio
async def test_reschedule_chore_service_without_time_removes_it(
    hass, coordinator
) -> None:
    """Verify no time removes the rescheduling."""
    data = services.SERVICE_RESCHEDULE_CHORE_SCHEMA({services.SERVICE_CHORE_ID: 3})

    with patch(
        "custom_components.grocy.services._async_force_update_entity",
        new_callable=AsyncMock,
    ):
        await services.async_reschedule_chore_service(hass, coordinator, data)

    coordinator.grocy_api.chores.reschedule.assert_called_once_with(3, None, None)
