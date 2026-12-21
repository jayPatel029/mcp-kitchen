import json
import os
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from twiggy.models import Dish, Restaurant


def data_dir() -> Path:
    override = os.environ.get("TWIGGY_DATA_DIR", "").strip()
    if override:
        return Path(override)
    return Path(__file__).resolve().parents[3] / "data" / "twiggy_genie_v1"


def seed_catalogue(session: Session) -> None:
    existing = session.scalar(select(func.count()).select_from(Restaurant))
    if existing:
        return
    root = data_dir()
    restaurants = json.loads((root / "restaurants.json").read_text(encoding="utf-8"))
    dishes = json.loads((root / "dishes.json").read_text(encoding="utf-8"))
    for row in restaurants:
        session.add(
            Restaurant(
                id=row["id"],
                name=row["name"],
                city=row["city"],
                cuisine=row["cuisine"],
                description=row["description"],
                lat=str(row["lat"]),
                lng=str(row["lng"]),
                rating=str(row["rating"]),
                open_hours=row["open_hours"],
                is_open=bool(row["is_open"]),
                price_band=int(row["price_band"]),
            )
        )
    session.flush()
    for row in dishes:
        session.add(
            Dish(
                id=row["id"],
                restaurant_id=row["restaurant_id"],
                name=row["name"],
                veg_type=row["veg_type"],
                jain_friendly=bool(row["jain_friendly"]),
                spice_level=int(row["spice_level"]),
                allergens=list(row["allergens"]),
                price=int(row["price"]),
                prep_minutes=int(row["prep_minutes"]),
                rating=str(row["rating"]),
            )
        )
