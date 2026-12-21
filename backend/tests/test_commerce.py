import pytest
from fastapi.testclient import TestClient


def _token(client: TestClient, **profile: object) -> str:
    payload = {
        "diet": "veg",
        "allergens": [],
        "city": "Bengaluru",
        "budget": 500,
    }
    payload.update(profile)
    response = client.post("/api/eval/token", json=payload)
    assert response.status_code == 200
    return str(response.json()["token"])


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_search_30_min_eta_drops_far_restaurants(client: TestClient) -> None:
    response = client.get(
        "/api/restaurants",
        params={"city": "Bengaluru", "max_eta_minutes": 30},
    )
    assert response.status_code == 200
    rows = response.json()["restaurants"]
    ids = {row["id"] for row in rows}
    assert ids
    assert "R002" not in ids
    assert all(row["city"] == "Bengaluru" for row in rows)
    assert all(row["eta_minutes"] <= 30 for row in rows)
    assert "R085" in ids


def test_search_filters_cuisine_veg_price_rating(client: TestClient) -> None:
    response = client.get(
        "/api/restaurants",
        params={
            "city": "Bengaluru",
            "cuisine": "South Indian",
            "veg": True,
            "max_price": 400,
            "min_rating": 4.0,
        },
    )
    assert response.status_code == 200
    rows = response.json()["restaurants"]
    assert rows
    assert all(row["cuisine"] == "South Indian" for row in rows)
    assert all(float(row["rating"]) >= 4.0 for row in rows)


def test_menu_keeps_dataset_ids(client: TestClient) -> None:
    response = client.get("/api/restaurants/R001/menu")
    assert response.status_code == 200
    dishes = response.json()["dishes"]
    assert dishes[0]["id"] == "D0001"
    assert dishes[0]["price"] == 343


def test_add_to_cart_rejects_closed_restaurant(client: TestClient) -> None:
    token = _token(client)
    response = client.post(
        "/api/cart/add",
        json={"dish_id": "D0301", "quantity": 1},
        headers=_auth(token),
    )
    assert response.status_code == 400
    assert "closed" in response.json()["detail"].lower()


def test_cart_is_hidden_from_another_user(client: TestClient) -> None:
    owner = _token(client)
    other = _token(client)
    add = client.post(
        "/api/cart/add",
        json={"dish_id": "D0001", "quantity": 1},
        headers=_auth(owner),
    )
    assert add.status_code == 200
    own = client.get("/api/cart", headers=_auth(owner))
    assert own.status_code == 200
    assert own.json()["items"][0]["dish_id"] == "D0001"
    stranger = client.get("/api/cart", headers=_auth(other))
    assert stranger.status_code == 200
    assert stranger.json()["items"] == []


def test_place_order_rejects_closed_restaurant(client: TestClient) -> None:
    token = _token(client)
    from sqlalchemy import select

    from twiggy.auth import hash_token
    from twiggy.db import session_scope
    from twiggy.models import CartItem, User

    with session_scope() as session:
        user = session.scalar(select(User).where(User.token_hash == hash_token(token)))
        assert user is not None
        session.add(CartItem(user_id=user.id, dish_id="D0301", quantity=1))
    preview = client.post("/api/orders/preview", headers=_auth(token))
    assert preview.status_code == 200
    response = client.post(
        "/api/orders",
        headers=_auth(token),
        json={"confirmation_id": preview.json()["confirmation_id"]},
    )
    assert response.status_code == 400
    assert "closed" in response.json()["detail"].lower()


def test_place_order_and_status_simulator(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    token = _token(client)
    add = client.post(
        "/api/cart/add",
        json={"dish_id": "D0001", "quantity": 1},
        headers=_auth(token),
    )
    assert add.status_code == 200
    preview = client.post("/api/orders/preview", headers=_auth(token))
    assert preview.status_code == 200
    placed = client.post(
        "/api/orders",
        headers=_auth(token),
        json={"confirmation_id": preview.json()["confirmation_id"]},
    )
    assert placed.status_code == 200
    order_id = placed.json()["id"]
    assert placed.json()["status"] == "PLACED"
    assert placed.json()["total"] == 343

    seen = [placed.json()["status"]]
    from twiggy import orders as orders_mod

    start = orders_mod.utc_now()
    for step in range(1, 5):
        monkeypatch.setattr(
            orders_mod,
            "utc_now",
            lambda step=step: start + orders_mod.step_delta(step),
        )
        tracked = client.get(f"/api/orders/{order_id}", headers=_auth(token))
        assert tracked.status_code == 200
        seen.append(tracked.json()["status"])
    assert seen == [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
    ]


def test_order_is_hidden_from_another_user(client: TestClient) -> None:
    owner = _token(client)
    other = _token(client)
    client.post(
        "/api/cart/add",
        json={"dish_id": "D0001", "quantity": 1},
        headers=_auth(owner),
    )
    preview = client.post("/api/orders/preview", headers=_auth(owner))
    assert preview.status_code == 200
    placed = client.post(
        "/api/orders",
        headers=_auth(owner),
        json={"confirmation_id": preview.json()["confirmation_id"]},
    )
    assert placed.status_code == 200
    order_id = placed.json()["id"]
    stranger = client.get(f"/api/orders/{order_id}", headers=_auth(other))
    assert stranger.status_code == 404
