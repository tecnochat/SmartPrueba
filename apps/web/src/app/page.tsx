"use client";

import { useState, useCallback } from "react";
import ChatUI from "@/components/ChatUI";
import Sidebar from "@/components/Sidebar";
import ConfigPanel from "@/components/ConfigPanel";

export default function Home() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [configOpen, setConfigOpen] = useState(false);
  const [activeConvId, setActiveConvId] = useState<string | null>(null);
  const [sidebarRefreshKey, setSidebarRefreshKey] = useState(0);

  const handleSelectConv = useCallback((id: string | null) => {
    setActiveConvId(id);
  }, []);

  const handleNewConv = useCallback(() => {
    setActiveConvId(null);
  }, []);

  const handleConvCreated = useCallback((convId: string) => {
    setActiveConvId(convId);
    setSidebarRefreshKey((k) => k + 1);
  }, []);

  return (
    <div className="flex h-screen" style={{ backgroundColor: "#14162B" }}>
      <div className={`${sidebarOpen ? "translate-x-0" : "-translate-x-full"} md:translate-x-0 fixed md:relative z-20 h-full transition-transform duration-200 ease-in-out`}>
        <Sidebar onClose={() => setSidebarOpen(false)} activeConvId={activeConvId} onSelectConv={handleSelectConv} refreshKey={sidebarRefreshKey} />
      </div>

      {sidebarOpen && (
        <div className="fixed inset-0 bg-black/50 z-10 md:hidden" onClick={() => setSidebarOpen(false)} />
      )}

      <div className="flex-1 flex flex-col h-full min-w-0">
        <header className="border-b border-surface-border px-4 py-3 flex items-center justify-between shrink-0" style={{ backgroundColor: "#20233C" }}>
          <div className="flex items-center gap-2">
            <button onClick={() => setSidebarOpen(true)} className="p-2 hover:bg-dark-hover rounded-lg md:hidden" aria-label="Abrir menú">
              <svg className="w-5 h-5 text-text-secondary" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
            <div className="flex items-center gap-2">
              <img src="/logo.png" alt="SmartSheets" className="w-8 h-8 rounded-lg object-contain" />
              <h1 className="text-lg font-semibold text-text-primary">SmartSheets</h1>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <button onClick={() => setConfigOpen(!configOpen)} className="p-2 hover:bg-dark-hover rounded-lg transition-colors" aria-label="Abrir configuración">
              <svg className="w-5 h-5 text-text-secondary" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                  d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.066 2.573c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.573 1.066c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.066-2.573c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
              </svg>
            </button>
          </div>
        </header>

        <ChatUI conversationId={activeConvId} onNewConversation={handleNewConv} onConvCreated={handleConvCreated} />
      </div>

      {configOpen && (
        <div className="fixed inset-0 z-30 flex justify-end">
          <div className="absolute inset-0 bg-black/60" onClick={() => setConfigOpen(false)} />
          <div className="relative w-full max-w-md shadow-main h-full overflow-y-auto animate-slide-right" style={{ backgroundColor: "#20233C" }}>
            <ConfigPanel onClose={() => setConfigOpen(false)} />
          </div>
        </div>
      )}
    </div>
  );
}
