from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver.exceptions import ToolError
from mcp.server.transport_security import TransportSecuritySettings
from pydantic import AnyHttpUrl
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.applications import Starlette

from twiggy import commerce
from twiggy.auth import hash_token
from twiggy.commerce import CommerceError
from twiggy.db import session_scope
from twiggy.models import User

RESOURCE = "http://127.0.0.1:8000/mcp"


class EvalTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        with session_scope() as session:
            user = session.scalar(select(User).where(User.token_hash == hash_token(token)))
            if user is None:
                return None
            user_id = str(user.id)
        return AccessToken(
            token=token,
            client_id=user_id,
            scopes=["twiggy"],
            resource=RESOURCE,
            subject=user_id,
        )


def current_user_id() -> int:
    access = get_access_token()
    if access is None or access.subject is None:
        raise ToolError("missing or invalid token")
    return int(access.subject)


def load_user(session: Session, user_id: int) -> User:
    user = session.get(User, user_id)
    if user is None:
        raise ToolError("missing or invalid token")
    return user


def run_tool(fn: object) -> dict[str, object]:
    try:
        result = fn()  # type: ignore[operator]
    except CommerceError as exc:
        raise ToolError(exc.detail) from exc
    if not isinstance(result, dict):
        raise ToolError("tool failed")
    return result


def build_mcp() -> MCPServer:
    mcp = MCPServer(
        "Twiggy",
        instructions=(
            "Search and order food. Call preview_order before place_order. "
            "place_order needs the confirmation_id from preview_order."
        ),
        token_verifier=EvalTokenVerifier(),
        auth=AuthSettings(
            issuer_url=AnyHttpUrl("http://127.0.0.1:8000"),
            resource_server_url=AnyHttpUrl(RESOURCE),
            required_scopes=["twiggy"],
            validate_token_resource=False,
        ),
    )

    @mcp.tool()
    def search_restaurants(
        city: str,
        cuisine: str | None = None,
        veg: bool | None = None,
        max_price: int | None = None,
        min_rating: float | None = None,
        max_eta_minutes: int | None = None,
    ) -> dict[str, object]:
        """Search restaurants by city and optional filters."""
        current_user_id()

        def _run() -> dict[str, object]:
            with session_scope() as session:
                return commerce.list_restaurants(
                    session,
                    city=city,
                    cuisine=cuisine,
                    veg=veg,
                    max_price=max_price,
                    min_rating=min_rating,
                    max_eta_minutes=max_eta_minutes,
                )

        return run_tool(_run)

    @mcp.tool()
    def get_menu(restaurant_id: str) -> dict[str, object]:
        """Return the menu for one restaurant id such as R001."""
        current_user_id()

        def _run() -> dict[str, object]:
            with session_scope() as session:
                return commerce.get_menu(session, restaurant_id)

        return run_tool(_run)

    @mcp.tool()
    def add_to_cart(dish_id: str, quantity: int = 1) -> dict[str, object]:
        """Add a dish to the caller's cart. Diet and allergens are checked in code."""
        user_id = current_user_id()

        def _run() -> dict[str, object]:
            with session_scope() as session:
                return commerce.add_to_cart(session, load_user(session, user_id), dish_id, quantity)

        return run_tool(_run)

    @mcp.tool()
    def view_cart() -> dict[str, object]:
        """Show the caller's cart."""
        user_id = current_user_id()
        with session_scope() as session:
            return commerce.cart_payload(session, user_id)

    @mcp.tool()
    def preview_order() -> dict[str, object]:
        """Preview the cart and return a confirmation id."""
        user_id = current_user_id()

        def _run() -> dict[str, object]:
            with session_scope() as session:
                return commerce.preview_order(session, load_user(session, user_id))

        return run_tool(_run)

    @mcp.tool()
    def place_order(confirmation_id: str) -> dict[str, object]:
        """Place the cart. Needs a valid unused confirmation id from preview_order."""
        user_id = current_user_id()

        def _run() -> dict[str, object]:
            with session_scope() as session:
                return commerce.place_order(session, load_user(session, user_id), confirmation_id)

        return run_tool(_run)

    @mcp.tool()
    def track_order(order_id: int) -> dict[str, object]:
        """Track one order that belongs to the caller."""
        user_id = current_user_id()

        def _run() -> dict[str, object]:
            with session_scope() as session:
                return commerce.track_order(session, load_user(session, user_id), order_id)

        return run_tool(_run)

    @mcp.tool()
    def cancel_order(order_id: int) -> dict[str, object]:
        """Cancel one order that belongs to the caller, if it is not delivered."""
        user_id = current_user_id()

        def _run() -> dict[str, object]:
            with session_scope() as session:
                return commerce.cancel_order(session, load_user(session, user_id), order_id)

        return run_tool(_run)

    return mcp


def mcp_http_app(mcp: MCPServer) -> Starlette:
    security = TransportSecuritySettings(
        allowed_hosts=[
            "127.0.0.1",
            "127.0.0.1:*",
            "localhost",
            "localhost:*",
            "testserver",
            "testserver:*",
        ]
    )
    return mcp.streamable_http_app(
        json_response=True,
        stateless_http=True,
        transport_security=security,
    )
