import { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkBreaks from "remark-breaks";
import { API_URL } from "../static";

export default function Main({ userId, userName, onLogout }) {
  const [messages, setMessages] = useState([
    {
      id: String(Math.random()),
      author: "bot",
      text:
        `**Cześć!** 👋\n` +
        `Jestem Zbigniew, Twój wirtualny asystent.\n` +
        `W czym mogę Ci pomóc?`
    }
  ]);
  const [input, setInput] = useState("");
  const [waitingBot, setWaitingBot] = useState(false);

  const listRef = useRef(null);
  const textareaRef = useRef(null);
  const abortRef = useRef(null);
  const prevTaHeightRef = useRef(0);

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTo({
        top: listRef.current.scrollHeight,
        behavior: "smooth",
      });
    }
  }, [messages.length, waitingBot]);

  const resizeTextarea = () => {
    const el = textareaRef.current;
    if (!el) return;
    const prev = prevTaHeightRef.current;
    el.style.height = "0px";
    const newH = Math.min(el.scrollHeight, 220);
    el.style.height = newH + "px";
    if (newH > prev) {
      requestAnimationFrame(() => {
        const doc = document.documentElement;
        window.scrollTo({
          top: Math.max(
            doc.scrollHeight,
            document.body.scrollHeight,
            doc.offsetHeight
          ),
          behavior: "smooth",
        });
      });
    }
    el.scrollTop = el.scrollHeight;
    prevTaHeightRef.current = newH;
  };

  useEffect(() => { resizeTextarea(); }, [input]);

  useEffect(() => {
    return () => {
      if (abortRef.current) abortRef.current.abort();
    };
  }, []);

  const canSend = input.trim().length > 0 && !waitingBot;

  const send = async (textArg) => {
    const raw = textArg ?? input;
    const text = raw.trim();
    if (!text || waitingBot) return;

    setMessages(prev => [...prev, { id: String(Math.random()), author: "user", text }]);
    setInput("");
    setWaitingBot(true);

    try {
      const controller = new AbortController();
      abortRef.current = controller;

      const res = await fetch(API_URL + '/chat', {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          user_id: userId,
          message: text,
          is_new: messages.length < 2 ? true : false,
        }),
        signal: controller.signal,
      });

      if (!res.ok) {
        const errText = await res.text().catch(() => "");
        throw new Error(`HTTP ${res.status} ${res.statusText}${errText ? ` – ${errText}` : ""}`);
      }

      const data = await res.json();
      const reply = typeof data?.reply === "string" ? data.reply : "*(Brak pola `reply` w odpowiedzi)*";

      setMessages(prev => [...prev, { id: String(Math.random()), author: "bot", text: reply }]);
    } catch (e) {
      setMessages(prev => [
        ...prev,
        {
          id: String(Math.random()),
          author: "bot",
          text: '**Ups…** coś poszło nie tak. Spróbuj ponownie później.'
        },
      ]);
    } finally {
      setWaitingBot(false);
      abortRef.current = null;
    }
  };

  const onKeyDown = (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  };

  const hasUserMessage = messages.some(m => m.author === "user");

  return (
    <>
      <div className="chat-topbar">
        <button className="logout-btn" onClick={onLogout}>
          ← Zmień użytkownika
        </button>
        <span className="userid-label">Zalogowano jako <b>{userName}</b></span>
      </div>

      <div className="chat-container">

        <div className="chat-window" ref={listRef}>
          {messages.map(m => (
            <div
              key={m.id}
              className={`message-row ${m.author === "user" ? "right" : "left"}`}
            >
              {m.author === "bot" && (
                <img className="avatar" src="/octopus.png" alt="bot" />
              )}

              <div className={`text-bubble ${m.author === "bot" ? "markdown" : ""}`}>
                {m.author === "bot" ? (
                  <ReactMarkdown
                    remarkPlugins={[remarkGfm, remarkBreaks]}
                    components={{
                      a: ({ node, ...props }) => (
                        <a {...props} target="_blank" rel="noopener noreferrer" />
                      ),
                      code({ inline, children, ...props }) {
                        return inline ? (
                          <code {...props}>{children}</code>
                        ) : (
                          <pre><code {...props}>{children}</code></pre>
                        );
                      },
                    }}
                  >
                    {m.text}
                  </ReactMarkdown>
                ) : (
                  <>{m.text}</>
                )}
              </div>

              {m.author === "user" && (
                <img className="avatar" src="/user.png" alt="you" />
              )}
            </div>
          ))}

          {waitingBot && (
            <div className="message-row left typing-row" aria-live="polite">
              <img className="avatar" src="/octopus.png" alt="bot" />
              <div className="text-bubble typing-bubble" aria-label="Bot typing">
                <span className="dot" />
                <span className="dot" />
                <span className="dot" />
              </div>
            </div>
          )}

          {!hasUserMessage && !waitingBot && (
            <div className="quick-suggestions-bar">
              <div className="quick-suggestions">
                <button className="quick-chip" onClick={() => send("Podaj mi koszty z zeszłego miesiąca.")}>
                  Podaj mi koszty z zeszłego miesiąca.
                </button>
                <button className="quick-chip" onClick={() => send("Zaproponuj mi nową ofertę.")}>
                  Zaproponuj mi nową ofertę.
                </button>
                <button className="quick-chip" onClick={() => send("Jaka jest moja obecna oferta?")}>
                  Jaka jest moja obecna oferta?
                </button>
              </div>
            </div>
          )}
        </div>

        <div className="chat-input">
          <div className="input-wrapper">
            <textarea
              ref={textareaRef}
              className="chat-field"
              placeholder="Napisz wiadomość…"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={onKeyDown}
              rows={1}
              disabled={waitingBot}
            />
            <button
              className="send-btn-inside"
              onClick={() => send()}
              disabled={!canSend}
              title={waitingBot ? "Poczekaj na odpowiedź bota" : "Wyślij"}
            >
              ➤
            </button>
          </div>
        </div>
      </div>
    </>
  );
}
