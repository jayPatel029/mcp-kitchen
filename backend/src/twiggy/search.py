from sqlalchemy import select
from sqlalchemy.orm import Session

from twiggy.eta import city_centre, eta_minutes
from twiggy.models import Dish, Restaurant


def restaurant_eta(session: Session, restaurant: Restaurant, city: str) -> int:
    user_lat, user_lng = city_centre(city)
    preps = session.scalars(
        select(Dish.prep_minutes).where(Dish.restaurant_id == restaurant.id)
    ).all()
    prep = min(preps) if preps else 0
    return eta_minutes(prep, user_lat, user_lng, float(restaurant.lat), float(restaurant.lng))


def dish_matches(dish: Dish, veg: bool | None, max_price: int | None) -> bool:
    if veg and dish.veg_type != "veg":
        return False
    return max_price is None or dish.price <= max_price


def search_restaurants(
    session: Session,
    city: str,
    cuisine: str | None = None,
    veg: bool | None = None,
    max_price: int | None = None,
    min_rating: float | None = None,
    max_eta_minutes: int | None = None,
) -> list[dict[str, object]]:
    city_centre(city)
    rows = session.scalars(select(Restaurant).where(Restaurant.city == city)).all()
    results: list[dict[str, object]] = []
    for restaurant in rows:
        if cuisine and restaurant.cuisine != cuisine:
            continue
        if min_rating is not None and float(restaurant.rating) < min_rating:
            continue
        dishes = session.scalars(select(Dish).where(Dish.restaurant_id == restaurant.id)).all()
        needs_dish_filter = bool(veg) or max_price is not None
        if needs_dish_filter and not any(dish_matches(dish, veg, max_price) for dish in dishes):
            continue
        eta = restaurant_eta(session, restaurant, city)
        if max_eta_minutes is not None and eta > max_eta_minutes:
            continue
        results.append(
            {
                "id": restaurant.id,
                "name": restaurant.name,
                "city": restaurant.city,
                "cuisine": restaurant.cuisine,
                "rating": restaurant.rating,
                "price_band": restaurant.price_band,
                "is_open": restaurant.is_open,
                "eta_minutes": eta,
            }
        )
    results.sort(key=_search_sort_key)
    return results


def _search_sort_key(row: dict[str, object]) -> tuple[int, str]:
    eta = row["eta_minutes"]
    restaurant_id = row["id"]
    eta_minutes = eta if isinstance(eta, int) else 0
    return (eta_minutes, str(restaurant_id))
