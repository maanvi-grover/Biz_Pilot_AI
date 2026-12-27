import React, { useEffect, useRef, useState } from "react";
import { ArrowRight, Send, Sparkles, X } from "lucide-react";
import type { ChatMessage, Citation, WhatIfResult } from "../types";

interface ChatPaneProps {
  title: string;
  messages: ChatMessage[];
  allCitations: Citation[];
  streamingText: string;
  streamingWhatIf: WhatIfResult | null;
  isStreaming: boolean;
  onSendMessage: (question: string) => void;
  onApplyWhatIf: (whatIf: WhatIfResult) => void;
}

const QUICK_PROMPTS = [
  "What if I increase my budget to ₹5 lakh?",
  "What if I change from skincare to makeup?",
  "What if I set monthly ad spend to ₹0?",
  "What compliance & licenses do I need?",
];

export const ChatPane: React.FC<ChatPaneProps> = ({
  title,
  messages,
  allCitations,
  streamingText,
  streamingWhatIf,
  isStreaming,
  onSendMessage,
  onApplyWhatIf,
}) => {
  const [input, setInput] = useState("");
  const [activeCit, setActiveCit] = useState<Citation | null>(null);
  const bodyRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (bodyRef.current) {
      bodyRef.current.scrollTop = bodyRef.current.scrollHeight;
    }
  }, [messages.length, streamingText]);

  const handleSubmit = (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const q = input.trim();
    if (!q || isStreaming) return;
    setInput("");
    onSendMessage(q);
  };

  const renderContentWithCitations = (text: string, msgCitations: Citation[]) => {
    const citPool = msgCitations.length > 0 ? msgCitations : allCitations;
    const parts = text.split(/(\[S\d+\])/g);
    return parts.map((part, i) => {
      const m = part.match(/^\[(S\d+)\]$/);
      if (!m) {
        return <span key={i}>{part}</span>;
      }
      const found = citPool.find((c) => c.citation_id === m[1]);
      return (
        <button
          key={i}
          type="button"
          onClick={() => found && setActiveCit(found)}
          className="mx-0.5 inline-flex items-center rounded-md border border-neutral-300 bg-white px-1.5 py-0.2 text-[10px] font-semibold text-neutral-800 hover:bg-neutral-900 hover:text-white transition cursor-pointer align-baseline"
          title={found ? `${found.source_file} (${found.scope_badge})` : m[1]}
        >
          {m[1]}
        </button>
      );
    });
  };

  const renderWhatIfCard = (wf: WhatIfResult) => {
    const o = wf.comparison.original;
    const w = wf.comparison.what_if;
    return (
      <div className="mt-2.5 rounded-xl border border-neutral-200 bg-white p-3 text-xs text-neutral-800">
        <div className="flex items-center justify-between gap-2 pb-2 border-b border-neutral-100">
          <span className="font-semibold text-neutral-900 flex items-center gap-1.5">
            <Sparkles className="w-3.5 h-3.5 text-neutral-700" />
            What-If Comparison
          </span>
          <button
            type="button"
            onClick={() => onApplyWhatIf(wf)}
            className="inline-flex items-center gap-1 rounded-lg bg-neutral-900 px-2 py-1 text-[10px] font-medium text-white hover:bg-neutral-700 transition cursor-pointer"
          >
            Apply <ArrowRight className="w-2.5 h-2.5" />
          </button>
        </div>
        <div className="mt-1.5 text-[11px] text-neutral-500">
          {wf.detected_changes.join(" · ")}
        </div>
        <div className="mt-2 grid grid-cols-2 gap-2 text-[11px] tabular-nums">
          <div className="rounded-lg bg-neutral-50 p-2">
            <div className="text-neutral-400">Net Price ex-GST</div>
            <div className="font-medium text-neutral-900">
              ₹{o.net_selling_price_inr} → ₹{w.net_selling_price_inr}
            </div>
          </div>
          <div className="rounded-lg bg-neutral-50 p-2">
            <div className="text-neutral-400">Break-Even</div>
            <div className="font-medium text-neutral-900">
              {o.break_even_units_incl_acquisition ?? "—"} → {w.break_even_units_incl_acquisition ?? "—"} /mo
            </div>
          </div>
          <div className="rounded-lg bg-neutral-50 p-2">
            <div className="text-neutral-400">Y1 Rev ex-GST</div>
            <div className="font-medium text-neutral-900">
              ₹{Math.round(o.base_year1_revenue_ex_gst_inr / 1000)}k → ₹{Math.round(w.base_year1_revenue_ex_gst_inr / 1000)}k
            </div>
          </div>
          <div className="rounded-lg bg-neutral-50 p-2">
            <div className="text-neutral-400">Y1 Op. Profit</div>
            <div className="font-medium text-neutral-900">
              ₹{Math.round(o.base_year1_operating_profit_inr / 1000)}k → ₹{Math.round(w.base_year1_operating_profit_inr / 1000)}k
            </div>
          </div>
        </div>
      </div>
    );
  };

  return (
    <div className="flex flex-col h-full bg-white border border-neutral-200 rounded-2xl overflow-hidden">
      {/* Header */}
      <div className="px-4 py-3 border-b border-neutral-200 flex items-center justify-between gap-2">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-xs font-semibold text-neutral-900 truncate">Advisor Thread</span>
            <span className="rounded-full bg-neutral-100 border border-neutral-200 px-2 py-0.5 text-[10px] font-medium text-neutral-600 tabular-nums">
              {messages.length}
            </span>
          </div>
          <div className="text-[11px] text-neutral-500 truncate">{title}</div>
        </div>
      </div>

      {/* Citation Popover Banner */}
      {activeCit && (
        <div className="mx-3 mt-3 rounded-xl border border-neutral-300 bg-neutral-50 p-3 text-xs">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-1.5">
              <span className="rounded-md bg-neutral-900 px-1.5 py-0.5 text-[10px] font-semibold text-white">
                {activeCit.citation_id}
              </span>
              <span className="font-medium text-neutral-900">{activeCit.source_file}</span>
              <span className="rounded-full border border-neutral-200 bg-white px-2 py-0.5 text-[10px] text-neutral-600">
                {activeCit.scope_badge}
              </span>
            </div>
            <button
              onClick={() => setActiveCit(null)}
              className="p-0.5 text-neutral-400 hover:text-neutral-900 cursor-pointer"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
          <p className="mt-1.5 text-[11px] leading-relaxed text-neutral-600">{activeCit.text}</p>
        </div>
      )}

      {/* Scrollable Thread Body */}
      <div ref={bodyRef} className="flex-1 overflow-y-auto p-4 space-y-3">
        {messages.map((m) => {
          const isUser = m.role === "user";
          return (
            <div key={m.id} className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[92%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed whitespace-pre-wrap ${
                  isUser
                    ? "bg-neutral-900 text-white"
                    : "bg-neutral-100 text-neutral-800 border border-neutral-200/80"
                }`}
              >
                {isUser ? m.content : renderContentWithCitations(m.content, m.citations || [])}
                {m.what_if && renderWhatIfCard(m.what_if)}
              </div>
            </div>
          );
        })}

        {isStreaming && (
          <div className="flex justify-start">
            <div className="max-w-[92%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed whitespace-pre-wrap bg-neutral-100 text-neutral-800 border border-neutral-200/80">
              {streamingWhatIf && renderWhatIfCard(streamingWhatIf)}
              {streamingText ? (
                <span>{streamingText}</span>
              ) : (
                <span className="text-neutral-400 animate-pulse">Thinking & retrieving sources…</span>
              )}
            </div>
          </div>
        )}
      </div>

      {/* Quick What-If Chips */}
      <div className="px-3 pb-2 flex gap-1.5 overflow-x-auto">
        {QUICK_PROMPTS.map((qp, idx) => (
          <button
            key={idx}
            type="button"
            disabled={isStreaming}
            onClick={() => onSendMessage(qp)}
            className="shrink-0 rounded-full border border-neutral-200 bg-neutral-50 px-2.5 py-1 text-[10px] font-medium text-neutral-600 hover:bg-neutral-900 hover:text-white hover:border-neutral-900 transition cursor-pointer disabled:opacity-50"
          >
            {qp}
          </button>
        ))}
      </div>

      {/* Sticky Reply Box */}
      <form onSubmit={handleSubmit} className="p-3 border-t border-neutral-200 bg-white">
        <div className="flex items-end gap-2 rounded-xl border border-neutral-200 bg-neutral-50 p-2 focus-within:border-neutral-400 focus-within:bg-white transition">
          <textarea
            rows={2}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                handleSubmit();
              }
            }}
            placeholder="Ask a follow-up or what-if (e.g. 'What if I double my budget?')..."
            className="flex-1 resize-none bg-transparent text-xs text-neutral-900 placeholder:text-neutral-400 focus:outline-none"
          />
          <button
            type="submit"
            disabled={isStreaming || !input.trim()}
            className="inline-flex items-center gap-1 rounded-lg bg-neutral-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-neutral-800 disabled:opacity-40 transition cursor-pointer shrink-0"
          >
            <Send className="w-3 h-3" />
            Send
          </button>
        </div>
      </form>
    </div>
  );
};
