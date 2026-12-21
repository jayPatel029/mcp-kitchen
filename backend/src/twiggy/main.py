from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, select

from twiggy.auth import create_eval_user, user_from_bearer
from twiggy.db import get_engine, schema_database_url, session_scope
from twiggy.diet import allergen_conflict, dish_allowed_for_diet
from twiggy.models import Base, CartItem, Dish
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

    @app.post("/api/cart/add")
    def add_to_cart(
        body: AddToCartBody,
        authorization: Annotated[str | None, Header()] = None,
    ) -> dict[str, object]:
        if body.quantity < 1:
            raise HTTPException(status_code=400, detail="quantity must be at least 1")
        with session_scope() as session:
            user = user_from_bearer(session, authorization)
            if user is None:
                raise HTTPException(status_code=401, detail="missing or invalid token")
            dish = session.get(Dish, body.dish_id)
            if dish is None:
                raise HTTPException(status_code=404, detail="dish not found")
            if not dish_allowed_for_diet(user.diet, dish.veg_type, dish.jain_friendly):
                raise HTTPException(status_code=400, detail="diet violation")
            conflict = allergen_conflict(user.allergens, dish.allergens)
            if conflict:
                raise HTTPException(
                    status_code=400,
                    detail=f"allergen violation: {', '.join(conflict)}",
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
            items = session.scalars(select(CartItem).where(CartItem.user_id == user.id)).all()
            return {"items": [{"dish_id": row.dish_id, "quantity": row.quantity} for row in items]}

    return app


app = create_app()
