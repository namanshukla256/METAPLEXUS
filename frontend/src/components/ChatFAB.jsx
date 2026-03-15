import { useState } from "react";
import { useLocation } from "react-router-dom";

import { ChatPanel } from "./ChatPanel";

export function ChatFAB() {
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState("floating"); // "floating" | "sidebar"
  const [hasBeenOpened, setHasBeenOpened] = useState(false);
  const location = useLocation();

  const jobIdMatch = location.pathname.match(/^\/jobs\/([^/]+)$/);
  const jobId = jobIdMatch ? jobIdMatch[1] : undefined;

  function handleToggle() {
    setOpen((v) => !v);
    if (!hasBeenOpened) setHasBeenOpened(true);
  }

  function handleSwitchMode() {
    setMode((m) => (m === "floating" ? "sidebar" : "floating"));
  }

  return (
    <>
      {open && (
        <div className={mode === "sidebar" ? "chat-sidebar" : "chat-floating"}>
          <div className="chat-mode-bar">
            <button
              className={`chat-mode-btn${mode === "floating" ? " active" : ""}`}
              type="button"
              onClick={() => setMode("floating")}
              title="Floating popup"
            >
              Popup
            </button>
            <button
              className={`chat-mode-btn${mode === "sidebar" ? " active" : ""}`}
              type="button"
              onClick={() => setMode("sidebar")}
              title="Full sidebar"
            >
              Sidebar
            </button>
          </div>
          <ChatPanel jobId={jobId} open={true} onClose={() => setOpen(false)} inline />
        </div>
      )}
      <button
        className={`chat-fab${!hasBeenOpened && !open ? " chat-fab-pulse" : ""}`}
        onClick={handleToggle}
        type="button"
        title={open ? "Close AI chat" : "Ask AI about your results"}
      >
        {open ? "\u00D7" : "\uD83E\uDDEC Ask AI"}
      </button>
      {!hasBeenOpened && !open && (
        <div className="chat-fab-hint">Ask AI about your results</div>
      )}
    </>
  );
}
