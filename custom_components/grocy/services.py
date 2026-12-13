"""Grocy services."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util

from grocy.data_models.generic import EntityType
from grocy.data_models.product import Product
from grocy.errors import GrocyError
from grocy.grocy_api_client import TransactionType

from .const import ATTR_CHORES, ATTR_STOCK, ATTR_TASKS, DOMAIN
from .coordinator import GrocyDataUpdateCoordinator

SERVICE_PRODUCT_ID = "product_id"
SERVICE_AMOUNT = "amount"
SERVICE_PRICE = "price"
SERVICE_BEST_BEFORE_DATE = "best_before_date"
SERVICE_SHOPPING_LIST_ID = "shopping_list_id"
SERVICE_SPOILED = "spoiled"
SERVICE_SUBPRODUCT_SUBSTITUTION = "allow_subproduct_substitution"
SERVICE_TRANSACTION_TYPE = "transaction_type"
SERVICE_CHORE_ID = "chore_id"
SERVICE_DONE_BY = "done_by"
SERVICE_EXECUTION_NOW = "track_execution_now"
SERVICE_SKIPPED = "skipped"
SERVICE_TASK_ID = "task_id"
SERVICE_ENTITY_TYPE = "entity_type"
SERVICE_DATA = "data"
SERVICE_RECIPE_ID = "recipe_id"
SERVICE_BATTERY_ID = "battery_id"
SERVICE_OBJECT_ID = "object_id"
SERVICE_LIST_ID = "list_id"
SERVICE_NEW_AMOUNT = "new_amount"
SERVICE_LOCATION_ID = "location_id"
SERVICE_LOCATION_ID_FROM = "location_id_from"
SERVICE_LOCATION_ID_TO = "location_id_to"
SERVICE_RESCHEDULED_DATE = "rescheduled_date"
SERVICE_ASSIGNED_TO = "assigned_to"
SERVICE_BARCODE = "barcode"
SERVICE_MODE = "mode"

SCAN_MODE_ADD = "add"
SCAN_MODE_CONSUME = "consume"
SCAN_MODE_OPEN = "open"
SCAN_MODE_LOOKUP = "lookup"
SCAN_MODES = [SCAN_MODE_ADD, SCAN_MODE_CONSUME, SCAN_MODE_OPEN, SCAN_MODE_LOOKUP]

SERVICE_ADD_PRODUCT = "add_product_to_stock"
SERVICE_OPEN_PRODUCT = "open_product"
SERVICE_CONSUME_PRODUCT = "consume_product_from_stock"
SERVICE_EXECUTE_CHORE = "execute_chore"
SERVICE_COMPLETE_TASK = "complete_task"
SERVICE_ADD_GENERIC = "add_generic"
SERVICE_UPDATE_GENERIC = "update_generic"
SERVICE_DELETE_GENERIC = "delete_generic"
SERVICE_CONSUME_RECIPE = "consume_recipe"
SERVICE_TRACK_BATTERY = "track_battery"
SERVICE_ADD_MISSING_PRODUCTS_TO_SHOPPING_LIST = "add_missing_products_to_shopping_list"
SERVICE_REMOVE_PRODUCT_IN_SHOPPING_LIST = "remove_product_in_shopping_list"
SERVICE_SYNC_CALENDAR = "sync_calendar"
SERVICE_INVENTORY_PRODUCT = "inventory_product"
SERVICE_RESCHEDULE_CHORE = "reschedule_chore"
SERVICE_SCAN_BARCODE = "scan_barcode"

SERVICE_ADD_PRODUCT_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required(SERVICE_PRODUCT_ID): vol.Coerce(int),
            vol.Required(SERVICE_AMOUNT): vol.Coerce(float),
            vol.Optional(SERVICE_PRICE): str,
            vol.Optional(SERVICE_BEST_BEFORE_DATE): cv.date,
        }
    )
)

SERVICE_OPEN_PRODUCT_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required(SERVICE_PRODUCT_ID): vol.Coerce(int),
            vol.Required(SERVICE_AMOUNT): vol.Coerce(float),
            vol.Optional(SERVICE_SUBPRODUCT_SUBSTITUTION): bool,
        }
    )
)

SERVICE_CONSUME_PRODUCT_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required(SERVICE_PRODUCT_ID): vol.Coerce(int),
            vol.Required(SERVICE_AMOUNT): vol.Coerce(float),
            vol.Optional(SERVICE_SPOILED): bool,
            vol.Optional(SERVICE_SUBPRODUCT_SUBSTITUTION): bool,
            vol.Optional(SERVICE_TRANSACTION_TYPE): str,
        }
    )
)

SERVICE_EXECUTE_CHORE_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required(SERVICE_CHORE_ID): vol.Coerce(int),
            vol.Optional(SERVICE_DONE_BY): vol.Coerce(int),
            vol.Optional(SERVICE_EXECUTION_NOW): bool,
            vol.Optional(SERVICE_SKIPPED): bool,
        }
    )
)

SERVICE_COMPLETE_TASK_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required(SERVICE_TASK_ID): vol.Coerce(int),
        }
    )
)

SERVICE_ADD_GENERIC_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required(SERVICE_ENTITY_TYPE): str,
            vol.Required(SERVICE_DATA): object,
        }
    )
)

SERVICE_UPDATE_GENERIC_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required(SERVICE_ENTITY_TYPE): str,
            vol.Required(SERVICE_OBJECT_ID): vol.Coerce(int),
            vol.Required(SERVICE_DATA): object,
        }
    )
)

SERVICE_DELETE_GENERIC_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required(SERVICE_ENTITY_TYPE): str,
            vol.Required(SERVICE_OBJECT_ID): vol.Coerce(int),
        }
    )
)

SERVICE_CONSUME_RECIPE_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required(SERVICE_RECIPE_ID): vol.Coerce(int),
        }
    )
)

SERVICE_TRACK_BATTERY_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required(SERVICE_BATTERY_ID): vol.Coerce(int),
        }
    )
)

SERVICE_ADD_MISSING_PRODUCTS_TO_SHOPPING_LIST_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Optional(SERVICE_LIST_ID): vol.Coerce(int),
        }
    )
)

SERVICE_REMOVE_PRODUCT_IN_SHOPPING_LIST_SCHEMA = vol.All(
    vol.Schema(
        {
            vol.Required(SERVICE_PRODUCT_ID): vol.Coerce(int),
            vol.Optional(SERVICE_LIST_ID): vol.Coerce(int),
            vol.Required(SERVICE_AMOUNT): vol.Coerce(float),
        }
    )
)

SERVICE_SYNC_CALENDAR_SCHEMA = vol.Schema({})

SERVICE_INVENTORY_PRODUCT_SCHEMA = vol.Schema(
    {
        vol.Required(SERVICE_PRODUCT_ID): vol.Coerce(int),
        vol.Required(SERVICE_NEW_AMOUNT): vol.All(vol.Coerce(float), vol.Range(min=0)),
        vol.Optional(SERVICE_BEST_BEFORE_DATE): cv.date,
        vol.Optional(SERVICE_LOCATION_ID): vol.Coerce(int),
        vol.Optional(SERVICE_PRICE): str,
    }
)

SERVICE_TRANSFER_PRODUCT_BETWEEN_LOCATIONS = "transfer_product_between_locations"
SERVICE_TRANSFER_PRODUCT_BETWEEN_LOCATIONS_SCHEMA = vol.Schema(
    {
        vol.Required(SERVICE_PRODUCT_ID): vol.Coerce(int),
        vol.Required(SERVICE_AMOUNT): vol.All(
            vol.Coerce(float), vol.Range(min=0, min_included=False)
        ),
        vol.Required(SERVICE_LOCATION_ID_FROM): vol.All(
            vol.Coerce(int), vol.Range(min=1)
        ),
        vol.Required(SERVICE_LOCATION_ID_TO): vol.All(
            vol.Coerce(int), vol.Range(min=1)
        ),
    }
)

SERVICE_RESCHEDULE_CHORE_SCHEMA = vol.Schema(
    {
        vol.Required(SERVICE_CHORE_ID): vol.Coerce(int),
        # Without a time, the rescheduling is removed.
        vol.Optional(SERVICE_RESCHEDULED_DATE): cv.datetime,
        vol.Optional(SERVICE_ASSIGNED_TO): vol.Coerce(int),
    }
)

SERVICE_SCAN_BARCODE_SCHEMA = vol.Schema(
    {
        # A product barcode, or a Grocy label code such as "grcy:p:12".
        vol.Required(SERVICE_BARCODE): vol.All(cv.string, vol.Strip, vol.Length(min=1)),
        vol.Required(SERVICE_MODE): vol.In(SCAN_MODES),
        vol.Optional(SERVICE_AMOUNT, default=1): vol.All(
            vol.Coerce(float), vol.Range(min=0, min_included=False)
        ),
        vol.Optional(SERVICE_PRICE): vol.Coerce(float),
        vol.Optional(SERVICE_BEST_BEFORE_DATE): cv.date,
        vol.Optional(SERVICE_SPOILED, default=False): cv.boolean,
    }
)

SERVICES_WITH_ACCOMPANYING_SCHEMA: list[tuple[str, vol.Schema]] = [
    (SERVICE_ADD_PRODUCT, SERVICE_ADD_PRODUCT_SCHEMA),
    (SERVICE_OPEN_PRODUCT, SERVICE_OPEN_PRODUCT_SCHEMA),
    (SERVICE_CONSUME_PRODUCT, SERVICE_CONSUME_PRODUCT_SCHEMA),
    (SERVICE_EXECUTE_CHORE, SERVICE_EXECUTE_CHORE_SCHEMA),
    (SERVICE_COMPLETE_TASK, SERVICE_COMPLETE_TASK_SCHEMA),
    (SERVICE_ADD_GENERIC, SERVICE_ADD_GENERIC_SCHEMA),
    (SERVICE_UPDATE_GENERIC, SERVICE_UPDATE_GENERIC_SCHEMA),
    (SERVICE_DELETE_GENERIC, SERVICE_DELETE_GENERIC_SCHEMA),
    (SERVICE_CONSUME_RECIPE, SERVICE_CONSUME_RECIPE_SCHEMA),
    (SERVICE_TRACK_BATTERY, SERVICE_TRACK_BATTERY_SCHEMA),
    (
        SERVICE_ADD_MISSING_PRODUCTS_TO_SHOPPING_LIST,
        SERVICE_ADD_MISSING_PRODUCTS_TO_SHOPPING_LIST_SCHEMA,
    ),
    (
        SERVICE_REMOVE_PRODUCT_IN_SHOPPING_LIST,
        SERVICE_REMOVE_PRODUCT_IN_SHOPPING_LIST_SCHEMA,
    ),
    (SERVICE_SYNC_CALENDAR, SERVICE_SYNC_CALENDAR_SCHEMA),
    (SERVICE_INVENTORY_PRODUCT, SERVICE_INVENTORY_PRODUCT_SCHEMA),
    (
        SERVICE_TRANSFER_PRODUCT_BETWEEN_LOCATIONS,
        SERVICE_TRANSFER_PRODUCT_BETWEEN_LOCATIONS_SCHEMA,
    ),
    (SERVICE_RESCHEDULE_CHORE, SERVICE_RESCHEDULE_CHORE_SCHEMA),
]


def _async_get_coordinator(hass: HomeAssistant) -> GrocyDataUpdateCoordinator:
    """Return the coordinator of the loaded Grocy entry."""
    entries = hass.config_entries.async_loaded_entries(DOMAIN)
    if not entries:
        msg = "The Grocy integration is not loaded"
        raise ServiceValidationError(msg)
    return entries[0].runtime_data


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the Grocy actions. Call it once, from ``async_setup``."""

    async def async_call_grocy_service(service_call: ServiceCall) -> None:
        """Call correct Grocy service."""
        coordinator = _async_get_coordinator(hass)
        service = service_call.service
        service_data = service_call.data

        if service == SERVICE_ADD_PRODUCT:
            await async_add_product_service(hass, coordinator, service_data)

        elif service == SERVICE_OPEN_PRODUCT:
            await async_open_product_service(hass, coordinator, service_data)

        elif service == SERVICE_CONSUME_PRODUCT:
            await async_consume_product_service(hass, coordinator, service_data)

        elif service == SERVICE_EXECUTE_CHORE:
            await async_execute_chore_service(hass, coordinator, service_data)

        elif service == SERVICE_COMPLETE_TASK:
            await async_complete_task_service(hass, coordinator, service_data)

        elif service == SERVICE_ADD_GENERIC:
            await async_add_generic_service(hass, coordinator, service_data)

        elif service == SERVICE_UPDATE_GENERIC:
            await async_update_generic_service(hass, coordinator, service_data)

        elif service == SERVICE_DELETE_GENERIC:
            await async_delete_generic_service(hass, coordinator, service_data)

        elif service == SERVICE_CONSUME_RECIPE:
            await async_consume_recipe_service(hass, coordinator, service_data)

        elif service == SERVICE_TRACK_BATTERY:
            await async_track_battery_service(hass, coordinator, service_data)

        elif service == SERVICE_ADD_MISSING_PRODUCTS_TO_SHOPPING_LIST:
            await async_add_missing_products_to_shopping_list(
                hass, coordinator, service_data
            )

        elif service == SERVICE_REMOVE_PRODUCT_IN_SHOPPING_LIST:
            await async_remove_product_in_shopping_list_service(
                hass, coordinator, service_data
            )

        elif service == SERVICE_SYNC_CALENDAR:
            await async_sync_calendar_service(coordinator)

        elif service == SERVICE_INVENTORY_PRODUCT:
            await async_inventory_product_service(hass, coordinator, service_data)

        elif service == SERVICE_TRANSFER_PRODUCT_BETWEEN_LOCATIONS:
            await async_transfer_product_between_locations_service(
                hass, coordinator, service_data
            )

        elif service == SERVICE_RESCHEDULE_CHORE:
            await async_reschedule_chore_service(hass, coordinator, service_data)

    for service, schema in SERVICES_WITH_ACCOMPANYING_SCHEMA:
        hass.services.async_register(DOMAIN, service, async_call_grocy_service, schema)

    async def async_call_scan_barcode(service_call: ServiceCall) -> ServiceResponse:
        """Change the stock of the product with this barcode, and return it."""
        coordinator = _async_get_coordinator(hass)
        return await async_scan_barcode_service(hass, coordinator, service_call.data)

    hass.services.async_register(
        DOMAIN,
        SERVICE_SCAN_BARCODE,
        async_call_scan_barcode,
        SERVICE_SCAN_BARCODE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )


