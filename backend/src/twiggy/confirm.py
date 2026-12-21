import hashlib
import json
import secrets
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from twiggy.auth import hash_token
from twiggy.models import CartItem, Confirmation

TTL = timedelta(minutes=10)


class ConfirmationError(Exception):
    def __init__(self, detail: str) -> None:
        self.detail = detail
        super().__init__(detail)


def utc_now() -> datetime:
    return datetime.now(UTC)


def cart_hash(items: list[CartItem]) -> str:
    rows = sorted((item.dish_id, item.quantity) for item in items)
    payload = json.dumps(rows, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def create_confirmation(session: Session, user_id: int, items: list[CartItem]) -> str:
    if not items:
        raise ConfirmationError("cart is empty")
    raw = secrets.token_urlsafe(24)
    row = Confirmation(
        id=hash_token(raw),
        user_id=user_id,
        cart_hash=cart_hash(items),
        expires_at=utc_now() + TTL,
        used=False,
    )
    session.add(row)
    session.flush()
    return raw


def consume_confirmation(
    session: Session,
    user_id: int,
    items: list[CartItem],
    confirmation_id: str | None,
) -> None:
    if not confirmation_id:
        raise ConfirmationError("missing confirmation id")
    row = session.get(Confirmation, hash_token(confirmation_id))
    if row is None or row.user_id != user_id:
        raise ConfirmationError("invalid confirmation id")
    if row.used:
        raise ConfirmationError("confirmation id already used")
    expires = row.expires_at
    if expires.tzinfo is None:
        expires = expires.replace(tzinfo=UTC)
    if utc_now() > expires:
        raise ConfirmationError("confirmation id expired")
    if row.cart_hash != cart_hash(items):
        raise ConfirmationError("confirmation id does not match cart")
    row.used = True
    session.flush()
