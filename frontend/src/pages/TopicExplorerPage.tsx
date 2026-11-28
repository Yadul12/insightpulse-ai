import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  Check,
  Edit3,
  ExternalLink,
  Search,
  Settings2,
  Tag,
  X,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useFilters } from "../context/FilterContext";
import { api } from "../lib/api";
import type { TopicAnalyticsItem } from "../types/api";

export const TopicExplorerPage: React.FC = () => {
  const { filters, openDrilldown } = useFilters();
  const queryClient = useQueryClient();
  const [selectedTopicCode, setSelectedTopicCode] = useState<string>("packaging_quality");
  const [editingTopic, setEditingTopic] = useState<TopicAnalyticsItem | null>(null);
  const [aliasInput, setAliasInput] = useState("");
  const [issueKwInput, setIssueKwInput] = useState("");
  const [categoryInput, setCategoryInput] = useState("");
  const [descInput, setDescInput] = useState("");

  const { data, isLoading } = useQuery({
    queryKey: ["topics-analytics", filters],
    queryFn: () => api.getTopics(filters),
  });

  const updateMutation = useMutation({
    mutationFn: (payload: { code: string; body: any }) =>
      api.updateTopicDefinition(payload.code, payload.body),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["topics-analytics"] });
      setEditingTopic(null);
    },
  });

  if (isLoading || !data) {
    return (
      <div className="space-y-6">
        <div className="h-80 animate-pulse rounded-xl border border-slate-200 bg-white" />
        <div className="h-80 animate-pulse rounded-xl border border-slate-200 bg-white" />
      </div>
    );
  }

  const topics: TopicAnalyticsItem[] = data.topics;
  const activeTopic = topics.find((t) => t.topic_code === selectedTopicCode) || topics[0];

  const handleOpenEditor = (t: TopicAnalyticsItem) => {
    setEditingTopic(t);
    setAliasInput(t.aliases.join(", "));
    setIssueKwInput(t.issue_keywords.join(", "));
    setCategoryInput(t.category_group);
    setDescInput(t.description);
  };

  const handleSaveTopic = (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingTopic) return;
    updateMutation.mutate({
      code: editingTopic.topic_code,
      body: {
        topic_code: editingTopic.topic_code,
        topic_name: editingTopic.topic_name,
        category_group: categoryInput,
        description: descInput,
        aliases: aliasInput
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        issue_keywords: issueKwInput
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        is_active: true,
      },
    });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Topic Extraction, Issue Clustering & Evidence Explorer
          </h1>
          <p className="text-sm text-slate-500">
            Drill down from any customer topic cluster into extracted phrases, keyword frequencies,
            product comparisons, and original supporting reviews.
          </p>
        </div>
        {activeTopic && (
          <button
            onClick={() => handleOpenEditor(activeTopic)}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-xs hover:bg-slate-50"
          >
            <Settings2 className="h-4 w-4 text-sky-600" />
            Edit Topic Taxonomy & Aliases
          </button>
        )}
      </div>

      {/* Topic Frequency & Issue Volume Chart */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <h2 className="text-base font-bold text-slate-900">
          Topic Mention Volume vs. Customer Issue Flags
        </h2>
        <p className="text-xs text-slate-500">
          Click any topic card below to inspect trend velocity, affected SKUs, and supporting review
          records
        </p>
        <div className="mt-4 h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={topics}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="topic_name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar
                dataKey="total_mentions"
                name="Total Mentions"
                fill="#0284c7"
                radius={[4, 4, 0, 0]}
              />
              <Bar
                dataKey="issue_count"
                name="Issue / Complaint Mentions"
                fill="#e11d48"
                radius={[4, 4, 0, 0]}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Topic Cards Grid + Deep Drill-Down Panel */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Selectable Topic Clusters List */}
        <div className="space-y-3">
          <h2 className="text-sm font-bold tracking-wider text-slate-600 uppercase">
            Topic Clusters ({topics.length})
          </h2>
          {topics.map((t) => {
            const isSelected = activeTopic?.topic_code === t.topic_code;
            return (
              <div
                key={t.topic_code}
                onClick={() => setSelectedTopicCode(t.topic_code)}
                role="button"
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === "Enter" || e.key === " ") setSelectedTopicCode(t.topic_code);
                }}
                className={`cursor-pointer rounded-xl border p-4 transition ${
                  isSelected
                    ? "border-sky-500 bg-sky-50/40 shadow-sm"
                    : "border-slate-200 bg-white hover:border-slate-300"
                }`}
              >
                <div className="flex items-center justify-between">
                  <div>
                    <span className="text-[10px] font-semibold text-slate-400 uppercase">
                      {t.category_group}
                    </span>
                    <h3 className="text-sm font-bold text-slate-900">{t.topic_name}</h3>
                  </div>
                  <button
                    type="button"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleOpenEditor(t);
                    }}
                    className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                    title="Edit topic aliases"
                  >
                    <Edit3 className="h-3.5 w-3.5" />
                  </button>
                </div>

                <div className="mt-2 flex items-center justify-between text-xs">
                  <span className="text-slate-600">
                    <strong>{t.total_mentions.toLocaleString()}</strong> mentions
                  </span>
                  <span className="font-semibold text-rose-600">
                    {t.issue_count.toLocaleString()} issues ({t.issue_rate_pct}%)
                  </span>
                </div>

                <div className="mt-2 flex flex-wrap gap-1">
                  {t.aliases.slice(0, 4).map((al) => (
                    <span
                      key={al}
                      className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] text-slate-600"
                    >
                      {al}
                    </span>
                  ))}
                </div>
              </div>
            );
          })}
        </div>

        {/* Active Topic Deep-Dive & Traceability View */}
        {activeTopic && (
          <div className="space-y-6 lg:col-span-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
                <div>
                  <span className="rounded-md bg-sky-100 px-2 py-0.5 text-xs font-bold text-sky-800">
                    {activeTopic.category_group}
                  </span>
                  <h2 className="mt-1 text-xl font-bold text-slate-900">
                    {activeTopic.topic_name}
                  </h2>
                  <p className="text-xs text-slate-500">{activeTopic.description}</p>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() =>
                      openDrilldown({
                        title: `${activeTopic.topic_name} — Issue Reviews`,
                        subtitle: `${activeTopic.issue_count} reviews flagged as customer complaints`,
                        topicCode: activeTopic.topic_code,
                        isIssueOnly: true,
                      })
                    }
                    className="rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white shadow-xs hover:bg-rose-700"
                  >
                    Inspect {activeTopic.issue_count} Issue Reviews →
                  </button>
                  <button
                    onClick={() =>
                      openDrilldown({
                        title: `${activeTopic.topic_name} — All Supporting Reviews`,
                        subtitle: `${activeTopic.total_mentions} total mentions`,
                        topicCode: activeTopic.topic_code,
                      })
                    }
                    className="rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    All {activeTopic.total_mentions} Mentions
                  </button>
                </div>
              </div>

              {/* Topic Trend Over Time */}
              <div className="mt-4">
                <h3 className="text-xs font-bold tracking-wider text-slate-500 uppercase">
                  Topic Mentions & Complaint Trajectory Over Time
                </h3>
                <div className="mt-2 h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={activeTopic.trend_series}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                      <YAxis tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend />
                      <Line
                        type="monotone"
                        dataKey="mentions"
                        name="Total Mentions"
                        stroke="#0284c7"
                        strokeWidth={2}
                      />
                      <Line
                        type="monotone"
                        dataKey="issues"
                        name="Complaint Flags"
                        stroke="#e11d48"
                        strokeWidth={2}
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Extracted Keywords & Product Comparison */}
              <div className="mt-6 grid grid-cols-1 gap-6 md:grid-cols-2">
                <div>
                  <h3 className="text-xs font-bold tracking-wider text-slate-500 uppercase">
                    Top Extracted Keywords & Phrases
                  </h3>
                  <div className="mt-2.5 flex flex-wrap gap-2">
                    {activeTopic.top_keywords.map((kw) => (
                      <span
                        key={kw.keyword}
                        className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-xs font-medium text-slate-800"
                      >
                        <Tag className="h-3 w-3 text-sky-600" />
                        {kw.keyword}
                        <span className="rounded bg-slate-200 px-1.5 py-0.2 text-[10px] font-bold">
                          {kw.count}
                        </span>
                      </span>
                    ))}
                  </div>

                  <div className="mt-4">
                    <h4 className="text-[11px] font-semibold text-slate-500 uppercase">
                      Configured Aliases:
                    </h4>
                    <p className="mt-1 text-xs text-slate-600">{activeTopic.aliases.join(", ")}</p>
                  </div>
                </div>

                <div>
                  <h3 className="text-xs font-bold tracking-wider text-slate-500 uppercase">
                    Most Affected Products for {activeTopic.topic_name}
                  </h3>
                  <div className="mt-2 space-y-2">
                    {activeTopic.product_comparison.map((pc) => (
                      <div
                        key={pc.product_id}
                        className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/60 px-3 py-2 text-xs"
                      >
                        <div className="truncate pr-2">
                          <div className="font-semibold text-slate-800 truncate">
                            {pc.product_name}
                          </div>
                          <div className="font-mono text-[10px] text-slate-400">
                            {pc.product_id}
                          </div>
                        </div>
                        <div className="flex items-center gap-2 shrink-0">
                          <span className="text-rose-600 font-bold">{pc.issues} issues</span>
                          <button
                            onClick={() =>
                              openDrilldown({
                                title: `${pc.product_name} — ${activeTopic.topic_name}`,
                                productId: pc.product_id,
                                topicCode: activeTopic.topic_code,
                              })
                            }
                            className="rounded border border-slate-300 bg-white px-2 py-0.5 text-[11px] font-semibold text-sky-600 hover:bg-sky-50"
                          >
                            Reviews
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Administrator Topic Category & Alias Editor Modal */}
      {editingTopic && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
          role="dialog"
          aria-label="Edit Topic Taxonomy Modal"
        >
          <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl">
            <div className="flex items-center justify-between border-b border-slate-200 pb-3">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Edit Topic Category & Aliases</h2>
                <p className="text-xs text-slate-500">
                  Topic Code: <span className="font-mono">{editingTopic.topic_code}</span>
                </p>
              </div>
              <button
                onClick={() => setEditingTopic(null)}
                className="rounded-lg p-1 text-slate-400 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleSaveTopic} className="mt-4 space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-700">Category Group</label>
                <input
                  type="text"
                  value={categoryInput}
                  onChange={(e) => setCategoryInput(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                  required
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-700">Description</label>
                <input
                  type="text"
                  value={descInput}
                  onChange={(e) => setDescInput(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-700">
                  Topic Aliases (comma-separated)
                </label>
                <textarea
                  rows={3}
                  value={aliasInput}
                  onChange={(e) => setAliasInput(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-700">
                  Issue Detection Keywords (comma-separated)
                </label>
                <textarea
                  rows={3}
                  value={issueKwInput}
                  onChange={(e) => setIssueKwInput(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setEditingTopic(null)}
                  className="rounded-xl border border-slate-300 px-4 py-2 font-semibold text-slate-700 hover:bg-slate-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={updateMutation.isPending}
                  className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-4 py-2 font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
                >
                  <Check className="h-4 w-4" />
                  {updateMutation.isPending ? "Saving..." : "Save Taxonomy Changes"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