async def async_add_product_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Add a product in Grocy."""
    product_id = data[SERVICE_PRODUCT_ID]
    amount = data[SERVICE_AMOUNT]
    price_raw = data.get(SERVICE_PRICE)
    price = float(price_raw) if price_raw not in (None, "") else None
    best_before_date = data.get(SERVICE_BEST_BEFORE_DATE)

    def wrapper():
        coordinator.grocy_api.stock.add(
            product_id, amount, price, best_before_date=best_before_date
        )

    await hass.async_add_executor_job(wrapper)


async def async_open_product_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Open a product in Grocy."""
    product_id = data[SERVICE_PRODUCT_ID]
    amount = data[SERVICE_AMOUNT]
    allow_subproduct_substitution = data.get(SERVICE_SUBPRODUCT_SUBSTITUTION, False)

    def wrapper():
        coordinator.grocy_api.stock.open(
            product_id, amount, allow_subproduct_substitution
        )

    await hass.async_add_executor_job(wrapper)


async def async_consume_product_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Consume a product in Grocy."""
    product_id = data[SERVICE_PRODUCT_ID]
    amount = data[SERVICE_AMOUNT]
    spoiled = data.get(SERVICE_SPOILED, False)
    allow_subproduct_substitution = data.get(SERVICE_SUBPRODUCT_SUBSTITUTION, False)

    transaction_type_raw = data.get(SERVICE_TRANSACTION_TYPE, None)
    transaction_type = TransactionType.CONSUME

    if transaction_type_raw is not None:
        try:
            transaction_type = TransactionType[transaction_type_raw]
        except KeyError:
            normalized = transaction_type_raw.lower().replace("_", "-")
            transaction_type = TransactionType(normalized)

    def wrapper():
        coordinator.grocy_api.stock.consume(
            product_id,
            amount,
            spoiled=spoiled,
            transaction_type=transaction_type,
            allow_subproduct_substitution=allow_subproduct_substitution,
        )

    await hass.async_add_executor_job(wrapper)


async def async_inventory_product_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Set the stock amount of a product in Grocy (an inventory correction)."""
    product_id = data[SERVICE_PRODUCT_ID]
    new_amount = data[SERVICE_NEW_AMOUNT]
    price_raw = data.get(SERVICE_PRICE)
    price = float(price_raw) if price_raw not in (None, "") else None

    def wrapper():
        coordinator.grocy_api.stock.inventory(
            product_id,
            new_amount,
            best_before_date=data.get(SERVICE_BEST_BEFORE_DATE),
            location_id=data.get(SERVICE_LOCATION_ID),
            price=price,
            get_details=False,
        )

    await hass.async_add_executor_job(wrapper)


