import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, Clock, FlaskConical, Play, ShieldCheck, XCircle } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../lib/api";

export const EvaluationPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [selectedPromptTag, setSelectedPromptTag] = useState("v1.0-grounded-strict");
  const [selectedProvider, setSelectedProvider] = useState("demo");
  const [selectedRunIndex, setSelectedRunIndex] = useState(0);

  const { data, isLoading } = useQuery({
    queryKey: ["evaluations-data"],
    queryFn: api.getEvaluations,
  });

  const runMutation = useMutation({
    mutationFn: () =>
      api.runEvaluation({
        dataset_version: "eval-voc-v1.0",
        prompt_version_tag: selectedPromptTag,
        provider_mode: selectedProvider,
      }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["evaluations-data"] });
      setSelectedRunIndex(0);
    },
  });

  if (isLoading || !data) {
    return (
      <div className="space-y-6">
        <div className="h-36 animate-pulse rounded-xl border border-slate-200 bg-white" />
        <div className="h-96 animate-pulse rounded-xl border border-slate-200 bg-white" />
      </div>
    );
  }

  const runs = data.runs || [];
  const activeRun = runs[selectedRunIndex] || runs[0];

  const chartComparisonData = runs.slice(0, 6).map((r: any) => ({
    label: `${r.prompt_version_tag} (${r.run_id.slice(-4)})`,
    Precision: Math.round(r.avg_retrieval_precision * 100),
    Recall: Math.round(r.avg_retrieval_recall * 100),
    CitationAccuracy: Math.round(r.avg_citation_correctness * 100),
    Groundedness: Math.round(r.avg_groundedness * 100),
    Relevance: Math.round(r.avg_answer_relevance * 100),
  }));

  return (
    <div className="space-y-6">
      {/* Header & Benchmark Trigger */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            LLM & RAG Evaluation Framework
          </h1>
          <p className="text-sm text-slate-500">
            Versioned benchmark dataset (eval-voc-v1.0) measuring Retrieval Precision, Recall,
            Citation Correctness, Groundedness, and Adversarial Unsupported Claim Rates.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Evaluation Prompt Version"
            value={selectedPromptTag}
            onChange={(e) => setSelectedPromptTag(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800"
          >
            {data.prompt_versions.map((p: any) => (
              <option key={p.version_tag} value={p.version_tag}>
                {p.version_tag} — {p.name}
              </option>
            ))}
          </select>

          <select
            aria-label="Evaluation Provider Mode"
            value={selectedProvider}
            onChange={(e) => setSelectedProvider(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-800"
          >
            <option value="demo">Demo Grounded RAG Engine</option>
            <option value="openai">OpenAI-Compatible API</option>
          </select>

          <button
            onClick={() => runMutation.mutate()}
            disabled={runMutation.isPending}
            className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white shadow-xs hover:bg-slate-800 disabled:opacity-50"
          >
            <Play className="h-3.5 w-3.5 text-teal-400" />
            {runMutation.isPending ? "Executing 8-Case Suite..." : "Run Evaluation Suite"}
          </button>
        </div>
      </div>

      {/* Active Run 7 KPI Metric Cards */}
      {activeRun && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
          <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs">
            <div className="text-[11px] font-medium text-slate-500">Retrieval Precision</div>
            <div className="mt-1 text-xl font-bold text-slate-900">
              {Math.round(activeRun.avg_retrieval_precision * 100)}%
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs">
            <div className="text-[11px] font-medium text-slate-500">Retrieval Recall</div>
            <div className="mt-1 text-xl font-bold text-slate-900">
              {Math.round(activeRun.avg_retrieval_recall * 100)}%
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs">
            <div className="text-[11px] font-medium text-slate-500">Citation Correctness</div>
            <div className="mt-1 text-xl font-bold text-teal-700">
              {Math.round(activeRun.avg_citation_correctness * 100)}%
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs">
            <div className="text-[11px] font-medium text-slate-500">Groundedness</div>
            <div className="mt-1 text-xl font-bold text-teal-700">
              {Math.round(activeRun.avg_groundedness * 100)}%
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs">
            <div className="text-[11px] font-medium text-slate-500">Answer Relevance</div>
            <div className="mt-1 text-xl font-bold text-sky-700">
              {Math.round(activeRun.avg_answer_relevance * 100)}%
            </div>
          </div>
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3.5 shadow-xs">
            <div className="text-[11px] font-semibold text-emerald-800">Unsupported Claim Rate</div>
            <div className="mt-1 text-xl font-bold text-emerald-700">
              {Math.round(activeRun.unsupported_claim_rate * 100)}%
            </div>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-3.5 shadow-xs">
            <div className="text-[11px] font-medium text-slate-500">Avg Latency</div>
            <div className="mt-1 text-xl font-bold text-slate-900">
              {activeRun.avg_latency_ms} ms
            </div>
          </div>
        </div>
      )}

      {/* Prompt Version & Provider Comparison Screen */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-bold text-slate-900">
            Prompt Version & Configuration Comparison Chart
          </h2>
          <p className="text-xs text-slate-500">
            Side-by-side quality comparison across prompt versions and evaluation runs
          </p>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartComparisonData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" tick={{ fontSize: 10 }} />
                <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="Precision" fill="#0284c7" />
                <Bar dataKey="Recall" fill="#0d9488" />
                <Bar dataKey="CitationAccuracy" fill="#10b981" />
                <Bar dataKey="Groundedness" fill="#6366f1" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Runs History Selector Table */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-bold text-slate-900">
            Executed Evaluation Runs ({runs.length})
          </h2>
          <p className="text-xs text-slate-500">
            Click any run to inspect its per-question evaluation breakdown below
          </p>
          <div className="mt-3 max-h-64 overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold text-slate-600">
                  <th className="px-2.5 py-2">Run ID</th>
                  <th className="px-2.5 py-2">Prompt Version</th>
                  <th className="px-2.5 py-2 text-right">Citation</th>
                  <th className="px-2.5 py-2 text-right">Grounded</th>
                  <th className="px-2.5 py-2 text-right">Unsup. Rate</th>
                  <th className="px-2.5 py-2 text-right">Latency</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {runs.map((r: any, idx: number) => (
                  <tr
                    key={r.run_id}
                    onClick={() => setSelectedRunIndex(idx)}
                    className={`cursor-pointer ${
                      idx === selectedRunIndex ? "bg-sky-50 font-semibold" : "hover:bg-slate-50"
                    }`}
                  >
                    <td className="px-2.5 py-2 font-mono">{r.run_id}</td>
                    <td className="px-2.5 py-2 font-mono text-sky-700">{r.prompt_version_tag}</td>
                    <td className="px-2.5 py-2 text-right">
                      {Math.round(r.avg_citation_correctness * 100)}%
                    </td>
                    <td className="px-2.5 py-2 text-right">
                      {Math.round(r.avg_groundedness * 100)}%
                    </td>
                    <td className="px-2.5 py-2 text-right text-emerald-700">
                      {Math.round(r.unsupported_claim_rate * 100)}%
                    </td>
                    <td className="px-2.5 py-2 text-right">{r.avg_latency_ms}ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* Case-by-Case Breakdown Table */}
      {activeRun && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Benchmark Case-by-Case Breakdown — {activeRun.run_id} (
                {activeRun.prompt_version_tag})
              </h2>
              <p className="text-xs text-slate-500">
                Includes standard VoC queries and adversarial unsupported-evidence test cases
                (EVAL-07 & EVAL-08)
              </p>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold text-slate-600 uppercase">
                  <th className="px-3 py-2.5">Case ID</th>
                  <th className="px-3 py-2.5">Category & Query</th>
                  <th className="px-3 py-2.5 text-center">Guardrail</th>
                  <th className="px-3 py-2.5 text-right">Precision</th>
                  <th className="px-3 py-2.5 text-right">Recall</th>
                  <th className="px-3 py-2.5 text-right">Citation</th>
                  <th className="px-3 py-2.5 text-right">Unsup. Claims</th>
                  <th className="px-3 py-2.5 text-center">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {activeRun.case_results.map((c: any) => (
                  <tr key={c.case_id} className="hover:bg-slate-50">
                    <td className="px-3 py-2.5 font-mono font-bold text-slate-900">{c.case_id}</td>
                    <td className="max-w-md px-3 py-2.5">
                      <div className="text-[10px] font-bold text-sky-700 uppercase">
                        {c.category}
                      </div>
                      <div className="font-semibold text-slate-800">{c.query}</div>
                      <div className="mt-1 text-[11px] text-slate-500 line-clamp-2">
                        {c.executive_summary_preview}
                      </div>
                    </td>
                    <td className="px-3 py-2.5 text-center">
                      {c.expect_insufficient_evidence ? (
                        <span className="rounded bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-800">
                          Must Abstain
                        </span>
                      ) : (
                        <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] text-slate-600">
                          Supported
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-2.5 text-right font-medium">
                      {Math.round(c.retrieval_precision * 100)}%
                    </td>
                    <td className="px-3 py-2.5 text-right font-medium">
                      {Math.round(c.retrieval_recall * 100)}%
                    </td>
                    <td className="px-3 py-2.5 text-right font-bold text-teal-700">
                      {Math.round(c.citation_correctness * 100)}%
                    </td>
                    <td className="px-3 py-2.5 text-right font-bold text-emerald-700">
                      {Math.round(c.unsupported_claim_rate * 100)}%
                    </td>
                    <td className="px-3 py-2.5 text-center">
                      {c.passed ? (
                        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-bold text-emerald-700 border border-emerald-200">
                          <CheckCircle2 className="h-3 w-3" /> PASS
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 text-[11px] font-bold text-rose-700">
                          <XCircle className="h-3 w-3" /> FAIL
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
