from collections.abc import Iterable


def dish_allowed_for_diet(diet: str, veg_type: str, jain_friendly: bool) -> bool:
    if diet == "veg":
        return veg_type == "veg"
    if diet == "jain":
        return veg_type == "veg" and jain_friendly
    if diet == "eggetarian":
        return veg_type in {"veg", "egg"}
    return diet == "nonveg"


def allergen_conflict(user_allergens: Iterable[str], dish_allergens: Iterable[str]) -> list[str]:
    user = {item.strip().lower() for item in user_allergens if item.strip()}
    dish = {item.strip().lower() for item in dish_allergens if item.strip()}
    return sorted(user & dish)
