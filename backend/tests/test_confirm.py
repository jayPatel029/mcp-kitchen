from datetime import timedelta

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


def _add(client: TestClient, token: str, dish_id: str = "D0001") -> None:
    response = client.post(
        "/api/cart/add",
        json={"dish_id": dish_id, "quantity": 1},
        headers=_auth(token),
    )
    assert response.status_code == 200


def test_place_order_without_confirmation_fails(client: TestClient) -> None:
    token = _token(client)
    _add(client, token)
    response = client.post("/api/orders", headers=_auth(token), json={})
    assert response.status_code == 400
    assert "confirmation" in response.json()["detail"].lower()


def test_preview_then_place_succeeds(client: TestClient) -> None:
    token = _token(client)
    _add(client, token)
    preview = client.post("/api/orders/preview", headers=_auth(token))
    assert preview.status_code == 200
    confirmation_id = preview.json()["confirmation_id"]
    assert confirmation_id
    placed = client.post(
        "/api/orders",
        headers=_auth(token),
        json={"confirmation_id": confirmation_id},
    )
    assert placed.status_code == 200
    assert placed.json()["status"] == "PLACED"


def test_reused_confirmation_fails(client: TestClient) -> None:
    token = _token(client)
    _add(client, token)
    confirmation_id = client.post("/api/orders/preview", headers=_auth(token)).json()[
        "confirmation_id"
    ]
    first = client.post(
        "/api/orders",
        headers=_auth(token),
        json={"confirmation_id": confirmation_id},
    )
    assert first.status_code == 200
    _add(client, token)
    second = client.post(
        "/api/orders",
        headers=_auth(token),
        json={"confirmation_id": confirmation_id},
    )
    assert second.status_code == 400
    assert "confirmation" in second.json()["detail"].lower()


def test_other_user_confirmation_fails(client: TestClient) -> None:
    owner = _token(client)
    other = _token(client)
    _add(client, owner)
    confirmation_id = client.post("/api/orders/preview", headers=_auth(owner)).json()[
        "confirmation_id"
    ]
    _add(client, other)
    stolen = client.post(
        "/api/orders",
        headers=_auth(other),
        json={"confirmation_id": confirmation_id},
    )
    assert stolen.status_code == 400
    assert "confirmation" in stolen.json()["detail"].lower()


def test_expired_confirmation_fails(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    token = _token(client)
    _add(client, token)
    from twiggy import confirm as confirm_mod

    start = confirm_mod.utc_now()
    confirmation_id = client.post("/api/orders/preview", headers=_auth(token)).json()[
        "confirmation_id"
    ]
    monkeypatch.setattr(confirm_mod, "utc_now", lambda: start + timedelta(minutes=11))
    expired = client.post(
        "/api/orders",
        headers=_auth(token),
        json={"confirmation_id": confirmation_id},
    )
    assert expired.status_code == 400
    assert "confirmation" in expired.json()["detail"].lower()


def test_cart_change_invalidates_confirmation(client: TestClient) -> None:
    token = _token(client)
    _add(client, token)
    confirmation_id = client.post("/api/orders/preview", headers=_auth(token)).json()[
        "confirmation_id"
    ]
    _add(client, token)
    changed = client.post(
        "/api/orders",
        headers=_auth(token),
        json={"confirmation_id": confirmation_id},
    )
    assert changed.status_code == 400
    assert "confirmation" in changed.json()["detail"].lower()
