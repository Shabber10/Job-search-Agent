import React, { useEffect, useRef, useState } from "react";
import { Bot, Check, FileText, Loader2, MessageSquare, Send, Trash2, X } from "lucide-react";

export function AgentChatDrawer({ onRefresh, onSelectOpp, showToast }) {
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [resolvingId, setResolvingId] = useState(null);
  const endRef = useRef(null);

  const loadHistory = async () => {
    try {
      const res = await fetch("/api/chat/history");
      if (res.ok) {
        const data = await res.json();
        setMessages(data.messages || []);
      }
    } catch {
      // ignore initial load errors
    }
  };

  useEffect(() => {
    if (open) loadHistory();
  }, [open]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, open]);

  const handleSend = async (e) => {
    e?.preventDefault();
    const text = input.trim();
    if (!text || sending) return;

    setInput("");
    setMessages((prev) => [...prev, { id: Date.now(), role: "user", content: text, action: {} }]);
    setSending(true);
    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Agent request failed");
      setMessages((prev) => [
        ...prev,
        { id: Date.now() + 1, role: "assistant", content: data.reply, action: data.action || {} },
      ]);
      if (data.action?.refresh_opportunities) {
        await onRefresh?.();
      }
      if (data.action?.opp_id) {
        onSelectOpp?.(data.action.opp_id);
      }
    } catch (err) {
      showToast?.(err.message || "Chat error", "error");
    } finally {
      setSending(false);
    }
  };

  const handleConfirm = async (actionId, approve) => {
    setResolvingId(actionId);
    try {
      const res = await fetch(`/api/chat/confirm/${actionId}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ approve }),
      });
      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        { id: Date.now(), role: "assistant", content: data.message, action: {} },
      ]);
      if (data.refresh_opportunities) {
        await onRefresh?.();
      }
    } catch (err) {
      showToast?.(err.message || "Confirmation failed", "error");
    } finally {
      setResolvingId(null);
    }
  };

  const handleClear = async () => {
    await fetch("/api/chat/history", { method: "DELETE" });
    setMessages([]);
  };

  if (!open) {
    return (
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-label="Open AI Job Agent"
        className="fixed bottom-4 right-4 z-40 flex h-12 w-12 items-center justify-center gap-2 rounded-full bg-blue-600 text-sm font-semibold text-white shadow-lg transition hover:bg-blue-700 sm:bottom-5 sm:right-5 sm:h-auto sm:w-auto sm:px-4 sm:py-3"
      >
        <MessageSquare className="h-5 w-5 sm:h-4 sm:w-4" />
        <span className="hidden sm:inline">AI Job Agent</span>
      </button>
    );
  }

  return (
    <div className="fixed inset-x-3 bottom-3 top-16 z-40 flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-2xl sm:inset-auto sm:bottom-5 sm:right-5 sm:h-[560px] sm:w-[410px] sm:max-w-[94vw]">
      <div className="flex items-center justify-between border-b border-slate-200 bg-slate-900 px-4 py-3 text-white">
        <div className="flex items-center gap-2">
          <Bot className="h-5 w-5 text-blue-400" />
          <div>
            <p className="text-sm font-semibold leading-tight">Job Search AI Agent</p>
            <p className="text-[11px] text-slate-300">Paste JD, scan portals, or manage applications</p>
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={handleClear}
            title="Clear chat history"
            className="rounded-lg p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white"
          >
            <Trash2 className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => setOpen(false)}
            className="rounded-lg p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      <div className="thin-scroll flex-1 space-y-3 overflow-y-auto bg-slate-50 p-3.5 text-sm">
        {messages.length === 0 && (
          <div className="rounded-xl border border-slate-200 bg-white p-3 text-xs text-slate-600">
            <p className="font-semibold text-slate-800">Try asking me:</p>
            <ul className="mt-1.5 list-disc space-y-1 pl-4">
              <li>Paste any Job Description to generate a tailored 1-page ATS PDF</li>
              <li>&ldquo;Show Hyderabad Full Stack jobs above 70%&rdquo;</li>
              <li>&ldquo;Scan job portals now&rdquo;</li>
              <li>&ldquo;Email recruiter hr@company.com for #308&rdquo;</li>
            </ul>
          </div>
        )}

        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}
          >
            <div
              className={`max-w-[88%] whitespace-pre-wrap rounded-2xl px-3.5 py-2.5 text-[13px] leading-relaxed ${
                m.role === "user"
                  ? "bg-blue-600 text-white"
                  : "border border-slate-200 bg-white text-slate-800"
              }`}
            >
              {m.content}
            </div>

            {m.action?.pdf_url && (
              <a
                href={m.action.pdf_url}
                target="_blank"
                rel="noreferrer"
                className="mt-1.5 inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-3 py-1.5 text-xs font-medium text-blue-700 hover:bg-blue-100"
              >
                <FileText className="h-3.5 w-3.5" />
                Open {m.action.pdf_filename || "Resume PDF"}
              </a>
            )}

            {m.action?.confirmation_required && m.action?.pending_action_id && (
              <div className="mt-2 flex items-center gap-2">
                <button
                  type="button"
                  disabled={resolvingId === m.action.pending_action_id}
                  onClick={() => handleConfirm(m.action.pending_action_id, true)}
                  className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                >
                  <Check className="h-3.5 w-3.5" />
                  {m.action.confirm_label || "Confirm"}
                </button>
                <button
                  type="button"
                  disabled={resolvingId === m.action.pending_action_id}
                  onClick={() => handleConfirm(m.action.pending_action_id, false)}
                  className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                >
                  Cancel
                </button>
              </div>
            )}
          </div>
        ))}

        {sending && (
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <Loader2 className="h-3.5 w-3.5 animate-spin text-blue-600" />
            Agent is working...
          </div>
        )}
        <div ref={endRef} />
      </div>

      <form onSubmit={handleSend} className="flex items-end gap-2 border-t border-slate-200 bg-white p-2.5">
        <textarea
          rows={2}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              handleSend();
            }
          }}
          placeholder="Paste a JD or type a command..."
          className="flex-1 resize-none rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-800 outline-none focus:border-blue-500 focus:bg-white"
        />
        <button
          type="submit"
          disabled={sending || !input.trim()}
          className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600 text-white transition hover:bg-blue-700 disabled:opacity-50"
        >
          <Send className="h-4 w-4" />
        </button>
      </form>
    </div>
  );
}
