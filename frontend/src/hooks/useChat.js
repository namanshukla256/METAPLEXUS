import { useCallback, useRef, useState } from "react";

import { deleteChatSession, streamChatMessage } from "../lib/chatApi";

export function useChat({ jobId } = {}) {
  const [messages, setMessages] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState(null);
  const sessionIdRef = useRef(crypto.randomUUID());
  const cancelRef = useRef(null);

  const sendMessage = useCallback(
    (text) => {
      if (!text.trim() || isStreaming) return;

      setError(null);
      const userMsg = { role: "user", content: text, timestamp: new Date().toISOString() };
      const assistantMsg = { role: "assistant", content: "", timestamp: null };

      setMessages((prev) => [...prev, userMsg, assistantMsg]);
      setIsStreaming(true);

      cancelRef.current = streamChatMessage({
        message: text,
        sessionId: sessionIdRef.current,
        jobId,
        onToken: (token) => {
          setMessages((prev) => {
            const updated = [...prev];
            const last = updated[updated.length - 1];
            updated[updated.length - 1] = { ...last, content: last.content + token };
            return updated;
          });
        },
        onDone: (returnedSessionId) => {
          if (returnedSessionId) {
            sessionIdRef.current = returnedSessionId;
          }
          setMessages((prev) => {
            const updated = [...prev];
            const last = updated[updated.length - 1];
            updated[updated.length - 1] = { ...last, timestamp: new Date().toISOString() };
            return updated;
          });
          setIsStreaming(false);
          cancelRef.current = null;
        },
        onError: (err) => {
          setError(err.message);
          setMessages((prev) => {
            const updated = [...prev];
            const last = updated[updated.length - 1];
            updated[updated.length - 1] = {
              ...last,
              content: last.content || "Failed to get a response. Is the backend running?",
              timestamp: new Date().toISOString(),
            };
            return updated;
          });
          setIsStreaming(false);
          cancelRef.current = null;
        },
      });
    },
    [isStreaming, jobId],
  );

  const clearHistory = useCallback(() => {
    if (cancelRef.current) {
      cancelRef.current();
      cancelRef.current = null;
    }
    deleteChatSession(sessionIdRef.current).catch(() => {});
    sessionIdRef.current = crypto.randomUUID();
    setMessages([]);
    setIsStreaming(false);
    setError(null);
  }, []);

  return {
    messages,
    isStreaming,
    error,
    sessionId: sessionIdRef.current,
    sendMessage,
    clearHistory,
  };
}
