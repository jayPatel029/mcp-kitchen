from fastapi.testclient import TestClient


def test_genie_stream_sends_reply_tools_and_cart(client: TestClient) -> None:
    token = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500},
    ).json()["token"]
    response = client.post(
        "/api/genie/chat/stream",
        json={"message": "add D0001"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200
    assert "text/event-stream" in response.headers["content-type"]
    body = response.text
    assert "data:" in body
    assert "add_to_cart" in body
    assert "D0001" in body
