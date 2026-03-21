import { useState } from "react";
import { useLocation } from "react-router-dom";

import { ChatPanel } from "./ChatPanel";

export function ChatFAB() {
  const [open, setOpen] = useState(false);
  const [minimized, setMinimized] = useState(false);
  const [mode, setMode] = useState("floating");
  const [hasBeenOpened, setHasBeenOpened] = useState(false);
  const location = useLocation();

  const jobIdMatch = location.pathname.match(/^\/jobs\/([^/]+)$/);
  const jobId = jobIdMatch ? jobIdMatch[1] : undefined;

  function handleToggle() {
    if (minimized) {
      setMinimized(false);
      return;
    }
    setOpen((v) => !v);
    if (!hasBeenOpened) setHasBeenOpened(true);
  }

  function handleMinimize() {
    setOpen(false);
    setMinimized(true);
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
            >
              Popup
            </button>
            <button
              className={`chat-mode-btn${mode === "sidebar" ? " active" : ""}`}
              type="button"
              onClick={() => setMode("sidebar")}
            >
              Sidebar
            </button>
            <button
              className="chat-mode-btn"
              type="button"
              onClick={handleMinimize}
              title="Minimize"
              style={{ marginLeft: "auto" }}
            >
              _
            </button>
          </div>
          <ChatPanel jobId={jobId} open={true} onClose={() => setOpen(false)} inline />
        </div>
      )}
      <button
        className={`chat-fab${minimized ? " chat-fab-mini" : ""}${!hasBeenOpened && !open && !minimized ? " chat-fab-pulse" : ""}`}
        onClick={handleToggle}
        type="button"
        title={open ? "Close AI chat" : minimized ? "Restore AI chat" : "Ask AI about your results"}
      >
        {open ? "\u00D7" : minimized ? "\uD83E\uDDEC" : "\uD83E\uDDEC Ask AI"}
      </button>
      {!hasBeenOpened && !open && !minimized && (
        <div className="chat-fab-hint">Ask AI about your results</div>
      )}
    </>
  );
}
