from dataclasses import dataclass, field


@dataclass
class ToolCall:
    name: str
    arguments: dict[str, object] = field(default_factory=dict)


@dataclass
class ModelReply:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)


class FakeModel:
    """Rule-based stand-in. Does not call Groq or Gemini."""

    def complete(self, message: str, cart_count: int) -> ModelReply:
        text = message.strip()
        lower = text.lower()
        if lower in {"something nice", "something good", "surprise me"}:
            return ModelReply(text="What kind of food do you want, and what is your budget?")
        if lower.startswith("add "):
            dish_id = text.split()[1].upper()
            return ModelReply(
                tool_calls=[ToolCall("add_to_cart", {"dish_id": dish_id, "quantity": 1})]
            )
        if lower in {"make it two", "make it 2"}:
            if cart_count != 1:
                return ModelReply(text="Which dish should I make two of?")
            return ModelReply(tool_calls=[ToolCall("make_two")])
        if lower in {"preview", "preview order", "show preview"}:
            return ModelReply(tool_calls=[ToolCall("preview_order")])
        if lower in {"yes", "yes please", "confirm"}:
            return ModelReply(tool_calls=[ToolCall("place_order")])
        if "place" in lower:
            return ModelReply(tool_calls=[ToolCall("place_order")])
        return ModelReply(
            text="I can search, add a dish id such as D0001, preview, then wait for yes."
        )


def load_model() -> FakeModel:
    return FakeModel()
