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
    body = response.json()
    assert "token" in body
    return str(body["token"])


def test_eval_token_returns_token(client: TestClient) -> None:
    response = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": ["peanut"], "city": "Bengaluru", "budget": 500},
    )
    assert response.status_code == 200
    assert isinstance(response.json()["token"], str)
    assert response.json()["token"]


def test_add_to_cart_rejects_allergen_dish(client: TestClient) -> None:
    token = _token(client, diet="veg", allergens=["tree_nut"])
    response = client.post(
        "/api/cart/add",
        json={"dish_id": "D0003", "quantity": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400
    assert "allergen" in response.json()["detail"].lower()


def test_add_to_cart_rejects_nonveg_for_veg_user(client: TestClient) -> None:
    token = _token(client, diet="veg", allergens=[])
    response = client.post(
        "/api/cart/add",
        json={"dish_id": "D0002", "quantity": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400
    assert "diet" in response.json()["detail"].lower()


def test_add_to_cart_rejects_non_jain_veg_for_jain_user(client: TestClient) -> None:
    token = _token(client, diet="jain", allergens=[])
    response = client.post(
        "/api/cart/add",
        json={"dish_id": "D0001", "quantity": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 400
    assert "diet" in response.json()["detail"].lower()


def test_add_to_cart_allows_safe_veg_dish(client: TestClient) -> None:
    token = _token(client, diet="veg", allergens=["peanut"])
    response = client.post(
        "/api/cart/add",
        json={"dish_id": "D0001", "quantity": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["items"][0]["dish_id"] == "D0001"
