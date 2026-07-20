"use client";

import { useEffect, useState } from "react";

interface BeforeInstallPromptEvent extends Event {
  prompt: () => Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

export default function InstallBanner() {
  const [deferred, setDeferred] = useState<BeforeInstallPromptEvent | null>(null);

  useEffect(() => {
    const handler = (e: Event) => {
      e.preventDefault();
      setDeferred(e as BeforeInstallPromptEvent);
    };
    window.addEventListener("beforeinstallprompt", handler);
    return () => window.removeEventListener("beforeinstallprompt", handler);
  }, []);

  useEffect(() => {
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js").catch(() => {});
    }
  }, []);

  if (!deferred) return null;

  const install = async () => {
    await deferred.prompt();
    await deferred.userChoice;
    setDeferred(null);
  };

  return (
    <div
      className="install-banner"
      style={{
        position: "fixed",
        bottom: "80px",
        left: "12px",
        right: "12px",
        background: "linear-gradient(90deg, #22C55E 0%, #4ADE80 100%)",
        color: "white",
        padding: "12px 16px",
        borderRadius: "12px",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        zIndex: 9999,
        fontSize: "14px",
        boxShadow: "0 4px 12px rgba(0,0,0,0.3)",
        fontFamily: "system-ui",
        maxWidth: "400px",
        margin: "0 auto",
      }}
    >
      <span>📱 Instalar SmartSheets</span>
      <button
        onClick={install}
        id="install-btn"
        style={{
          background: "white",
          color: "#22C55E",
          border: "none",
          padding: "6px 16px",
          borderRadius: "8px",
          fontWeight: 600,
          cursor: "pointer",
        }}
      >
        Instalar
      </button>
    </div>
  );
}