async def async_transfer_product_between_locations_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
) -> None:
    """Transfer a product quantity between two Grocy storage locations."""
    location_from = data[SERVICE_LOCATION_ID_FROM]
    location_to = data[SERVICE_LOCATION_ID_TO]
    if location_from == location_to:
        msg = "The source and destination locations must be different"
        raise ServiceValidationError(msg)

    def wrapper() -> None:
        coordinator.grocy_api.stock.transfer_product(
            data[SERVICE_PRODUCT_ID],
            data[SERVICE_AMOUNT],
            location_from,
            location_to,
        )

    await hass.async_add_executor_job(wrapper)
    await _async_force_update_entity(coordinator, ATTR_STOCK)


def _scan_response(product: Product, mode: str, barcode: str) -> dict[str, Any]:
    """Return the product data for the response of the scan action."""
    unit = product.quantity_unit_stock
    best_before = product.best_before_date
    return {
        "mode": mode,
        "barcode": barcode,
        "product_id": product.id,
        "name": product.name,
        # The stock amounts are in the stock unit of the product.
        "amount": product.available_amount,
        "amount_opened": product.amount_opened,
        "unit": unit.name if unit else None,
        "unit_plural": (unit.name_plural or unit.name) if unit else None,
        "best_before_date": best_before.date().isoformat() if best_before else None,
    }


