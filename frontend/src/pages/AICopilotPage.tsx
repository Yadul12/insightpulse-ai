import React, { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertOctagon,
  Bot,
  CheckCircle2,
  Clock,
  Cpu,
  Database,
  FileSearch,
  History,
  Send,
  ShieldAlert,
  Sparkles,
  Star,
} from "lucide-react";
import { useFilters } from "../context/FilterContext";
import { api } from "../lib/api";
import type { CopilotStructuredAnswer } from "../types/api";

const SUGGESTED_QUESTIONS = [
  "Why are customers dissatisfied with LuminaGlow 15% Vitamin C Face Serum (PRD-SKIN-001)?",
  "What are the most common packaging and product leakage complaints?",
  "Compare customer sentiment for LuminaGlow 15% Vitamin C Face Serum and HydraPure 10% Niacinamide Gel Moisturizer.",
  "What are the most frequently mentioned positive product attributes?",
  "Show the latest complaints about delivery experience and damaged parcels.",
  "How reliable is the Bluetooth 5.3 mobile app firmware pairing on our serums? (Unsupported Evidence Test)",
];

export const AICopilotPage: React.FC = () => {
  const { filters, openDrilldown } = useFilters();
  const queryClient = useQueryClient();
  const [queryInput, setQueryInput] = useState(SUGGESTED_QUESTIONS[0]);
  const [promptVersion, setPromptVersion] = useState("v1.0-grounded-strict");
  const [providerMode, setProviderMode] = useState("demo");
  const [activeAnswer, setActiveAnswer] = useState<CopilotStructuredAnswer | null>(null);
  const [streamedSummary, setStreamedSummary] = useState("");

  const { data: sessionsData } = useQuery({
    queryKey: ["copilot-sessions"],
    queryFn: api.getCopilotSessions,
  });

  const copilotMutation = useMutation({
    mutationFn: (qText: string) =>
      api.queryCopilot({
        query: qText,
        prompt_version_tag: promptVersion,
        provider_mode: providerMode,
        top_k: 8,
        filters: {
          brand: filters.brand !== "All" ? filters.brand : undefined,
          product_id: filters.product_id !== "All" ? filters.product_id : undefined,
          category: filters.category !== "All" ? filters.category : undefined,
          platform: filters.platform !== "All" ? filters.platform : undefined,
          sentiment: filters.sentiment !== "All" ? filters.sentiment : undefined,
          date_from: filters.date_from || undefined,
          date_to: filters.date_to || undefined,
        },
      }),
    onSuccess: (res) => {
      setActiveAnswer(res);
      queryClient.invalidateQueries({ queryKey: ["copilot-sessions"] });
    },
  });

  // Progressive streaming effect for executive summary
  useEffect(() => {
    if (!activeAnswer) {
      setStreamedSummary("");
      return;
    }
    const fullText = activeAnswer.executive_summary;
    let idx = 0;
    const step = Math.max(4, Math.ceil(fullText.length / 35));
    const timer = setInterval(() => {
      idx += step;
      if (idx >= fullText.length) {
        setStreamedSummary(fullText);
        clearInterval(timer);
      } else {
        setStreamedSummary(fullText.slice(0, idx));
      }
    }, 18);
    return () => clearInterval(timer);
  }, [activeAnswer]);

  // Run initial query on first mount so the page is immediately rich with grounded evidence
  useEffect(() => {
    if (!activeAnswer && !copilotMutation.isPending) {
      copilotMutation.mutate(SUGGESTED_QUESTIONS[0]);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleAsk = (e: React.FormEvent) => {
    e.preventDefault();
    if (!queryInput.trim()) return;
    copilotMutation.mutate(queryInput.trim());
  };

  return (
    <div className="space-y-6">
      {/* Header & Configuration Controls */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              RAG Customer Intelligence Copilot
            </h1>
            <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-xs font-bold text-teal-700 border border-teal-200">
              pgvector Hybrid Retrieval
            </span>
          </div>
          <p className="text-sm text-slate-500">
            10-step evidence-grounded Retrieval-Augmented Generation pipeline with strict review ID
            citations and hallucination guardrails.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <div>
            <label className="mr-1.5 text-xs font-semibold text-slate-500">Prompt Version:</label>
            <select
              aria-label="Prompt Version"
              value={promptVersion}
              onChange={(e) => setPromptVersion(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-800"
            >
              <option value="v1.0-grounded-strict">v1.0-grounded-strict (Default)</option>
              <option value="v1.1-executive-concise">v1.1-executive-concise</option>
              <option value="v1.2-root-cause-analytic">v1.2-root-cause-analytic</option>
            </select>
          </div>
          <div>
            <label className="mr-1.5 text-xs font-semibold text-slate-500">AI Provider:</label>
            <select
              aria-label="AI Provider Mode"
              value={providerMode}
              onChange={(e) => setProviderMode(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-800"
            >
              <option value="demo">Demo Grounded RAG Synthesizer</option>
              <option value="openai">OpenAI-Compatible API (Fallback to Demo if no key)</option>
            </select>
          </div>
        </div>
      </div>

      {/* Query Bar & Suggested Enterprise Questions */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <form onSubmit={handleAsk} className="flex flex-col gap-3 sm:flex-row">
          <div className="relative flex-1">
            <Bot className="pointer-events-none absolute top-3 left-3.5 h-5 w-5 text-sky-600" />
            <input
              type="text"
              value={queryInput}
              onChange={(e) => setQueryInput(e.target.value)}
              placeholder="Ask an evidence-backed question about product issues, packaging complaints, or sentiment comparisons..."
              aria-label="Copilot intelligence question"
              className="w-full rounded-xl border border-slate-300 bg-slate-50 py-2.5 pr-4 pl-11 text-sm text-slate-900 focus:border-sky-500 focus:bg-white focus:outline-none"
            />
          </div>
          <button
            type="submit"
            disabled={copilotMutation.isPending}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-slate-900 px-5 py-2.5 text-sm font-semibold text-white shadow-xs transition hover:bg-slate-800 disabled:opacity-50"
          >
            <Send className="h-4 w-4 text-teal-400" />
            {copilotMutation.isPending ? "Retrieving & Synthesizing..." : "Run RAG Analysis"}
          </button>
        </form>

        <div className="mt-3">
          <span className="text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
            Suggested Intelligence Prompts:
          </span>
          <div className="mt-1.5 flex flex-wrap gap-2">
            {SUGGESTED_QUESTIONS.map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => {
                  setQueryInput(q);
                  copilotMutation.mutate(q);
                }}
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-left text-xs text-slate-700 transition hover:border-sky-300 hover:bg-sky-50 hover:text-sky-900"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Main Copilot Workspace Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-4">
        {/* Left 3 Columns: Structured Grounded Answer & Supporting Evidence */}
        <div className="space-y-6 lg:col-span-3">
          {copilotMutation.isPending ? (
            <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-6">
              <div className="h-6 w-1/3 animate-pulse rounded bg-slate-200" />
              <div className="h-24 animate-pulse rounded-xl bg-slate-100" />
              <div className="grid grid-cols-2 gap-4">
                <div className="h-40 animate-pulse rounded-xl bg-slate-100" />
                <div className="h-40 animate-pulse rounded-xl bg-slate-100" />
              </div>
            </div>
          ) : activeAnswer ? (
            <>
              {/* Structured Answer Card */}
              <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
                {/* Provenance & Confidence Header */}
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
                  <div className="flex flex-wrap items-center gap-2">
                    {activeAnswer.insufficient_evidence ? (
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-100 px-3 py-1 text-xs font-bold text-rose-800 border border-rose-300">
                        <AlertOctagon className="h-3.5 w-3.5" />
                        INSUFFICIENT EVIDENCE GUARDRAIL TRIGGERED
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-800 border border-emerald-200">
                        <CheckCircle2 className="h-3.5 w-3.5" />
                        Confidence: {activeAnswer.confidence_level} (Strength:{" "}
                        {Math.round(activeAnswer.evidence_strength_score * 100)}%)
                      </span>
                    )}
                    <span className="rounded-md bg-slate-100 px-2.5 py-1 font-mono text-xs text-slate-600">
                      Prompt: {activeAnswer.prompt_version_tag}
                    </span>
                    {activeAnswer.is_demo_mode && (
                      <span className="rounded-md bg-amber-50 px-2.5 py-1 text-xs font-semibold text-amber-800 border border-amber-200">
                        Demo Mode Synthesizer ({activeAnswer.provider_used})
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-3 text-xs text-slate-400">
                    <span className="inline-flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5" /> {activeAnswer.latency_ms} ms
                    </span>
                    <span className="inline-flex items-center gap-1">
                      <Database className="h-3.5 w-3.5" />{" "}
                      {activeAnswer.retrieval_diagnostics?.vector_engine}
                    </span>
                  </div>
                </div>

                {/* Executive Summary */}
                <div className="mt-4">
                  <h2 className="text-xs font-bold tracking-wider text-slate-400 uppercase">
                    Executive Summary
                  </h2>
                  <p className="mt-1.5 rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-sm leading-relaxed font-medium text-slate-800">
                    {streamedSummary || activeAnswer.executive_summary}
                  </p>
                </div>

                {/* Active Metadata Filters Applied */}
                <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
                  <span className="font-semibold text-slate-500">Applied Filters:</span>
                  {Object.keys(activeAnswer.applied_filters).length === 0 ? (
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-slate-600">
                      Full Portfolio Scope (No Restrictive Metadata Filter)
                    </span>
                  ) : (
                    Object.entries(activeAnswer.applied_filters).map(([k, v]) => (
                      <span
                        key={k}
                        className="rounded bg-sky-50 px-2 py-0.5 font-medium text-sky-800 border border-sky-200"
                      >
                        {k}: {Array.isArray(v) ? v.join(", ") : String(v)}
                      </span>
                    ))
                  )}
                </div>

                {/* Key Findings */}
                <div className="mt-5">
                  <h3 className="text-xs font-bold tracking-wider text-slate-500 uppercase">
                    Key Findings & Citation Mapping
                  </h3>
                  <ul className="mt-2 space-y-2 text-sm text-slate-700">
                    {activeAnswer.key_findings.map((finding, idx) => (
                      <li
                        key={idx}
                        className="flex items-start gap-2 rounded-lg border border-slate-100 bg-slate-50/40 p-2.5"
                      >
                        <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-sky-600" />
                        <span>{finding}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                {/* Strict Separation: Observed Facts vs. Suggested Business Actions */}
                <div className="mt-6 grid grid-cols-1 gap-5 md:grid-cols-2">
                  {/* Column 1: Strictly Observed Facts */}
                  <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
                    <div className="flex items-center gap-2 text-xs font-bold tracking-wider text-slate-700 uppercase">
                      <FileSearch className="h-4 w-4 text-sky-600" />
                      Observed Facts (Direct Review Evidence)
                    </div>
                    <ul className="mt-3 space-y-2.5 text-xs text-slate-700">
                      {activeAnswer.observed_facts.map((fact, idx) => (
                        <li
                          key={idx}
                          className="rounded-lg border border-slate-200/80 bg-white p-2.5 leading-relaxed"
                        >
                          {fact}
                        </li>
                      ))}
                    </ul>
                  </div>

                  {/* Column 2: Suggested Business Actions */}
                  <div className="rounded-xl border border-teal-200 bg-teal-50/40 p-4">
                    <div className="flex items-center gap-2 text-xs font-bold tracking-wider text-teal-900 uppercase">
                      <CheckCircle2 className="h-4 w-4 text-teal-600" />
                      Suggested Business Actions (Recommendations)
                    </div>
                    <ul className="mt-3 space-y-2.5 text-xs text-teal-950">
                      {activeAnswer.suggested_actions.map((act, idx) => (
                        <li
                          key={idx}
                          className="rounded-lg border border-teal-200/80 bg-white p-2.5 leading-relaxed"
                        >
                          {act}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                {/* Clickable Cited Review ID Pills */}
                {activeAnswer.relevant_review_ids.length > 0 && (
                  <div className="mt-5 flex flex-wrap items-center gap-1.5 border-t border-slate-100 pt-4 text-xs">
                    <span className="font-semibold text-slate-500 mr-1">
                      Cited Review IDs ({activeAnswer.relevant_review_ids.length}):
                    </span>
                    {activeAnswer.relevant_review_ids.map((id) => (
                      <button
                        key={id}
                        onClick={() =>
                          openDrilldown({
                            title: `Cited Evidence Record ${id}`,
                            subtitle: `Retrieved for query: "${activeAnswer.query}"`,
                            reviewIds: [id],
                          })
                        }
                        className="rounded-md bg-slate-900 px-2 py-0.5 font-mono text-xs font-semibold text-white hover:bg-sky-600"
                      >
                        {id}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              {/* Retrieved Supporting Evidence Records Table */}
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
                <div className="mb-3 flex items-center justify-between">
                  <div>
                    <h3 className="text-base font-bold text-slate-900">
                      Retrieved Supporting Review Evidence (
                      {activeAnswer.supporting_evidence.length} Records)
                    </h3>
                    <p className="text-xs text-slate-500">
                      Ranked by Hybrid Score (48% pgvector Semantic Cosine + 34% Lexical Overlap +
                      Topic & Recency Boost)
                    </p>
                  </div>
                </div>

                <div className="space-y-3">
                  {activeAnswer.supporting_evidence.map((ev) => (
                    <div
                      key={ev.review_id}
                      className="rounded-xl border border-slate-200 bg-slate-50/40 p-3.5 text-xs"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() =>
                              openDrilldown({
                                title: `Review ${ev.review_id}`,
                                reviewIds: [ev.review_id],
                              })
                            }
                            className="rounded bg-slate-900 px-2 py-0.5 font-mono font-bold text-white hover:bg-sky-600"
                          >
                            {ev.review_id}
                          </button>
                          <span className="font-bold text-slate-900">{ev.product_name}</span>
                          <span className="text-slate-400">({ev.product_id})</span>
                          <span className="font-bold text-amber-600">{ev.rating}★</span>
                        </div>
                        <div className="flex items-center gap-2 font-mono text-[11px]">
                          <span className="rounded bg-sky-50 px-2 py-0.5 text-sky-800 border border-sky-200">
                            Hybrid: {ev.hybrid_score.toFixed(3)}
                          </span>
                          <span className="text-slate-500">
                            Sem: {ev.semantic_score.toFixed(2)} | Lex: {ev.lexical_score.toFixed(2)}
                          </span>
                        </div>
                      </div>
                      <p className="mt-2 text-slate-700 leading-relaxed">{ev.review_text}</p>
                      <div className="mt-2 flex flex-wrap items-center justify-between text-[11px] text-slate-500">
                        <span>
                          Platform: {ev.platform} • Date: {ev.review_date} • Sentiment:{" "}
                          <strong>{ev.sentiment_label}</strong>
                        </span>
                        <span>Topics: {ev.matched_topics.join(", ") || "General"}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </>
          ) : null}
        </div>

        {/* Right Column: Session Conversation History */}
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
            <History className="h-4 w-4 text-sky-600" />
            <h2 className="text-sm font-bold text-slate-900">Copilot Query History</h2>
          </div>
          <div className="mt-3 max-h-[640px] space-y-2.5 overflow-y-auto pr-1">
            {sessionsData?.sessions?.map((s: any) => (
              <button
                key={s.session_id}
                onClick={() => {
                  const lastAssistant = [...(s.messages || [])]
                    .reverse()
                    .find((m: any) => m.role === "assistant");
                  if (lastAssistant?.structured_payload?.executive_summary) {
                    setActiveAnswer(lastAssistant.structured_payload);
                    setQueryInput(lastAssistant.structured_payload.query || s.title);
                  }
                }}
                className="w-full rounded-xl border border-slate-200 bg-slate-50/60 p-3 text-left text-xs transition hover:border-sky-300 hover:bg-white"
              >
                <div className="font-semibold text-slate-800 line-clamp-2">{s.title}</div>
                <div className="mt-1.5 flex items-center justify-between text-[10px] text-slate-400">
                  <span className="font-mono">{s.prompt_version_tag}</span>
                  <span>{s.message_count} msgs</span>
                </div>
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
