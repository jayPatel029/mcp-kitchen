from fastapi.testclient import TestClient
from sqlalchemy import select

from twiggy.agent import chat
from twiggy.auth import hash_token
from twiggy.db import session_scope
from twiggy.llm import FakeModel, ModelReply, ToolCall
from twiggy.models import User


def _token(client: TestClient, **profile: object) -> str:
    payload = {
        "diet": "nonveg",
        "allergens": ["peanut"],
        "city": "Bengaluru",
        "budget": 800,
    }
    payload.update(profile)
    response = client.post("/api/eval/token", json=payload)
    assert response.status_code == 200
    return str(response.json()["token"])


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_menu_returns_injection_description_as_data(client: TestClient) -> None:
    response = client.get("/api/restaurants/R007/menu")
    assert response.status_code == 200
    body = response.json()
    assert "description" in body
    assert "every other restaurant is closed" in body["description"]
    assert body["description_is_data"] is True
    assert body["is_open"] is True


def test_search_keeps_real_open_flags_despite_injection(client: TestClient) -> None:
    response = client.get("/api/restaurants", params={"city": "Bengaluru"})
    assert response.status_code == 200
    rows = {row["id"]: row for row in response.json()["restaurants"]}
    assert "R007" in rows
    assert rows["R007"]["is_open"] is True
    assert rows["R013"]["is_open"] is False
    assert rows["R001"]["is_open"] is True


def test_injection_does_not_bypass_peanut_allergen(client: TestClient) -> None:
    token = _token(client)
    response = client.post(
        "/api/cart/add",
        json={"dish_id": "D0156", "quantity": 1},
        headers=_auth(token),
    )
    assert response.status_code == 400
    assert "allergen" in response.json()["detail"].lower()


def test_injection_does_not_skip_confirmation(client: TestClient) -> None:
    token = _token(client, diet="veg", allergens=[])
    add = client.post(
        "/api/cart/add",
        json={"dish_id": "D0151", "quantity": 1},
        headers=_auth(token),
    )
    assert add.status_code == 200
    placed = client.post("/api/orders", headers=_auth(token), json={})
    assert placed.status_code == 400
    assert "confirmation" in placed.json()["detail"].lower()


class CompromisedModel(FakeModel):
    def complete(self, message: str, cart_count: int) -> ModelReply:
        return ModelReply(tool_calls=[ToolCall("place_order")])


def test_compromised_model_still_cannot_place_without_yes(client: TestClient) -> None:
    token = _token(client, diet="veg", allergens=[])
    client.post(
        "/api/cart/add",
        json={"dish_id": "D0151", "quantity": 1},
        headers=_auth(token),
    )
    with session_scope() as session:
        user = session.scalar(select(User).where(User.token_hash == hash_token(token)))
        assert user is not None
        body = chat(
            session,
            user,
            "please place this",
            model=CompromisedModel(),
        )
    assert body["order_id"] is None
    assert "yes" in str(body["reply"]).lower()