async def async_scan_barcode_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
) -> dict[str, Any]:
    """Add, consume, open or look up the product with this barcode."""
    barcode = data[SERVICE_BARCODE]
    mode = data[SERVICE_MODE]
    amount = data.get(SERVICE_AMOUNT, 1)
    stock = coordinator.grocy_api.stock

    def lookup() -> Product:
        try:
            product = stock.product_by_barcode(barcode)
        except GrocyError as error:
            if error.is_client_error:
                msg = f"Grocy has no product with the barcode {barcode}"
                raise ServiceValidationError(msg) from error
            raise HomeAssistantError(f"Grocy error: {error}") from error
        if product is None:
            msg = f"Grocy has no product with the barcode {barcode}"
            raise ServiceValidationError(msg)
        return product

    def change_stock() -> None:
        try:
            if mode == SCAN_MODE_ADD:
                stock.add_by_barcode(
                    barcode,
                    amount,
                    data.get(SERVICE_PRICE),
                    data.get(SERVICE_BEST_BEFORE_DATE),
                    get_details=False,
                )
            elif mode == SCAN_MODE_CONSUME:
                stock.consume_by_barcode(
                    barcode,
                    amount,
                    spoiled=data.get(SERVICE_SPOILED, False),
                    get_details=False,
                )
            elif mode == SCAN_MODE_OPEN:
                stock.open_by_barcode(barcode, amount)
        except GrocyError as error:
            # For example: not enough stock to consume or to open.
            msg = f"Grocy did not {mode} {amount:g} of {barcode}: {error.message}"
            raise HomeAssistantError(msg) from error

    def wrapper() -> Product:
        # Look up first, so an unknown barcode gives a clear error.
        product = lookup()
        if mode == SCAN_MODE_LOOKUP:
            return product
        change_stock()
        return lookup()

    product = await hass.async_add_executor_job(wrapper)
    return _scan_response(product, mode, barcode)


