"""Sensor platform for Grocy."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.typing import StateType

from .const import (
    ATTR_BATTERIES,
    ATTR_CHORES,
    ATTR_LOCATIONS,
    ATTR_MEAL_PLAN,
    ATTR_MEAL_PLAN_SECTIONS,
    ATTR_PRODUCT_GROUPS,
    ATTR_QUANTITY_UNITS,
    ATTR_RECIPES,
    ATTR_SHOPPING_LIST,
    ATTR_SHOPPING_LISTS,
    ATTR_SHOPPING_LOCATIONS,
    ATTR_STOCK,
    ATTR_TASKS,
    CHORES,
    ITEMS,
    MEAL_PLANS,
    PRODUCTS,
    RECIPES,
    TASKS,
)
from .coordinator import (
    GrocyConfigEntry,
    GrocyCoordinatorData,
)
from .entity import GrocyEntity
from .helpers import model_to_dict, product_to_dict

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: GrocyConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
):
    """Do setup sensor platform."""
    coordinator = config_entry.runtime_data
    entities = []
    for description in SENSORS:
        if description.exists_fn(coordinator.available_entities):
            entity = GrocySensorEntity(coordinator, description, config_entry)
            entities.append(entity)
        else:
            _LOGGER.debug(
                "Entity description '%s' is not available",
                description.key,
            )

    async_add_entities(entities, True)
    coordinator.entities.extend(entities)


@dataclass
class GrocySensorEntityDescription(SensorEntityDescription):
    """Grocy sensor entity description."""

    attributes_fn: Callable[GrocyCoordinatorData | None] = lambda _: None
    exists_fn: Callable[[list[str]], bool] = lambda _: True
    entity_registry_enabled_default: bool = False


SENSORS: tuple[GrocySensorEntityDescription, ...] = (
    GrocySensorEntityDescription(
        key=ATTR_CHORES,
        translation_key=ATTR_CHORES,
        native_unit_of_measurement=CHORES,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:broom",
        exists_fn=lambda entities: ATTR_CHORES in entities,
        attributes_fn=lambda data: {
            "chores": [model_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
    GrocySensorEntityDescription(
        key=ATTR_MEAL_PLAN,
        translation_key=ATTR_MEAL_PLAN,
        native_unit_of_measurement=MEAL_PLANS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:silverware-variant",
        exists_fn=lambda entities: ATTR_MEAL_PLAN in entities,
        attributes_fn=lambda data: {
            "meals": [model_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
    GrocySensorEntityDescription(
        key=ATTR_MEAL_PLAN_SECTIONS,
        translation_key=ATTR_MEAL_PLAN_SECTIONS,
        native_unit_of_measurement=ITEMS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:silverware-fork-knife",
        entity_registry_enabled_default=True,
        exists_fn=lambda entities: ATTR_MEAL_PLAN_SECTIONS in entities,
        attributes_fn=lambda data: {
            "sections": [model_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
    GrocySensorEntityDescription(
        key=ATTR_SHOPPING_LIST,
        translation_key=ATTR_SHOPPING_LIST,
        native_unit_of_measurement=PRODUCTS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:cart-outline",
        exists_fn=lambda entities: ATTR_SHOPPING_LIST in entities,
        attributes_fn=lambda data: {
            "products": [model_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
    GrocySensorEntityDescription(
        key=ATTR_SHOPPING_LISTS,
        translation_key=ATTR_SHOPPING_LISTS,
        native_unit_of_measurement=ITEMS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:format-list-bulleted",
        exists_fn=lambda entities: ATTR_SHOPPING_LISTS in entities,
        attributes_fn=lambda data: {
            "shopping_lists": [model_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
    GrocySensorEntityDescription(
        key=ATTR_STOCK,
        translation_key=ATTR_STOCK,
        native_unit_of_measurement=PRODUCTS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:fridge-outline",
        exists_fn=lambda entities: ATTR_STOCK in entities,
        attributes_fn=lambda data: {
            "products": [product_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
    GrocySensorEntityDescription(
        key=ATTR_LOCATIONS,
        translation_key=ATTR_LOCATIONS,
        native_unit_of_measurement=ITEMS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:map-marker-multiple",
        exists_fn=lambda entities: ATTR_LOCATIONS in entities,
        attributes_fn=lambda data: {
            "locations": [model_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
    GrocySensorEntityDescription(
        key=ATTR_SHOPPING_LOCATIONS,
        translation_key=ATTR_SHOPPING_LOCATIONS,
        native_unit_of_measurement=ITEMS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:store-marker",
        exists_fn=lambda entities: ATTR_SHOPPING_LOCATIONS in entities,
        attributes_fn=lambda data: {
            "shopping_locations": [model_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
    GrocySensorEntityDescription(
        key=ATTR_PRODUCT_GROUPS,
        translation_key=ATTR_PRODUCT_GROUPS,
        native_unit_of_measurement=ITEMS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:shape",
        exists_fn=lambda entities: ATTR_PRODUCT_GROUPS in entities,
        attributes_fn=lambda data: {
            "product_groups": [model_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
    GrocySensorEntityDescription(
        key=ATTR_QUANTITY_UNITS,
        translation_key=ATTR_QUANTITY_UNITS,
        native_unit_of_measurement=ITEMS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:scale",
        exists_fn=lambda entities: ATTR_QUANTITY_UNITS in entities,
        attributes_fn=lambda data: {
            "quantity_units": [model_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
    GrocySensorEntityDescription(
        key=ATTR_TASKS,
        translation_key=ATTR_TASKS,
        native_unit_of_measurement=TASKS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:checkbox-marked-circle-outline",
        exists_fn=lambda entities: ATTR_TASKS in entities,
        attributes_fn=lambda data: {
            "tasks": [model_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
    GrocySensorEntityDescription(
        key=ATTR_BATTERIES,
        translation_key=ATTR_BATTERIES,
        native_unit_of_measurement=ITEMS,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:battery",
        exists_fn=lambda entities: ATTR_BATTERIES in entities,
        attributes_fn=lambda data: {
            "batteries": [model_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
    GrocySensorEntityDescription(
        key=ATTR_RECIPES,
        translation_key=ATTR_RECIPES,
        native_unit_of_measurement=RECIPES,
        state_class=SensorStateClass.MEASUREMENT,
        icon="mdi:book-open-variant",
        exists_fn=lambda entities: ATTR_RECIPES in entities,
        attributes_fn=lambda data: {
            "recipes": [model_to_dict(x) for x in data],
            "count": len(data),
        },
    ),
)


class GrocySensorEntity(GrocyEntity, SensorEntity):
    """Grocy sensor entity definition."""

    @property
    def native_value(self) -> StateType:
        """Return the value reported by the sensor."""
        entity_data = self.coordinator.data[self.entity_description.key]

        return len(entity_data) if entity_data else 0
