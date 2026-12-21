from typing import Any

from fastapi.testclient import TestClient

MCP_HEADERS = {
    "Accept": "application/json, text/event-stream",
    "Content-Type": "application/json",
}


def _token(client: TestClient) -> str:
    response = client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500},
    )
    assert response.status_code == 200
    return str(response.json()["token"])


def _rpc(
    client: TestClient,
    token: str | None,
    method: str,
    params: dict[str, object] | None = None,
    rpc_id: int = 1,
) -> Any:
    headers = dict(MCP_HEADERS)
    if token:
        headers["Authorization"] = f"Bearer {token}"
    response = client.post(
        "/mcp",
        headers=headers,
        json={"jsonrpc": "2.0", "id": rpc_id, "method": method, "params": params or {}},
    )
    return response


def test_mcp_rejects_missing_token(client: TestClient) -> None:
    response = _rpc(client, None, "tools/list")
    assert response.status_code == 401


def test_mcp_lists_eight_tools(client: TestClient) -> None:
    token = _token(client)
    init = _rpc(
        client,
        token,
        "initialize",
        {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "twiggy-test", "version": "0"},
        },
    )
    assert init.status_code == 200
    listed = _rpc(client, token, "tools/list", rpc_id=2)
    assert listed.status_code == 200
    body = listed.json()
    names = {tool["name"] for tool in body["result"]["tools"]}
    assert names == {
        "search_restaurants",
        "get_menu",
        "add_to_cart",
        "view_cart",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
    }


def test_mcp_place_order_without_confirmation_fails(client: TestClient) -> None:
    token = _token(client)
    added = _rpc(
        client,
        token,
        "tools/call",
        {"name": "add_to_cart", "arguments": {"dish_id": "D0001", "quantity": 1}},
    )
    assert added.status_code == 200
    placed = _rpc(
        client,
        token,
        "tools/call",
        {"name": "place_order", "arguments": {}},
        rpc_id=3,
    )
    assert placed.status_code == 200
    result = placed.json()["result"]
    assert result.get("isError") is True or result.get("is_error") is True