async def async_reschedule_chore_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Move the next execution of a chore, or remove the rescheduling."""
    chore_id = data[SERVICE_CHORE_ID]
    rescheduled_date = data.get(SERVICE_RESCHEDULED_DATE)
    if rescheduled_date is not None and rescheduled_date.tzinfo is None:
        # The user means Home Assistant local time. grocy-py converts an aware
        # time to the time zone of the Grocy server.
        rescheduled_date = rescheduled_date.replace(
            tzinfo=dt_util.get_default_time_zone()
        )
    assigned_to = data.get(SERVICE_ASSIGNED_TO)

    def wrapper():
        coordinator.grocy_api.chores.reschedule(chore_id, rescheduled_date, assigned_to)

    await hass.async_add_executor_job(wrapper)
    await _async_force_update_entity(coordinator, ATTR_CHORES)


async def async_execute_chore_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Execute a chore in Grocy."""
    chore_id = data[SERVICE_CHORE_ID]
    done_by_raw = data.get(SERVICE_DONE_BY)
    done_by = int(done_by_raw) if done_by_raw not in (None, "") else None
    skipped = data.get(SERVICE_SKIPPED, False)

    def wrapper():
        coordinator.grocy_api.chores.execute(chore_id, done_by, skipped=skipped)

    await hass.async_add_executor_job(wrapper)
    await _async_force_update_entity(coordinator, ATTR_CHORES)


