import { useEffect, useRef, useState } from "react";

import { useChat } from "../hooks/useChat";

function ChatMessage({ message }) {
  const isUser = message.role === "user";
  return (
    <div className={`chat-msg ${isUser ? "chat-msg-user" : "chat-msg-ai"}`}>
      <div className="chat-msg-label">{isUser ? "You" : "MetaPlexus AI"}</div>
      <div className="chat-msg-body">{message.content || "\u2026"}</div>
    </div>
  );
}

function ChatInput({ onSend, disabled }) {
  const [value, setValue] = useState("");
  const inputRef = useRef(null);

  function handleSubmit(e) {
    e.preventDefault();
    if (!value.trim() || disabled) return;
    onSend(value.trim());
    setValue("");
  }

  useEffect(() => {
    if (!disabled && inputRef.current) {
      inputRef.current.focus();
    }
  }, [disabled]);

  return (
    <form className="chat-input-row" onSubmit={handleSubmit}>
      <input
        ref={inputRef}
        className="chat-input"
        type="text"
        placeholder={disabled ? "Thinking\u2026" : "Ask about your results\u2026"}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        disabled={disabled}
      />
      <button className="chat-send-btn" type="submit" disabled={disabled || !value.trim()}>
        Send
      </button>
    </form>
  );
}

export function ChatPanel({ jobId, open, onClose, inline }) {
  const { messages, isStreaming, error, sendMessage, clearHistory } = useChat({ jobId });
  const listRef = useRef(null);

  useEffect(() => {
    if (listRef.current) {
      listRef.current.scrollTop = listRef.current.scrollHeight;
    }
  }, [messages]);

  if (!open) return null;

  return (
    <div className={inline ? "chat-inline" : "chat-drawer"}>
      <div className="chat-header">
        <div className="chat-header-title">MetaPlexus AI</div>
        <div className="chat-header-actions">
          <button className="chat-icon-btn" type="button" onClick={clearHistory} title="Clear chat">
            Clear
          </button>
          <button className="chat-icon-btn" type="button" onClick={onClose} title="Close chat">
            &times;
          </button>
        </div>
      </div>

      <div className="chat-messages" ref={listRef}>
        {messages.length === 0 && (
          <div className="chat-empty">
            <div className="chat-empty-title">Ask a question</div>
            <div className="chat-empty-hint">
              Try: &ldquo;What species were found?&rdquo; or &ldquo;How many reads were classified?&rdquo;
            </div>
          </div>
        )}
        {messages.map((msg, i) => (
          <ChatMessage key={i} message={msg} />
        ))}
        {isStreaming && (
          <div className="chat-thinking">
            <span className="chat-thinking-dot" />
            <span className="chat-thinking-dot" />
            <span className="chat-thinking-dot" />
          </div>
        )}
      </div>

      {error && <div className="chat-error">{error}</div>}

      <ChatInput onSend={sendMessage} disabled={isStreaming} />
    </div>
  );
}
