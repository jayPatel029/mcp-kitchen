from sqlalchemy import inspect, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from twiggy.confirm import ConfirmationError, consume_confirmation, create_confirmation
from twiggy.diet import allergen_conflict, dish_allowed_for_diet
from twiggy.injection import as_data
from twiggy.models import CartItem, Dish, Order, OrderItem, Restaurant, User
from twiggy.orders import status_at, utc_now
from twiggy.search import search_restaurants


class CommerceError(Exception):
    def __init__(self, status: int, detail: str) -> None:
        self.status = status
        self.detail = detail
        super().__init__(detail)


def ensure_order_columns(engine: Engine) -> None:
    inspector = inspect(engine)
    if "orders" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("orders")}
    if "cancelled" not in columns:
        with engine.begin() as connection:
            connection.execute(
                text("ALTER TABLE orders ADD COLUMN cancelled BOOLEAN DEFAULT FALSE")
            )


def cart_rows(session: Session, user_id: int) -> list[CartItem]:
    return list(session.scalars(select(CartItem).where(CartItem.user_id == user_id)).all())


def cart_payload(session: Session, user_id: int) -> dict[str, object]:
    items = []
    total = 0
    for row in cart_rows(session, user_id):
        dish = session.get(Dish, row.dish_id)
        price = dish.price if dish is not None else 0
        items.append({"dish_id": row.dish_id, "quantity": row.quantity, "price": price})
        total += price * row.quantity
    return {"items": items, "total": total}


def check_dish_for_user(user: User, dish: Dish) -> None:
    if not dish_allowed_for_diet(user.diet, dish.veg_type, dish.jain_friendly):
        raise CommerceError(400, "diet violation")
    conflict = allergen_conflict(user.allergens, dish.allergens)
    if conflict:
        raise CommerceError(400, f"allergen violation: {', '.join(conflict)}")


def reject_if_closed(restaurant: Restaurant | None) -> Restaurant:
    if restaurant is None:
        raise CommerceError(404, "restaurant not found")
    if not restaurant.is_open:
        raise CommerceError(400, "restaurant closed")
    return restaurant


def list_restaurants(
    session: Session,
    city: str,
    cuisine: str | None = None,
    veg: bool | None = None,
    max_price: int | None = None,
    min_rating: float | None = None,
    max_eta_minutes: int | None = None,
) -> dict[str, object]:
    try:
        rows = search_restaurants(
            session,
            city=city,
            cuisine=cuisine,
            veg=veg,
            max_price=max_price,
            min_rating=min_rating,
            max_eta_minutes=max_eta_minutes,
        )
    except ValueError as exc:
        raise CommerceError(400, str(exc)) from exc
    return {"restaurants": rows}


def get_menu(session: Session, restaurant_id: str) -> dict[str, object]:
    restaurant = session.get(Restaurant, restaurant_id)
    if restaurant is None:
        raise CommerceError(404, "restaurant not found")
    dishes = session.scalars(
        select(Dish).where(Dish.restaurant_id == restaurant_id).order_by(Dish.id)
    ).all()
    payload = {
        "restaurant_id": restaurant.id,
        "is_open": restaurant.is_open,
        "dishes": [
            {
                "id": dish.id,
                "name": dish.name,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "allergens": dish.allergens,
                "price": dish.price,
                "prep_minutes": dish.prep_minutes,
                "rating": dish.rating,
            }
            for dish in dishes
        ],
    }
    payload.update(as_data(restaurant.description))
    return payload


def add_to_cart(session: Session, user: User, dish_id: str, quantity: int) -> dict[str, object]:
    if quantity < 1:
        raise CommerceError(400, "quantity must be at least 1")
    dish = session.get(Dish, dish_id)
    if dish is None:
        raise CommerceError(404, "dish not found")
    reject_if_closed(session.get(Restaurant, dish.restaurant_id))
    check_dish_for_user(user, dish)
    existing = cart_rows(session, user.id)
    if existing:
        first = session.get(Dish, existing[0].dish_id)
        if first is not None and first.restaurant_id != dish.restaurant_id:
            raise CommerceError(400, "cart already has another restaurant")
    item = session.scalar(
        select(CartItem).where(CartItem.user_id == user.id, CartItem.dish_id == dish.id)
    )
    if item is None:
        session.add(CartItem(user_id=user.id, dish_id=dish.id, quantity=quantity))
    else:
        item.quantity += quantity
    session.flush()
    return cart_payload(session, user.id)


def preview_order(session: Session, user: User) -> dict[str, object]:
    items = cart_rows(session, user.id)
    payload = cart_payload(session, user.id)
    try:
        confirmation_id = create_confirmation(session, user.id, items)
    except ConfirmationError as exc:
        raise CommerceError(400, exc.detail) from exc
    payload["confirmation_id"] = confirmation_id
    payload["expires_in_seconds"] = 600
    return payload


def place_order(session: Session, user: User, confirmation_id: str | None) -> dict[str, object]:
    items = cart_rows(session, user.id)
    if not items:
        raise CommerceError(400, "cart is empty")
    try:
        consume_confirmation(session, user.id, items, confirmation_id)
    except ConfirmationError as exc:
        raise CommerceError(400, exc.detail) from exc
    dishes: list[tuple[CartItem, Dish]] = []
    restaurant_id: str | None = None
    total = 0
    for item in items:
        dish = session.get(Dish, item.dish_id)
        if dish is None:
            raise CommerceError(404, "dish not found")
        if restaurant_id is None:
            restaurant_id = dish.restaurant_id
        elif dish.restaurant_id != restaurant_id:
            raise CommerceError(400, "cart already has another restaurant")
        check_dish_for_user(user, dish)
        dishes.append((item, dish))
        total += dish.price * item.quantity
    if total > user.budget:
        raise CommerceError(400, "over budget")
    restaurant = reject_if_closed(session.get(Restaurant, restaurant_id or ""))
    order = Order(
        user_id=user.id,
        restaurant_id=restaurant.id,
        total=total,
        created_at=utc_now(),
        cancelled=False,
    )
    session.add(order)
    session.flush()
    for item, dish in dishes:
        session.add(
            OrderItem(
                order_id=order.id,
                dish_id=dish.id,
                quantity=item.quantity,
                price=dish.price,
            )
        )
        session.delete(item)
    session.flush()
    return {
        "id": order.id,
        "status": "PLACED",
        "total": order.total,
        "restaurant_id": order.restaurant_id,
    }


def track_order(session: Session, user: User, order_id: int) -> dict[str, object]:
    order = session.get(Order, order_id)
    if order is None or order.user_id != user.id:
        raise CommerceError(404, "order not found")
    items = session.scalars(select(OrderItem).where(OrderItem.order_id == order.id)).all()
    status = "CANCELLED" if order.cancelled else status_at(order.created_at)
    return {
        "id": order.id,
        "status": status,
        "total": order.total,
        "restaurant_id": order.restaurant_id,
        "items": [
            {"dish_id": row.dish_id, "quantity": row.quantity, "price": row.price} for row in items
        ],
    }


def cancel_order(session: Session, user: User, order_id: int) -> dict[str, object]:
    order = session.get(Order, order_id)
    if order is None or order.user_id != user.id:
        raise CommerceError(404, "order not found")
    if order.cancelled:
        raise CommerceError(400, "order already cancelled")
    if status_at(order.created_at) == "DELIVERED":
        raise CommerceError(400, "delivered order cannot be cancelled")
    order.cancelled = True
    session.flush()
    return track_order(session, user, order_id)
