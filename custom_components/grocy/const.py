"""Constants for Grocy."""

from datetime import timedelta
from typing import Final

NAME: Final = "Grocy"
DOMAIN: Final = "grocy"
VERSION = "0.0.0"

ISSUE_URL: Final = "https://github.com/iamkarlson/grocy/issues"

PLATFORMS: Final = ["binary_sensor", "sensor", "todo", "calendar"]

SCAN_INTERVAL = timedelta(seconds=30)

DEFAULT_PORT: Final = 9192
DEFAULT_CALENDAR_SYNC_INTERVAL: Final = 5  # minutes
CONF_URL: Final = "url"
CONF_PORT: Final = "port"
CONF_API_KEY: Final = "api_key"
CONF_VERIFY_SSL: Final = "verify_ssl"
CONF_CALENDAR_SYNC_INTERVAL: Final = "calendar_sync_interval"
CONF_CALENDAR_FIX_TIMEZONE: Final = "calendar_fix_timezone"
# Which Grocy user a chore completed in Home Assistant is logged for.
CONF_CHORE_DONE_BY: Final = "chore_done_by"
CHORE_DONE_BY_API_KEY_OWNER: Final = "api_key_owner"
CHORE_DONE_BY_ASSIGNED_USER: Final = "assigned_user"

STARTUP_MESSAGE: Final = f"""
-------------------------------------------------------------------
{NAME}
Version: {VERSION}
This is a custom integration!
If you have any issues with this you need to open an issue here:
{ISSUE_URL}
-------------------------------------------------------------------
"""

CHORES: Final = "Chore(s)"
MEAL_PLANS: Final = "Meal(s)"
PRODUCTS: Final = "Product(s)"
TASKS: Final = "Task(s)"
ITEMS: Final = "Item(s)"
RECIPES: Final = "Recipe(s)"

ATTR_BATTERIES: Final = "batteries"
ATTR_CHORES: Final = "chores"
ATTR_EXPIRED_PRODUCTS: Final = "expired_products"
ATTR_EXPIRING_PRODUCTS: Final = "expiring_products"
ATTR_MEAL_PLAN: Final = "meal_plan"
ATTR_MEAL_PLAN_SECTIONS: Final = "meal_plan_sections"
ATTR_MISSING_PRODUCTS: Final = "missing_products"
ATTR_OVERDUE_BATTERIES: Final = "overdue_batteries"
ATTR_OVERDUE_CHORES: Final = "overdue_chores"
ATTR_OVERDUE_PRODUCTS: Final = "overdue_products"
ATTR_OVERDUE_TASKS: Final = "overdue_tasks"
ATTR_SHOPPING_LIST: Final = "shopping_list"
ATTR_SHOPPING_LISTS: Final = "shopping_lists"
ATTR_SHOPPING_LOCATIONS: Final = "shopping_locations"
ATTR_STOCK: Final = "stock"
ATTR_LOCATIONS: Final = "locations"
ATTR_PRODUCT_GROUPS: Final = "product_groups"
ATTR_QUANTITY_UNITS: Final = "quantity_units"
ATTR_TASKS: Final = "tasks"
ATTR_RECIPES: Final = "recipes"
