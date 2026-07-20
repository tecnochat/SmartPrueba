"use client";

import { useEffect, useRef, useState, useCallback, type FormEvent, type KeyboardEvent } from "react";
import MessageBubble from "./MessageBubble";
import { useChat } from "@/hooks/useChat";
import { useSpeechRecognition } from "@/hooks/useSpeechRecognition";
import type { Message } from "@/lib/types";

const WELCOME: Message = {
  role: "assistant",
  content: "Hola! Soy tu asistente de Google Sheets. ¿Qué te gustaría hacer hoy?",
  timestamp: new Date().toISOString(),
};

interface ChatUIProps {
  conversationId?: string | null;
  onNewConversation?: () => void;
  onConvCreated?: (convId: string) => void;
}

export default function ChatUI({ conversationId, onConvCreated }: ChatUIProps) {
  const { messages, loading, streamingContent, activeConvId, send, setMessages, loadConversation } = useChat(conversationId);
  const { isListening, transcript, isSupported, startListening, stopListening, resetTranscript } = useSpeechRecognition();
  const [input, setInput] = useState("");
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  const justSentRef = useRef(false);

  // Sincronizar transcripcion de voz con el input
  useEffect(() => {
    if (transcript) {
      setInput(transcript);
    }
  }, [transcript]);

  // Cargar conversacion cuando conversationId cambia a un valor valido
  useEffect(() => {
    if (conversationId) {
      loadConversation(conversationId);
    }
  }, [conversationId, loadConversation]);

  // Mostrar WELCOME cuando conversationId es null (nueva conversacion)
  useEffect(() => {
    if (!conversationId) {
      setMessages([WELCOME]);
    }
  }, [conversationId, setMessages]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  // Notificar al padre cuando se crea una conversacion nueva
  useEffect(() => {
    if (activeConvId && onConvCreated) {
      onConvCreated(activeConvId);
    }
  }, [activeConvId, onConvCreated]);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const text = input.trim();
    if (!text || loading || justSentRef.current) return;
    if (isListening) stopListening();
    resetTranscript();
    setInput("");
    justSentRef.current = true;
    send(text);
    setTimeout(() => { justSentRef.current = false; }, 500);
  };

  // Auto-resize del textarea al escribir
  const handleInputChange = useCallback((e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    // Ajustar altura automaticamente
    const ta = e.target;
    ta.style.height = "auto";
    ta.style.height = Math.min(ta.scrollHeight, 200) + "px";
  }, []);

  // Enter envia, Shift+Enter hace salto de linea
  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      // Use requestSubmit to avoid double-send on mobile IME
      e.currentTarget.form?.requestSubmit();
      if (inputRef.current) {
        inputRef.current.style.height = "auto";
      }
    }
  };

  const handleMicClick = () => {
    if (isListening) {
      stopListening();
      // Don't auto-send. Let user review text and press Send.
    } else {
      resetTranscript();
      setInput("");
      startListening();
    }
  };

  return (
    <div className="flex-1 flex flex-col h-full min-h-0" style={{ backgroundColor: "#14162B" }}>
      <div className="flex-1 overflow-y-auto px-4 py-6">
        <div className="max-w-3xl mx-auto space-y-4">
          {messages.map((msg, idx) => (<MessageBubble key={idx} message={msg} />))}
          {loading && streamingContent && (
            <MessageBubble message={{ role: "assistant", content: streamingContent, timestamp: new Date().toISOString() }} />
          )}
          {loading && !streamingContent && (
            <div className="flex gap-3">
              <div className="flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center" style={{ backgroundColor: "#2A2F4F", border: "1px solid #3A4065" }}>
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" style={{ color: "#22C55E" }}>
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                </svg>
              </div>
              <div className="rounded-2xl rounded-tl-sm px-4 py-3 shadow-main" style={{ backgroundColor: "#2A2F4F" }}>
                <div className="flex items-center gap-1">
                  <span className="w-2 h-2 rounded-full animate-bounce" style={{ backgroundColor: "#7D84A8", animationDelay: "0ms" }} />
                  <span className="w-2 h-2 rounded-full animate-bounce" style={{ backgroundColor: "#7D84A8", animationDelay: "150ms" }} />
                  <span className="w-2 h-2 rounded-full animate-bounce" style={{ backgroundColor: "#7D84A8", animationDelay: "300ms" }} />
                </div>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>
      </div>

      <div className="border-t px-2 sm:px-4 py-3 shrink-0" style={{ borderColor: "#2E3354", backgroundColor: "#20233C" }}>
        <form onSubmit={handleSubmit} className="max-w-3xl mx-auto flex gap-1.5 sm:gap-2 items-end pb-2">
          <textarea
            ref={inputRef}
            value={input}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
            placeholder={isListening ? "Escuchando..." : "Mensaje... (Enter = enviar, Shift+Enter = nueva linea)"}
            disabled={loading || isListening}
            rows={1}
            className="flex-1 min-w-0 px-3 sm:px-4 py-2.5 sm:py-3 rounded-xl text-sm focus:outline-none transition-shadow disabled:opacity-50 disabled:cursor-not-allowed resize-none overflow-y-auto"
            style={{ backgroundColor: "#232744", border: isListening ? "1px solid #EF4444" : "1px solid #383F67", color: "#FFFFFF", caretColor: "#22C55E", outline: "none", maxHeight: "200px", lineHeight: "1.5" }}
            onFocus={(e) => { if (!isListening) { e.target.style.borderColor = "#22C55E"; e.target.style.boxShadow = "0 0 0 2px rgba(34, 197, 94, 0.2)"; } }}
            onBlur={(e) => { e.target.style.borderColor = isListening ? "#EF4444" : "#383F67"; e.target.style.boxShadow = "none"; }}
          />

          {/* Boton de microfono */}
          {isSupported && (
            <button
              type="button"
              onClick={handleMicClick}
              disabled={loading}
              className="p-2.5 sm:p-3 rounded-xl transition-all flex items-center justify-center flex-shrink-0"
              style={{ backgroundColor: isListening ? "#EF4444" : "#2D3254", color: isListening ? "#FFFFFF" : "#7D84A8", minWidth: "40px", minHeight: "40px" }}
              aria-label={isListening ? "Detener grabacion" : "Grabar voz"}
            >
              {isListening ? (
                <svg className="w-5 h-5 animate-pulse" fill="currentColor" viewBox="0 0 24 24">
                  <rect x="6" y="5" width="4" height="14" rx="1" />
                  <rect x="14" y="5" width="4" height="14" rx="1" />
                </svg>
              ) : (
                <svg className="w-5 h-5" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 11a7 7 0 01-7 7m0 0a7 7 0 01-7-7m7 7v4m0 0H8m4 0h4m-4-8a3 3 0 01-3-3V5a3 3 0 116 0v6a3 3 0 01-3 3z" />
                </svg>
              )}
            </button>
          )}

          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="p-2.5 sm:p-3 rounded-xl flex items-center justify-center flex-shrink-0 transition-all disabled:opacity-40 disabled:cursor-not-allowed"
            style={{ background: loading || !input.trim() ? "#2D3254" : "#22C55E", minWidth: "40px", minHeight: "40px" }}
            aria-label="Enviar mensaje"
          >
            {loading ? (
              <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24" style={{ color: "#fff" }}>
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
              </svg>
            ) : (
              <svg className="w-5 h-5" viewBox="0 0 24 24" style={{ color: "#fff" }}>
                <path fill="currentColor" d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" />
              </svg>
            )}
          </button>
        </form>
      </div>
    </div>
  );
}
