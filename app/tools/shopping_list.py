"""
Shopping list tool. In-memory list keyed off inventory gaps found while
planning a recipe.
"""
_SHOPPING_LIST: list[str] = []


def update_shopping_list(items: list[str]) -> list[str]:
    for item in items:
        if item not in _SHOPPING_LIST:
            _SHOPPING_LIST.append(item)
    return list(_SHOPPING_LIST)


def get_shopping_list() -> list[str]:
    return list(_SHOPPING_LIST)


def missing_ingredients(recipe_ingredients: list[str], inventory_items: list[dict]) -> list[str]:
    have = {i["name"] for i in inventory_items}
    return [ing for ing in recipe_ingredients if ing not in have]
