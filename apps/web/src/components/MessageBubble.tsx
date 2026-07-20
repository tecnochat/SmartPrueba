import ReactMarkdown, { type UrlTransform } from "react-markdown";
import remarkGfm from "remark-gfm";
import type { Message } from "@/lib/types";

interface MessageBubbleProps {
  message: Message;
}

const SAFE_URL = /^https?:\/\/(localhost(:\d+)?|[\w-]+\.up\.railway\.app)/i;
const urlTransform: UrlTransform = (url) => SAFE_URL.test(url) ? url : "#";

const SafeLink = ({ href, children, ...props }: React.AnchorHTMLAttributes<HTMLAnchorElement>) => (
  <a href={href} target="_blank" rel="noopener noreferrer" {...props}>{children}</a>
);

export default function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === "user";
  const displayContent = message.content;

  return (
    <div className={`flex gap-3 ${isUser ? "flex-row-reverse" : "flex-row"}`}>
      {/* Avatar */}
      <div
        className="flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center"
        style={{
          backgroundColor: isUser ? "#22C55E" : "#2A2F4F",
          border: isUser ? "none" : "1px solid #3A4065",
        }}
      >
        {isUser ? (
          <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
          </svg>
        ) : (
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" style={{ color: "#22C55E" }}>
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.75 17L9 20l-1 1h8l-1-1-.75-3M3 13h18M5 17h14a2 2 0 002-2V5a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
          </svg>
        )}
      </div>

      {/* Bubble */}
      <div className="flex flex-col max-w-[90%]">
        <div
          className="px-4 py-3 rounded-2xl text-sm leading-relaxed shadow-main"
          style={{
            backgroundColor: isUser ? "#22C55E" : "#262A45",
            color: isUser ? "#FFFFFF" : "#F4F4F6",
            borderTopRightRadius: isUser ? "4px" : "16px",
            borderTopLeftRadius: isUser ? "16px" : "4px",
          }}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap break-words">{displayContent}</p>
          ) : (
            <div className="markdown-content">
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                urlTransform={urlTransform}
                components={{ a: SafeLink }}
              >
                {displayContent}
              </ReactMarkdown>
            </div>
          )}
        </div>
        <span className="text-xs mt-1 px-1" style={{ color: "#7D84A8", textAlign: isUser ? "right" : "left" }}>
          {message.timestamp
            ? new Date(message.timestamp).toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" })
            : ""}
        </span>
      </div>
    </div>
  );
}
