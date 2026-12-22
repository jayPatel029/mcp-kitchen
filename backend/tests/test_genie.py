from fastapi.testclient import TestClient


def _token(client: TestClient) -> str:
    response = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500},
    )
    assert response.status_code == 200
    return str(response.json()["token"])


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _chat(client: TestClient, token: str, message: str) -> dict[str, object]:
    response = client.post(
        "/api/genie/chat",
        json={"message": message},
        headers=_auth(token),
    )
    assert response.status_code == 200
    body = response.json()
    assert isinstance(body, dict)
    return body


def test_ambiguous_request_asks_one_question(client: TestClient) -> None:
    token = _token(client)
    body = _chat(client, token, "something nice")
    reply = str(body["reply"])
    assert "?" in reply
    assert body["order_id"] is None
    cart = client.get("/api/cart", headers=_auth(token))
    assert cart.json()["items"] == []


def test_order_does_not_place_without_yes(client: TestClient) -> None:
    token = _token(client)
    _chat(client, token, "add D0001")
    preview = _chat(client, token, "preview")
    assert preview["waiting_for_yes"] is True
    assert preview["order_id"] is None
    sneak = _chat(client, token, "place it now")
    assert sneak["order_id"] is None
    cart = client.get("/api/cart", headers=_auth(token))
    assert cart.json()["items"][0]["dish_id"] == "D0001"


def test_yes_after_preview_places_order(client: TestClient) -> None:
    token = _token(client)
    _chat(client, token, "add D0001")
    _chat(client, token, "preview")
    placed = _chat(client, token, "yes")
    assert placed["order_id"] is not None
    cart = client.get("/api/cart", headers=_auth(token))
    assert cart.json()["items"] == []


def test_multi_turn_make_it_two(client: TestClient) -> None:
    token = _token(client)
    _chat(client, token, "add D0001")
    body = _chat(client, token, "make it two")
    cart = client.get("/api/cart", headers=_auth(token))
    assert cart.json()["items"][0]["quantity"] == 2
    assert body["order_id"] is None
