import React from "react";
import { createRoot } from "react-dom/client";
import Widget from "./widget";

export function setupStyles() {
  if (typeof document !== "undefined" && !document.querySelector('script[src*="tailwindcss.com"]')) {
    const tailwindScript = document.createElement("script");
    tailwindScript.src = "https://cdn.tailwindcss.com";
    document.head.appendChild(tailwindScript);
  }
}

type Options = {

  container: string | HTMLElement;
  tenantId?: string;
  botId?: string;
  baseUrl?: string;
  sseUrl?: string;
  wsUrl?: string;
  onEvent?: (name: string, payload?: any) => void;
};

function mount(opts: Options) {
  setupStyles();
  const container = typeof opts.container === "string" ? document.querySelector(opts.container) : opts.container;
  if (!container) throw new Error("Container not found");
  const root = createRoot(container as HTMLElement);
  root.render(React.createElement(Widget, { 
    tenantId: opts.tenantId, 
    botId: opts.botId, 
    baseUrl: opts.baseUrl, 
    sseUrl: opts.sseUrl, 
    wsUrl: opts.wsUrl, 
    onEvent: opts.onEvent 
  } as any));
  return () => root.unmount();
}

(window as any).VocalisWidget = {
  mount,
};

export { mount };

// Auto-mount if script tags have data attributes (Legacy compatibility)
if (typeof document !== "undefined") {
  document.addEventListener("DOMContentLoaded", () => {
    const scriptTag = document.querySelector('script[data-bot-id]');
    if (scriptTag) {
      const botId = scriptTag.getAttribute('data-bot-id') || "1";
      const baseUrl = scriptTag.getAttribute('data-base-url') || "http://127.0.0.1:8003";
      
      const container = document.createElement("div");
      container.id = "vocalis-auto-widget";
      document.body.appendChild(container);
      
      mount({
        container: "#vocalis-auto-widget",
        botId,
        baseUrl
      });
      console.log("✅ Vocalis Auto-Mounted!");
    }
  });
}