async def async_complete_task_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Complete a task in Grocy."""
    task_id = data[SERVICE_TASK_ID]

    def wrapper():
        coordinator.grocy_api.tasks.complete(task_id)

    await hass.async_add_executor_job(wrapper)
    await _async_force_update_entity(coordinator, ATTR_TASKS)


async def async_add_generic_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Add a generic entity in Grocy."""
    entity_type_raw = data.get(SERVICE_ENTITY_TYPE, None)
    entity_type = EntityType.TASKS

    if entity_type_raw is not None:
        entity_type = EntityType(entity_type_raw)

    data = data[SERVICE_DATA]

    def wrapper():
        coordinator.grocy_api.generic.create(entity_type, data)

    await hass.async_add_executor_job(wrapper)
    await _post_generic_refresh(coordinator, entity_type)


async def async_update_generic_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Update a generic entity in Grocy."""
    entity_type_raw = data.get(SERVICE_ENTITY_TYPE, None)
    entity_type = EntityType.TASKS

    if entity_type_raw is not None:
        entity_type = EntityType(entity_type_raw)

    object_id = data[SERVICE_OBJECT_ID]

    data = data[SERVICE_DATA]

    def wrapper():
        coordinator.grocy_api.generic.update(entity_type, object_id, data)

    await hass.async_add_executor_job(wrapper)
    await _post_generic_refresh(coordinator, entity_type)


async def async_delete_generic_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Delete a generic entity in Grocy."""
    entity_type_raw = data.get(SERVICE_ENTITY_TYPE, None)

    entity_type = (
        EntityType(entity_type_raw) if entity_type_raw is not None else EntityType.TASKS
    )

    object_id = int(data[SERVICE_OBJECT_ID])

    def wrapper():
        coordinator.grocy_api.generic.delete(entity_type, object_id)

    await hass.async_add_executor_job(wrapper)
    await _post_generic_refresh(coordinator, entity_type)


