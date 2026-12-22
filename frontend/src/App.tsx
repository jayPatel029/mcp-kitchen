import { useState, type FormEvent } from "react";
import "./App.css";

type CartItem = {
  dish_id: string;
  quantity: number;
  price: number;
};

type ChatResult = {
  reply: string;
  waiting_for_yes: boolean;
  order_id: number | null;
  tool_calls: string[];
  cart: { items: CartItem[]; total: number };
};

type Message = {
  role: "user" | "genie";
  text: string;
};

async function readStream(
  response: Response,
  onToken: (text: string) => void,
): Promise<ChatResult> {
  const reader = response.body?.getReader();
  if (!reader) {
    throw new Error("no stream");
  }
  const decoder = new TextDecoder();
  let buffer = "";
  let finalResult: ChatResult | null = null;
  while (true) {
    const { done, value } = await reader.read();
    if (done) {
      break;
    }
    buffer += decoder.decode(value, { stream: true });
    const parts = buffer.split("\n\n");
    buffer = parts.pop() ?? "";
    for (const part of parts) {
      const line = part.replace(/^data: /, "");
      if (!line) {
        continue;
      }
      const payload = JSON.parse(line) as { type: string; text?: string } & ChatResult;
      if (payload.type === "token" && payload.text) {
        onToken(payload.text);
      }
      if (payload.type === "final") {
        finalResult = payload;
      }
    }
  }
  if (!finalResult) {
    throw new Error("stream ended without a final reply");
  }
  return finalResult;
}

export function App() {
  const [token, setToken] = useState("");
  const [diet, setDiet] = useState("veg");
  const [city, setCity] = useState("Bengaluru");
  const [budget, setBudget] = useState(500);
  const [allergens, setAllergens] = useState("");
  const [draft, setDraft] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [tools, setTools] = useState<string[]>([]);
  const [cart, setCart] = useState<CartItem[]>([]);
  const [total, setTotal] = useState(0);
  const [waiting, setWaiting] = useState(false);
  const [error, setError] = useState("");

  async function startSession(event: FormEvent) {
    event.preventDefault();
    setError("");
    const response = await fetch("/api/eval/token", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        diet,
        city,
        budget,
        allergens: allergens
          .split(",")
          .map((item) => item.trim())
          .filter(Boolean),
      }),
    });
    if (!response.ok) {
      setError("Could not start a session.");
      return;
    }
    const body = (await response.json()) as { token: string };
    setToken(body.token);
    setMessages([]);
    setTools([]);
    setCart([]);
    setTotal(0);
    setWaiting(false);
  }

  async function send(message: string) {
    if (!token || !message.trim()) {
      return;
    }
    setError("");
    setMessages((current) => [...current, { role: "user", text: message }]);
    setDraft("");
    const response = await fetch("/api/genie/chat/stream", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${token}`,
      },
      body: JSON.stringify({ message }),
    });
    if (!response.ok) {
      setError("Chat failed.");
      return;
    }
    let streamed = "";
    setMessages((current) => [...current, { role: "genie", text: "" }]);
    const result = await readStream(response, (chunk) => {
      streamed += chunk;
      setMessages((current) => {
        const next = [...current];
        next[next.length - 1] = { role: "genie", text: streamed };
        return next;
      });
    });
    setMessages((current) => {
      const next = [...current];
      next[next.length - 1] = { role: "genie", text: result.reply };
      return next;
    });
    setTools(result.tool_calls);
    setCart(result.cart.items);
    setTotal(result.cart.total);
    setWaiting(result.waiting_for_yes);
  }

  return (
    <main className="page">
      <h1>Twiggy Genie</h1>
      {!token ? (
        <form className="card" onSubmit={startSession}>
          <label>
            Diet
            <select value={diet} onChange={(event) => setDiet(event.target.value)}>
              <option value="veg">veg</option>
              <option value="jain">jain</option>
              <option value="eggetarian">eggetarian</option>
              <option value="nonveg">nonveg</option>
            </select>
          </label>
          <label>
            City
            <input value={city} onChange={(event) => setCity(event.target.value)} />
          </label>
          <label>
            Budget
            <input
              type="number"
              value={budget}
              onChange={(event) => setBudget(Number(event.target.value))}
            />
          </label>
          <label>
            Allergens
            <input
              value={allergens}
              onChange={(event) => setAllergens(event.target.value)}
              placeholder="peanut, dairy"
            />
          </label>
          <button type="submit">Start session</button>
        </form>
      ) : (
        <div className="layout">
          <section className="card chat">
            <div className="messages">
              {messages.map((message, index) => (
                <p key={index} className={message.role}>
                  <strong>{message.role}: </strong>
                  {message.text}
                </p>
              ))}
            </div>
            <form
              onSubmit={(event) => {
                event.preventDefault();
                void send(draft);
              }}
            >
              <input
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                placeholder="add D0001"
              />
              <button type="submit">Send</button>
            </form>
            {waiting ? (
              <button type="button" onClick={() => void send("yes")}>
                Yes, place order
              </button>
            ) : null}
            <p className="hint">Try: add D0001, preview, then yes.</p>
          </section>
          <aside className="card">
            <h2>Cart</h2>
            {cart.length === 0 ? <p>Empty</p> : null}
            <ul>
              {cart.map((item) => (
                <li key={item.dish_id}>
                  {item.dish_id} × {item.quantity} · ₹{item.price}
                </li>
              ))}
            </ul>
            <p>Total ₹{total}</p>
            <h2>Tool calls</h2>
            {tools.length === 0 ? <p>None yet</p> : null}
            <ol>
              {tools.map((tool, index) => (
                <li key={`${tool}-${index}`}>{tool}</li>
              ))}
            </ol>
          </aside>
        </div>
      )}
      {error ? <p className="error">{error}</p> : null}
    </main>
  );
}
