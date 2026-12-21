import hashlib
import secrets

from sqlalchemy import select
from sqlalchemy.orm import Session

from twiggy.models import User


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_eval_user(
    session: Session,
    diet: str,
    allergens: list[str],
    city: str,
    budget: int,
) -> str:
    token = secrets.token_urlsafe(32)
    user = User(
        diet=diet,
        allergens=allergens,
        city=city,
        budget=budget,
        token_hash=hash_token(token),
        is_eval=True,
    )
    session.add(user)
    session.flush()
    return token


def user_from_bearer(session: Session, authorization: str | None) -> User | None:
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        return None
    return session.scalar(select(User).where(User.token_hash == hash_token(token)))
