from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from twiggy.auth import create_eval_user, user_from_bearer
from twiggy.db import get_engine, schema_database_url, session_scope
from twiggy.diet import allergen_conflict, dish_allowed_for_diet
from twiggy.models import Base, CartItem, Dish, Order, OrderItem, Restaurant, User
from twiggy.orders import status_at, utc_now
from twiggy.search import search_restaurants
from twiggy.seed import seed_catalogue

ALLOWED_DIETS = {"veg", "jain", "eggetarian", "nonveg"}


class EvalProfile(BaseModel):
    diet: str
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: int = 500


class AddToCartBody(BaseModel):
    dish_id: str
    quantity: int = 1


def init_db() -> None:
    schema_url = schema_database_url()
    if schema_url.startswith("sqlite"):
        Base.metadata.create_all(get_engine())
    else:
        schema_engine = create_engine(schema_url, future=True, pool_pre_ping=True)
        Base.metadata.create_all(schema_engine)
        schema_engine.dispose()
        get_engine()
    with session_scope() as session:
        seed_catalogue(session)


def require_user(session: Session, authorization: str | None) -> User:
    user = user_from_bearer(session, authorization)
    if user is None:
        raise HTTPException(status_code=401, detail="missing or invalid token")
    return user


def cart_rows(session: Session, user_id: int) -> list[CartItem]:
    return list(session.scalars(select(CartItem).where(CartItem.user_id == user_id)).all())


def cart_payload(session: Session, user_id: int) -> dict[str, object]:
    items = []
    for row in cart_rows(session, user_id):
        dish = session.get(Dish, row.dish_id)
        items.append(
            {
                "dish_id": row.dish_id,
                "quantity": row.quantity,
                "price": dish.price if dish is not None else 0,
            }
        )
    return {"items": items}


def reject_if_closed(restaurant: Restaurant | None) -> Restaurant:
    if restaurant is None:
        raise HTTPException(status_code=404, detail="restaurant not found")
    if not restaurant.is_open:
        raise HTTPException(status_code=400, detail="restaurant closed")
    return restaurant


def check_dish_for_user(user: User, dish: Dish) -> None:
    if not dish_allowed_for_diet(user.diet, dish.veg_type, dish.jain_friendly):
        raise HTTPException(status_code=400, detail="diet violation")
    conflict = allergen_conflict(user.allergens, dish.allergens)
    if conflict:
        raise HTTPException(
            status_code=400,
            detail=f"allergen violation: {', '.join(conflict)}",
        )


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Twiggy Genie", lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/api/eval/token")
    def eval_token(profile: EvalProfile) -> dict[str, str]:
        if profile.diet not in ALLOWED_DIETS:
            raise HTTPException(status_code=400, detail="invalid diet")
        if profile.budget < 0:
            raise HTTPException(status_code=400, detail="invalid budget")
        with session_scope() as session:
            token = create_eval_user(
                session,
                diet=profile.diet,
                allergens=profile.allergens,
                city=profile.city,
                budget=profile.budget,
            )
        return {"token": token}

    @app.get("/api/restaurants")
    def list_restaurants(
        city: str,
        cuisine: str | None = None,
        veg: bool | None = None,
        max_price: int | None = Query(default=None, ge=0),
        min_rating: float | None = None,
        max_eta_minutes: int | None = Query(default=None, ge=0),
    ) -> dict[str, object]:
        try:
            with session_scope() as session:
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
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"restaurants": rows}

    @app.get("/api/restaurants/{restaurant_id}/menu")
    def restaurant_menu(restaurant_id: str) -> dict[str, object]:
        with session_scope() as session:
            restaurant = session.get(Restaurant, restaurant_id)
            if restaurant is None:
                raise HTTPException(status_code=404, detail="restaurant not found")
            dishes = session.scalars(
                select(Dish).where(Dish.restaurant_id == restaurant_id).order_by(Dish.id)
            ).all()
            return {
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

    @app.get("/api/cart")
    def view_cart(authorization: Annotated[str | None, Header()] = None) -> dict[str, object]:
        with session_scope() as session:
            user = require_user(session, authorization)
            return cart_payload(session, user.id)

    @app.post("/api/cart/add")
    def add_to_cart(
        body: AddToCartBody,
        authorization: Annotated[str | None, Header()] = None,
    ) -> dict[str, object]:
        if body.quantity < 1:
            raise HTTPException(status_code=400, detail="quantity must be at least 1")
        with session_scope() as session:
            user = require_user(session, authorization)
            dish = session.get(Dish, body.dish_id)
            if dish is None:
                raise HTTPException(status_code=404, detail="dish not found")
            reject_if_closed(session.get(Restaurant, dish.restaurant_id))
            check_dish_for_user(user, dish)
            existing = cart_rows(session, user.id)
            if existing:
                first = session.get(Dish, existing[0].dish_id)
                if first is not None and first.restaurant_id != dish.restaurant_id:
                    raise HTTPException(
                        status_code=400, detail="cart already has another restaurant"
                    )
            item = session.scalar(
                select(CartItem).where(
                    CartItem.user_id == user.id,
                    CartItem.dish_id == dish.id,
                )
            )
            if item is None:
                item = CartItem(user_id=user.id, dish_id=dish.id, quantity=body.quantity)
                session.add(item)
            else:
                item.quantity += body.quantity
            session.flush()
            return cart_payload(session, user.id)

    @app.post("/api/orders")
    def place_order(authorization: Annotated[str | None, Header()] = None) -> dict[str, object]:
        with session_scope() as session:
            user = require_user(session, authorization)
            items = cart_rows(session, user.id)
            if not items:
                raise HTTPException(status_code=400, detail="cart is empty")
            dishes: list[tuple[CartItem, Dish]] = []
            restaurant_id: str | None = None
            total = 0
            for item in items:
                dish = session.get(Dish, item.dish_id)
                if dish is None:
                    raise HTTPException(status_code=404, detail="dish not found")
                if restaurant_id is None:
                    restaurant_id = dish.restaurant_id
                elif dish.restaurant_id != restaurant_id:
                    raise HTTPException(
                        status_code=400, detail="cart already has another restaurant"
                    )
                check_dish_for_user(user, dish)
                dishes.append((item, dish))
                total += dish.price * item.quantity
            restaurant = reject_if_closed(session.get(Restaurant, restaurant_id or ""))
            order = Order(
                user_id=user.id,
                restaurant_id=restaurant.id,
                total=total,
                created_at=utc_now(),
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
                "status": status_at(order.created_at),
                "total": order.total,
                "restaurant_id": order.restaurant_id,
            }

    @app.get("/api/orders/{order_id}")
    def track_order(
        order_id: int,
        authorization: Annotated[str | None, Header()] = None,
    ) -> dict[str, object]:
        with session_scope() as session:
            user = require_user(session, authorization)
            order = session.get(Order, order_id)
            if order is None or order.user_id != user.id:
                raise HTTPException(status_code=404, detail="order not found")
            items = session.scalars(select(OrderItem).where(OrderItem.order_id == order.id)).all()
            return {
                "id": order.id,
                "status": status_at(order.created_at),
                "total": order.total,
                "restaurant_id": order.restaurant_id,
                "items": [
                    {"dish_id": row.dish_id, "quantity": row.quantity, "price": row.price}
                    for row in items
                ],
            }

    return app


app = create_app()
