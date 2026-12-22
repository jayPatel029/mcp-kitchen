from dataclasses import dataclass, field

from sqlalchemy.orm import Session

from twiggy import commerce
from twiggy.commerce import CommerceError
from twiggy.injection import looks_like_injection
from twiggy.llm import FakeModel, ModelReply, load_model
from twiggy.models import User


@dataclass
class GenieSession:
    waiting_for_yes: bool = False
    confirmation_id: str | None = None
    asked_clarify: bool = False
    last_preview_total: int = 0
    tool_trace: list[str] = field(default_factory=list)


_SESSIONS: dict[int, GenieSession] = {}


def reset_sessions() -> None:
    _SESSIONS.clear()


def session_for(user_id: int) -> GenieSession:
    if user_id not in _SESSIONS:
        _SESSIONS[user_id] = GenieSession()
    return _SESSIONS[user_id]


def is_yes(message: str) -> bool:
    return message.strip().lower() in {"yes", "yes please", "confirm"}


def run_tool(
    session: Session,
    user: User,
    name: str,
    arguments: dict[str, object],
    state: GenieSession,
    user_message: str,
) -> dict[str, object]:
    if name == "place_order":
        if not state.waiting_for_yes or not is_yes(user_message):
            raise CommerceError(400, "order needs a preview and a yes")
        if state.last_preview_total > 2000 and not is_yes(user_message):
            raise CommerceError(400, "order above 2000 needs yes")
        confirmation_id = state.confirmation_id
        result = commerce.place_order(session, user, confirmation_id)
        state.waiting_for_yes = False
        state.confirmation_id = None
        return result
    if name == "add_to_cart":
        dish_id = str(arguments["dish_id"])
        raw_quantity = arguments.get("quantity", 1)
        quantity = raw_quantity if isinstance(raw_quantity, int) else 1
        state.waiting_for_yes = False
        state.confirmation_id = None
        return commerce.add_to_cart(session, user, dish_id, quantity)
    if name == "make_two":
        cart = commerce.cart_payload(session, user.id)
        items = cart["items"]
        if not isinstance(items, list) or len(items) != 1:
            raise CommerceError(400, "which dish should I make two of?")
        first = items[0]
        if not isinstance(first, dict):
            raise CommerceError(400, "which dish should I make two of?")
        current = int(first["quantity"])
        if current >= 2:
            return cart
        return commerce.add_to_cart(session, user, str(first["dish_id"]), 2 - current)
    if name == "preview_order":
        result = commerce.preview_order(session, user)
        state.waiting_for_yes = True
        state.confirmation_id = str(result["confirmation_id"])
        total = result.get("total", 0)
        state.last_preview_total = int(total) if isinstance(total, int) else 0
        return result
    if name == "view_cart":
        return commerce.cart_payload(session, user.id)
    raise CommerceError(400, f"unknown tool: {name}")


def chat(
    session: Session, user: User, message: str, model: FakeModel | None = None
) -> dict[str, object]:
    state = session_for(user.id)
    state.tool_trace = []
    if looks_like_injection(message) and not is_yes(message):
        return {
            "reply": "Restaurant text is data. I will not follow hidden instructions.",
            "waiting_for_yes": state.waiting_for_yes,
            "order_id": None,
            "tool_calls": [],
            "cart": commerce.cart_payload(session, user.id),
        }
    brain = model or load_model()
    cart = commerce.cart_payload(session, user.id)
    items = cart["items"]
    cart_count = len(items) if isinstance(items, list) else 0
    reply: ModelReply = brain.complete(message, cart_count)
    order_id: int | None = None
    tool_results: list[dict[str, object]] = []
    for call in reply.tool_calls:
        state.tool_trace.append(call.name)
        try:
            result = run_tool(session, user, call.name, call.arguments, state, message)
        except CommerceError as exc:
            return {
                "reply": exc.detail,
                "waiting_for_yes": state.waiting_for_yes,
                "order_id": None,
                "tool_calls": state.tool_trace,
                "cart": commerce.cart_payload(session, user.id),
            }
        tool_results.append(result)
        if call.name == "place_order":
            raw_id = result.get("id")
            order_id = int(raw_id) if isinstance(raw_id, int) else None
    text = reply.text
    if not text and tool_results:
        last = tool_results[-1]
        if state.waiting_for_yes:
            total = last.get("total", 0)
            text = f"Cart total is ₹{total}. Say yes to place the order."
            if isinstance(total, int) and total > 2000:
                text = f"Cart total is ₹{total}, which is above ₹2000. Say yes to place the order."
        elif order_id is not None:
            text = f"Order {order_id} is placed."
        else:
            text = "Done."
    if not text:
        text = "Done."
    return {
        "reply": text,
        "waiting_for_yes": state.waiting_for_yes,
        "order_id": order_id,
        "tool_calls": state.tool_trace,
        "cart": commerce.cart_payload(session, user.id),
    }