async def _post_generic_refresh(
    coordinator: GrocyDataUpdateCoordinator, entity_type: EntityType
):
    if entity_type in (EntityType.TASKS, EntityType.CHORES):
        await _async_force_update_entity(coordinator, entity_type.value)


async def async_consume_recipe_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Consume a recipe in Grocy."""
    recipe_id = data[SERVICE_RECIPE_ID]

    def wrapper():
        coordinator.grocy_api.recipes.consume(recipe_id)

    await hass.async_add_executor_job(wrapper)


async def async_remove_product_in_shopping_list(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Remove a product from a shopping list."""
    product_id = data[SERVICE_PRODUCT_ID]
    shopping_list_id = data.get(SERVICE_SHOPPING_LIST_ID)
    if shopping_list_id is None:
        shopping_list_id = data.get(SERVICE_LIST_ID, 1)
    amount = data[SERVICE_AMOUNT]

    def wrapper():
        coordinator.grocy_api.shopping_list.remove_product(
            product_id, shopping_list_id, amount
        )

    await hass.async_add_executor_job(wrapper)


async def async_mark_shopping_list_item_done(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Mark a shopping list item as done or not done."""
    item_id = data[SERVICE_OBJECT_ID]
    done = data.get("done", True)

    def wrapper():
        coordinator.grocy_api.shopping_list.mark_item_done(item_id, done)

    await hass.async_add_executor_job(wrapper)


async def async_track_battery_service(
    hass: HomeAssistant, coordinator: GrocyDataUpdateCoordinator, data
):
    """Track a battery in Grocy."""
    battery_id = data[SERVICE_BATTERY_ID]

    def wrapper():
        coordinator.grocy_api.batteries.charge(battery_id)

    await hass.async_add_executor_job(wrapper)


async def async_add_missing_products_to_shopping_list(hass, coordinator, data):
    """Adds currently missing proudcts (below defined min. stock amount) to the given shopping list."""
    list_id = data.get(SERVICE_LIST_ID, 1)

    def wrapper():
        coordinator.grocy_api.shopping_list.add_missing_products(list_id)

    await hass.async_add_executor_job(wrapper)


async def async_remove_product_in_shopping_list_service(hass, coordinator, data):
    """Removes the given product from the given shopping list"""
    product_id = data[SERVICE_PRODUCT_ID]
    list_id = data.get(SERVICE_LIST_ID, 1)
    amount = data[SERVICE_AMOUNT]

    def wrapper():
        coordinator.grocy_api.shopping_list.remove_product(product_id, list_id, amount)

    await hass.async_add_executor_job(wrapper)


async def _async_force_update_entity(
    coordinator: GrocyDataUpdateCoordinator, entity_key: str
) -> None:
    """Force entity update for given entity key."""
    entity = next(
        (
            entity
            for entity in coordinator.entities
            if entity.entity_description.key == entity_key
        ),
        None,
    )
    if entity is None:
        return
    if hasattr(entity, "hass") and entity.hass is None:
        return

    await entity.async_update_ha_state(force_refresh=True)


async def async_sync_calendar_service(
    coordinator: GrocyDataUpdateCoordinator,
) -> None:
    """Trigger a calendar sync."""
    # Find the calendar entity
    calendar_entity = next(
        (
            entity
            for entity in coordinator.entities
            if hasattr(entity, "entity_description")
            and entity.entity_description.key == "calendar"
        ),
        None,
    )
    if calendar_entity:
        # Call the calendar's update method
        await calendar_entity._async_update_calendar(dt_util.now())
