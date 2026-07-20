"use client";

import { useState, useRef, useCallback, useEffect } from "react";
import type { Message } from "@/lib/types";
import { API_BASE } from "@/lib/api";

export function useChat(conversationId?: string | null) {
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [streamingContent, setStreamingContent] = useState("");
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const convRef = useRef<string | null>(null);

  useEffect(() => {
    setActiveConvId(conversationId || null);
    if (!conversationId) convRef.current = null;
  }, [conversationId]);

  const getConvId = useCallback(() => conversationId || convRef.current || `conv_${Date.now()}`, [conversationId]);

  const loadConversation = useCallback(async (convId: string) => {
    convRef.current = convId;
    setActiveConvId(convId);
    try {
      const res = await fetch(`${API_BASE}/api/chat/conversations/${convId}`);
      if (res.ok) {
        const data = await res.json();
        setMessages(data || []);
        return;
      }
    } catch { /* ignore */ }
    setMessages([]);
  }, []);

  const send = useCallback(async (text: string) => {
    if (!text.trim() || loading) return;

    const convId = getConvId();
    convRef.current = convId;

    const userMsg: Message = { role: "user", content: text, timestamp: new Date().toISOString() };
    setMessages((prev) => [...prev, userMsg]);
    setLoading(true);
    setStreamingContent("");

    try {
      const response = await fetch(`${API_BASE}/api/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text, conversation_id: convId }),
      });

      if (!response.ok || !response.body) throw new Error("No streaming");

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let fullText = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          const t = line.trim();
          if (!t || !t.startsWith("data: ")) continue;
          const data = t.slice(6);
          if (data === "[DONE]") continue;

          try {
            const parsed = JSON.parse(data);
            if (parsed.type === "chunk" && parsed.text) {
              fullText += parsed.text;
              setStreamingContent(fullText);
            } else if (parsed.type === "done") {
              if (parsed.conv_id) {
                convRef.current = parsed.conv_id;
                setActiveConvId(parsed.conv_id);
              }
              setMessages((prev) => [...prev, { role: "assistant", content: fullText, timestamp: new Date().toISOString() }]);
              setStreamingContent("");
            } else if (parsed.type === "error") {
              setMessages((prev) => [...prev, { role: "assistant", content: parsed.text, timestamp: new Date().toISOString() }]);
              setStreamingContent("");
            } else if (parsed.type === "demo") {
              setMessages((prev) => [...prev, { role: "assistant", content: "📋 **Modo demostración.** Ve a Configuración ⚙️ e ingresa tu API Key.", timestamp: new Date().toISOString() }]);
              setStreamingContent("");
            }
          } catch { /* ignore */ }
        }
      }
    } catch {
      try {
        const resp = await fetch(`${API_BASE}/api/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ message: text, conversation_id: convId }),
        });
        if (resp.ok) {
          const data = await resp.json();
          setMessages((prev) => [...prev, { role: "assistant", content: data.response, timestamp: new Date().toISOString() }]);
        }
      } catch {
        setMessages((prev) => [...prev, { role: "assistant", content: "🔌 **Error de conexión.** Verifica que el backend esté corriendo.", timestamp: new Date().toISOString() }]);
      }
    } finally {
      setLoading(false);
      setStreamingContent("");
    }
  }, [loading, getConvId]);

  const clear = useCallback(() => {
    setMessages([]);
    setStreamingContent("");
    setActiveConvId(null);
    convRef.current = null;
  }, []);

  return { messages, loading, streamingContent, activeConvId, send, clear, loadConversation, setMessages };
}
