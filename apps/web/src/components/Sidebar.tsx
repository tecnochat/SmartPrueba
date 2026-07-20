"use client";

import { useState, useEffect } from "react";
import { API_BASE } from "@/lib/api";

interface SidebarProps {
  onClose: () => void;
  activeConvId?: string | null;
  onSelectConv: (id: string | null) => void;
  refreshKey?: number;
}

interface Conversation {
  conversation_id: string;
  title: string;
  created_at: string;
  message_count: number;
}

function formatDate(isoString?: string): string {
  if (!isoString) return "";
  const date = new Date(isoString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffDays = Math.floor(diffMs / 86400000);
  if (diffDays === 0) return "Hoy";
  if (diffDays === 1) return "Ayer";
  if (diffDays < 7) return `Hace ${diffDays} días`;
  return date.toLocaleDateString("es-ES", { day: "numeric", month: "short" });
}

export default function Sidebar({ onClose, activeConvId, onSelectConv, refreshKey }: SidebarProps) {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [loading, setLoading] = useState(true);
  const [deleting, setDeleting] = useState<string | null>(null);
  const [showConfirmAll, setShowConfirmAll] = useState(false);

  useEffect(() => {
    fetchConversations();
  }, [refreshKey]);

  const fetchConversations = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/chat/conversations`);
      if (res.ok) {
        const data = await res.json();
        setConversations(data);
      }
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteConv = async (e: React.MouseEvent, convId: string) => {
    e.stopPropagation();
    if (deleting) return;
    setDeleting(convId);
    try {
      await fetch(`${API_BASE}/api/chat/conversations/${convId}`, { method: "DELETE" });
      setConversations((prev) => prev.filter((c) => c.conversation_id !== convId));
      if (activeConvId === convId) {
        onSelectConv(null);
      }
    } catch {
      // ignore
    } finally {
      setDeleting(null);
    }
  };

  const handleDeleteAll = async () => {
    setShowConfirmAll(true);
  };

  const confirmDeleteAll = async () => {
    setShowConfirmAll(false);
    setDeleting("__all__");
    try {
      await fetch(`${API_BASE}/api/chat/history`, { method: "DELETE" });
      setConversations([]);
      onSelectConv(null);
    } catch {
      // ignore
    } finally {
      setDeleting(null);
    }
  };

  const handleNewConv = () => {
    onSelectConv(null);
    onClose();
  };

  return (
    <div className="w-72 h-full flex flex-col" style={{ backgroundColor: "#20233C" }}>
      <div className="p-4 border-b border-surface-border">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xs font-semibold uppercase tracking-wider" style={{ color: "#7D84A8" }}>Historial</h2>
          <button onClick={onClose} className="p-1.5 hover:bg-dark-hover rounded-lg transition-colors md:hidden" aria-label="Cerrar menú">
            <svg className="w-4 h-4" style={{ color: "#7D84A8" }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>
        <button
          onClick={handleNewConv}
          className="w-full flex items-center justify-center gap-2 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors text-white"
          style={{ background: "linear-gradient(90deg, #22C55E 0%, #4ADE80 100%)" }}
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          Nueva conversación
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-2 space-y-0.5">
        {loading ? (
          <div className="text-center py-8">
            <p className="text-sm" style={{ color: "#7D84A8" }}>Cargando...</p>
          </div>
        ) : conversations.length === 0 ? (
          <div className="text-center py-8">
            <svg className="w-8 h-8 mx-auto mb-2" style={{ color: "#3A4065" }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
            </svg>
            <p className="text-sm" style={{ color: "#7D84A8" }}>Sin conversaciones</p>
            <p className="text-xs mt-1" style={{ color: "#5A5F8A" }}>Envía un mensaje para empezar</p>
          </div>
        ) : (
          conversations.map((conv) => (
            <div
              key={conv.conversation_id}
              className={`group relative w-full text-left rounded-lg text-sm transition-colors ${
                activeConvId === conv.conversation_id ? "bg-green-500/20" : "hover:bg-dark-hover"
              }`}
            >
              <button
                onClick={() => { onSelectConv(conv.conversation_id); onClose(); }}
                className="w-full text-left px-3 py-2.5 pr-8"
                style={{ color: activeConvId === conv.conversation_id ? "#FFFFFF" : "#B8BED8" }}
              >
                <div className="flex items-start gap-2">
                  <svg className="w-4 h-4 mt-0.5 flex-shrink-0" style={{ color: "#7D84A8" }} fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
                  </svg>
                  <div className="min-w-0 flex-1">
                    <p className="truncate font-medium">{conv.title}</p>
                    <p className="text-xs mt-0.5" style={{ color: "#7D84A8" }}>
                      {formatDate(conv.created_at)} · {conv.message_count} msgs
                    </p>
                  </div>
                </div>
              </button>

              {/* Botón eliminar individual (aparece al hover) */}
              <button
                onClick={(e) => handleDeleteConv(e, conv.conversation_id)}
                disabled={deleting === conv.conversation_id}
                className="absolute right-1 top-1/2 -translate-y-1/2 p-1.5 rounded-lg opacity-0 group-hover:opacity-100 transition-opacity hover:bg-red-500/20"
                style={{ color: deleting === conv.conversation_id ? "#EF4444" : "#7D84A8" }}
                aria-label="Eliminar conversación"
                title="Eliminar conversación"
              >
                {deleting === conv.conversation_id ? (
                  <svg className="w-3.5 h-3.5 animate-spin" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                ) : (
                  <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                  </svg>
                )}
              </button>
            </div>
          ))
        )}
      </div>

      <div className="p-4 border-t border-surface-border space-y-2">
        <div className="flex justify-between items-center">
          <p className="text-xs" style={{ color: "#7D84A8" }}>SmartSheets v0.1</p>
          <button onClick={fetchConversations} className="text-xs underline" style={{ color: "#22C55E" }}>Actualizar</button>
        </div>
        {conversations.length > 0 && (
          <button
            onClick={handleDeleteAll}
            disabled={deleting === "__all__"}
            className="w-full py-1.5 rounded-lg text-xs font-medium transition-colors flex items-center justify-center gap-1.5"
            style={{ backgroundColor: "rgba(239, 68, 68, 0.1)", color: "#EF4444", border: "1px solid rgba(239, 68, 68, 0.2)" }}
          >
            {deleting === "__all__" ? (
              <svg className="w-3 h-3 animate-spin" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
            ) : (
              <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
              </svg>
            )}
            Eliminar todo el historial
          </button>
        )}
      </div>

      {/* Confirm modal */}
      {showConfirmAll && (
        <div className="fixed inset-0 z-50 flex items-center justify-center" style={{ backgroundColor: "rgba(0,0,0,0.6)" }}>
          <div className="rounded-xl p-5 mx-4 max-w-sm w-full" style={{ backgroundColor: "#262A45", border: "1px solid #3A4065" }}>
            <h3 className="text-sm font-semibold mb-2" style={{ color: "#FFFFFF" }}>¿Eliminar todo el historial?</h3>
            <p className="text-xs mb-4" style={{ color: "#7D84A8" }}>Esta acción no se puede deshacer. Se eliminarán todas las conversaciones.</p>
            <div className="flex gap-2 justify-end">
              <button onClick={() => setShowConfirmAll(false)} className="px-3 py-1.5 rounded-lg text-xs font-medium" style={{ color: "#B8BED8", backgroundColor: "#2D3254" }}>Cancelar</button>
              <button onClick={confirmDeleteAll} className="px-3 py-1.5 rounded-lg text-xs font-medium" style={{ color: "#FFFFFF", backgroundColor: "#EF4444" }}>Eliminar</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
