"use client";

import { useState, useEffect } from "react";
import { API_BASE } from "@/lib/api";

interface ConfigPanelProps {
  onClose: () => void;
}

interface ConfigStatus {
  provider: string;
  storage: string;
  sheetsConnected: boolean;
}

const PROVIDER_LABELS: Record<string, string> = {
  gemini: "Gemini (Google)",
  openai: "OpenAI",
  claude: "Claude (Anthropic)",
  deepseek: "DeepSeek",
};

export default function ConfigPanel({ onClose }: ConfigPanelProps) {
  const [status, setStatus] = useState<ConfigStatus | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchStatus();
  }, []);

  const fetchStatus = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/sheets/local`);
      if (res.ok) {
        const data = await res.json();
        setStatus({
          provider: data.provider || "desconocido",
          storage: data.mode || "desconocido",
          sheetsConnected: data.mode === "google_sheets",
        });
      } else {
        setStatus({ provider: "error", storage: "error al conectar", sheetsConnected: false });
      }
    } catch {
      setStatus({ provider: "error", storage: "backend no disponible", sheetsConnected: false });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-6" style={{ backgroundColor: "#20233C", minHeight: "100%" }}>
      {/* Header */}
      <div className="flex items-center justify-between mb-6">
        <div className="flex items-center gap-2">
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" style={{ color: "#22C55E" }}>
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.066 2.573c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.573 1.066c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.066-2.573c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
          <h2 className="text-lg font-semibold text-text-primary">Estado de conexión</h2>
        </div>
        <button onClick={onClose} className="p-1.5 hover:bg-dark-hover rounded-lg transition-colors" aria-label="Cerrar">
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" style={{ color: "#7D84A8" }}>
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
          </svg>
        </button>
      </div>

      {loading ? (
        <div className="text-center py-8">
          <svg className="w-6 h-6 animate-spin mx-auto" fill="none" viewBox="0 0 24 24" style={{ color: "#22C55E" }}>
            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
          </svg>
          <p className="text-sm mt-2" style={{ color: "#7D84A8" }}>Consultando estado...</p>
        </div>
      ) : (
        <div className="space-y-4">
          {/* Provider */}
          <div className="p-4 rounded-lg border" style={{ backgroundColor: "#262A45", borderColor: "#3A4065" }}>
            <p className="text-xs uppercase tracking-wider font-medium mb-1" style={{ color: "#7D84A8" }}>Proveedor IA activo</p>
            <p className="text-sm font-semibold text-text-primary">
              {PROVIDER_LABELS[status?.provider || ""] || status?.provider || "—"}
            </p>
          </div>

          {/* Storage */}
          <div className="p-4 rounded-lg border" style={{ backgroundColor: "#262A45", borderColor: "#3A4065" }}>
            <p className="text-xs uppercase tracking-wider font-medium mb-1" style={{ color: "#7D84A8" }}>Almacenamiento</p>
            <div className="flex items-center gap-2">
              <div className="w-2 h-2 rounded-full" style={{ backgroundColor: status?.sheetsConnected ? "#22C55E" : "#FBBF24" }} />
              <p className="text-sm font-semibold text-text-primary">
                {status?.sheetsConnected ? "Google Sheets (conectado)" : "Local (archivos JSON)"}
              </p>
            </div>
            <p className="text-xs mt-1" style={{ color: "#7D84A8" }}>{status?.storage}</p>
          </div>

          {/* Note */}
          <div className="p-3 rounded-lg" style={{ backgroundColor: "rgba(34, 197, 94, 0.1)", border: "1px solid rgba(34, 197, 94, 0.2)" }}>
            <p className="text-xs" style={{ color: "#4ADE80" }}>
              💡 Toda la configuración se lee del archivo <code className="text-xs font-mono px-1 rounded" style={{ backgroundColor: "rgba(34, 197, 94, 0.2)" }}>.env</code>.
              No se requiere configuración desde la interfaz.
            </p>
          </div>

          {/* Refresh button */}
          <button
            onClick={fetchStatus}
            className="w-full py-2.5 rounded-lg font-medium transition-colors text-sm"
            style={{
              background: "linear-gradient(90deg, #22C55E 0%, #4ADE80 100%)",
              color: "#FFFFFF",
            }}
          >
            Actualizar estado
          </button>

        </div>
      )}
    </div>
  );
}
