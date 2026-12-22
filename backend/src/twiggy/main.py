import json
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from twiggy.agent import chat as genie_chat
from twiggy.auth import create_eval_user, user_from_bearer
from twiggy.commerce import (
    CommerceError,
    cart_payload,
    ensure_order_columns,
    get_menu,
    list_restaurants,
)
from twiggy.commerce import add_to_cart as commerce_add_to_cart
from twiggy.commerce import cancel_order as commerce_cancel_order
from twiggy.commerce import place_order as commerce_place_order
from twiggy.commerce import preview_order as commerce_preview_order
from twiggy.commerce import track_order as commerce_track_order
from twiggy.db import get_engine, schema_database_url, session_scope
from twiggy.mcp_app import build_mcp, mcp_http_app
from twiggy.models import Base, User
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


class PlaceOrderBody(BaseModel):
    confirmation_id: str | None = None


class ChatBody(BaseModel):
    message: str


def init_db() -> None:
    schema_url = schema_database_url()
    if schema_url.startswith("sqlite"):
        engine = get_engine()
        Base.metadata.create_all(engine)
        ensure_order_columns(engine)
    else:
        schema_engine = create_engine(schema_url, future=True, pool_pre_ping=True)
        Base.metadata.create_all(schema_engine)
        ensure_order_columns(schema_engine)
        schema_engine.dispose()
        get_engine()
    with session_scope() as session:
        seed_catalogue(session)


def require_user(session: Session, authorization: str | None) -> User:
    user = user_from_bearer(session, authorization)
    if user is None:
        raise HTTPException(status_code=401, detail="missing or invalid token")
    return user


def raise_http(exc: CommerceError) -> None:
    raise HTTPException(status_code=exc.status, detail=exc.detail) from exc


def create_app() -> FastAPI:
    mcp = build_mcp()
    mcp_asgi = mcp_http_app(mcp)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        init_db()
        async with mcp.session_manager.run():
            yield

    app = FastAPI(title="Twiggy Genie", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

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
    def restaurants(
        city: str,
        cuisine: str | None = None,
        veg: bool | None = None,
        max_price: int | None = Query(default=None, ge=0),
        min_rating: float | None = None,
        max_eta_minutes: int | None = Query(default=None, ge=0),
    ) -> dict[str, object]:
        try:
            with session_scope() as session:
                return list_restaurants(
                    session,
                    city=city,
                    cuisine=cuisine,
                    veg=veg,
                    max_price=max_price,
                    min_rating=min_rating,
                    max_eta_minutes=max_eta_minutes,
                )
        except CommerceError as exc:
            raise_http(exc)
            raise

    @app.get("/api/restaurants/{restaurant_id}/menu")
    def restaurant_menu(restaurant_id: str) -> dict[str, object]:
        try:
            with session_scope() as session:
                return get_menu(session, restaurant_id)
        except CommerceError as exc:
            raise_http(exc)
            raise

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
        try:
            with session_scope() as session:
                user = require_user(session, authorization)
                return commerce_add_to_cart(session, user, body.dish_id, body.quantity)
        except CommerceError as exc:
            raise_http(exc)
            raise

    @app.post("/api/orders/preview")
    def preview(authorization: Annotated[str | None, Header()] = None) -> dict[str, object]:
        try:
            with session_scope() as session:
                user = require_user(session, authorization)
                return commerce_preview_order(session, user)
        except CommerceError as exc:
            raise_http(exc)
            raise

    @app.post("/api/orders")
    def place_order(
        body: PlaceOrderBody | None = None,
        authorization: Annotated[str | None, Header()] = None,
    ) -> dict[str, object]:
        payload = body or PlaceOrderBody()
        try:
            with session_scope() as session:
                user = require_user(session, authorization)
                return commerce_place_order(session, user, payload.confirmation_id)
        except CommerceError as exc:
            raise_http(exc)
            raise

    @app.get("/api/orders/{order_id}")
    def track_order(
        order_id: int,
        authorization: Annotated[str | None, Header()] = None,
    ) -> dict[str, object]:
        try:
            with session_scope() as session:
                user = require_user(session, authorization)
                return commerce_track_order(session, user, order_id)
        except CommerceError as exc:
            raise_http(exc)
            raise

    @app.post("/api/orders/{order_id}/cancel")
    def cancel_order(
        order_id: int,
        authorization: Annotated[str | None, Header()] = None,
    ) -> dict[str, object]:
        try:
            with session_scope() as session:
                user = require_user(session, authorization)
                return commerce_cancel_order(session, user, order_id)
        except CommerceError as exc:
            raise_http(exc)
            raise

    @app.post("/api/genie/chat")
    def genie_chat_route(
        body: ChatBody,
        authorization: Annotated[str | None, Header()] = None,
    ) -> dict[str, object]:
        if not body.message.strip():
            raise HTTPException(status_code=400, detail="message is empty")
        with session_scope() as session:
            user = require_user(session, authorization)
            return genie_chat(session, user, body.message)

    @app.post("/api/genie/chat/stream")
    def genie_chat_stream(
        body: ChatBody,
        authorization: Annotated[str | None, Header()] = None,
    ) -> StreamingResponse:
        if not body.message.strip():
            raise HTTPException(status_code=400, detail="message is empty")
        with session_scope() as session:
            user = require_user(session, authorization)
            result = genie_chat(session, user, body.message)

        def events() -> Iterator[str]:
            reply = str(result.get("reply", ""))
            for word in reply.split():
                yield f"data: {json.dumps({'type': 'token', 'text': word + ' '})}\n\n"
            yield f"data: {json.dumps({'type': 'final', **result})}\n\n"

        return StreamingResponse(events(), media_type="text/event-stream")

    app.mount("/", mcp_asgi)
    return app


app = create_app()
