import React from "react";
import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  AlertCircle,
  AlertTriangle,
  ArrowUpRight,
  Bot,
  CheckCircle2,
  Flame,
  MessageSquare,
  ShieldCheck,
  Sparkles,
  Star,
  ThumbsDown,
  ThumbsUp,
  TrendingUp,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { useFilters } from "../context/FilterContext";
import { api } from "../lib/api";
import type { BusinessInsightCard } from "../types/api";

const SENTIMENT_COLORS: Record<string, string> = {
  Positive: "#0d9488",
  Negative: "#e11d48",
  Mixed: "#d97706",
  Neutral: "#64748b",
};

export const OverviewPage: React.FC = () => {
  const { filters, openDrilldown } = useFilters();

  const { data: analytics, isLoading } = useQuery({
    queryKey: ["analytics-overview", filters],
    queryFn: () => api.getAnalytics(filters),
  });

  const { data: insightsData } = useQuery({
    queryKey: ["insights-overview"],
    queryFn: () => api.getInsights(),
  });

  if (isLoading || !analytics) {
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-6">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div
              key={i}
              className="h-28 animate-pulse rounded-xl border border-slate-200 bg-white p-4"
            />
          ))}
        </div>
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          <div className="h-80 animate-pulse rounded-xl border border-slate-200 bg-white lg:col-span-2" />
          <div className="h-80 animate-pulse rounded-xl border border-slate-200 bg-white" />
        </div>
      </div>
    );
  }

  const ov = analytics.overview;
  const topInsights: BusinessInsightCard[] = insightsData?.insights?.slice(0, 4) || [];

  return (
    <div className="space-y-6">
      {/* Page Title & Quick Copilot CTA */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Voice of Consumer Executive Command Center
          </h1>
          <p className="text-sm text-slate-500">
            Real-time consumer sentiment, defect detection, and evidence-backed product intelligence
            across <strong className="text-slate-700">{ov.total_reviews.toLocaleString()}</strong>{" "}
            verified review records.
          </p>
        </div>
        <div className="flex items-center gap-2.5">
          <Link
            to="/copilot"
            className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-xs font-semibold text-white shadow-xs transition hover:bg-slate-800"
          >
            <Bot className="h-4 w-4 text-teal-400" />
            Ask RAG Copilot
          </Link>
          <a
            href={api.getPdfReportUrl(filters)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Export PDF Brief <ArrowUpRight className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>

      {/* 6 Required Executive KPI Cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-6">
        {/* 1. Total Reviews Analysed */}
        <button
          onClick={() =>
            openDrilldown({
              title: "All Analysed Consumer Reviews",
              subtitle: "Filtered review dataset currently active in the command center",
            })
          }
          className="group rounded-xl border border-slate-200 bg-white p-4 text-left shadow-xs transition hover:border-sky-400"
        >
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Total Reviews Analysed</span>
            <MessageSquare className="h-4 w-4 text-sky-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">
            {ov.total_reviews.toLocaleString()}
          </div>
          <div className="mt-1 flex items-center gap-1 text-[11px] text-emerald-600 font-medium">
            <ShieldCheck className="h-3.5 w-3.5" />
            {ov.verified_purchase_pct}% Verified Buyers
          </div>
        </button>

        {/* 2. Average Rating */}
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Average Rating</span>
            <Star className="h-4 w-4 fill-amber-400 text-amber-500" />
          </div>
          <div className="mt-2 flex items-baseline gap-1.5">
            <span className="text-2xl font-bold text-slate-900">
              {ov.average_rating.toFixed(2)}
            </span>
            <span className="text-xs text-slate-400">/ 5.00</span>
          </div>
          <div className="mt-1 text-[11px] text-slate-500">
            Across 12 Personal Care & Beauty SKUs
          </div>
        </div>

        {/* 3. Positive Sentiment % */}
        <button
          onClick={() =>
            openDrilldown({
              title: "Positive Sentiment Reviews",
              subtitle: "Reviews classified as Positive by the Sentiment Engine",
              sentiment: "Positive",
            })
          }
          className="rounded-xl border border-slate-200 bg-white p-4 text-left shadow-xs transition hover:border-teal-400"
        >
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Positive Sentiment</span>
            <ThumbsUp className="h-4 w-4 text-teal-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-teal-700">{ov.positive_pct}%</div>
          <div className="mt-1 text-[11px] text-slate-500">Click to inspect positive reviews →</div>
        </button>

        {/* 4. Negative Sentiment % */}
        <button
          onClick={() =>
            openDrilldown({
              title: "Negative Sentiment Reviews",
              subtitle: "Reviews classified as Negative requiring quality attention",
              sentiment: "Negative",
            })
          }
          className="rounded-xl border border-slate-200 bg-white p-4 text-left shadow-xs transition hover:border-rose-400"
        >
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Negative Sentiment</span>
            <ThumbsDown className="h-4 w-4 text-rose-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-rose-600">{ov.negative_pct}%</div>
          <div className="mt-1 text-[11px] text-slate-500">
            Mixed/Neutral: {(ov.mixed_pct + ov.neutral_pct).toFixed(1)}%
          </div>
        </button>

        {/* 5. Number of Identified Issues */}
        <button
          onClick={() =>
            openDrilldown({
              title: "Identified Product & Experience Issues",
              subtitle: "Reviews flagged with one or more customer complaint topics",
              isIssueOnly: true,
            })
          }
          className="rounded-xl border border-slate-200 bg-white p-4 text-left shadow-xs transition hover:border-amber-400"
        >
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Identified Issues</span>
            <AlertTriangle className="h-4 w-4 text-amber-500" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">
            {ov.identified_issues_count.toLocaleString()}
          </div>
          <div className="mt-1 text-[11px] text-amber-700 font-medium">
            Traceable topic defect tags →
          </div>
        </button>

        {/* 6. Emerging Complaint Count */}
        <Link
          to="/reports"
          className="rounded-xl border border-rose-200 bg-rose-50/50 p-4 text-left shadow-xs transition hover:bg-rose-50"
        >
          <div className="flex items-center justify-between text-xs font-semibold text-rose-700">
            <span>Emerging Complaints</span>
            <Flame className="h-4 w-4 text-rose-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-rose-700">
            {ov.emerging_complaints_count}
          </div>
          <div className="mt-1 text-[11px] text-rose-600 font-medium">
            Active 30-day spike clusters →
          </div>
        </Link>
      </div>

      {/* Charts Row: Sentiment Trends Over Time & Sentiment Distribution */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Monthly Sentiment Volume Trend */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Consumer Sentiment Velocity Over Time
              </h2>
              <p className="text-xs text-slate-500">
                Monthly trajectory of Positive, Negative, Mixed, and Neutral reviews
              </p>
            </div>
            <span className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
              6-Month Rolling Window
            </span>
          </div>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={analytics.sentiment_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Area
                  type="monotone"
                  dataKey="Positive"
                  stackId="1"
                  stroke="#0d9488"
                  fill="#14b8a6"
                  fillOpacity={0.75}
                />
                <Area
                  type="monotone"
                  dataKey="Mixed"
                  stackId="1"
                  stroke="#d97706"
                  fill="#f59e0b"
                  fillOpacity={0.7}
                />
                <Area
                  type="monotone"
                  dataKey="Neutral"
                  stackId="1"
                  stroke="#64748b"
                  fill="#94a3b8"
                  fillOpacity={0.6}
                />
                <Area
                  type="monotone"
                  dataKey="Negative"
                  stackId="1"
                  stroke="#e11d48"
                  fill="#f43f5e"
                  fillOpacity={0.8}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Sentiment Distribution Donut & Star Breakdown */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-bold text-slate-900">Sentiment Share Breakdown</h2>
          <p className="text-xs text-slate-500">
            Click any slice or bar to inspect underlying reviews
          </p>
          <div className="mt-2 h-52">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={analytics.sentiment_distribution}
                  dataKey="count"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  innerRadius={48}
                  outerRadius={76}
                  paddingAngle={3}
                  onClick={(entry) =>
                    openDrilldown({
                      title: `${entry.name} Sentiment Reviews`,
                      sentiment: entry.name,
                    })
                  }
                  className="cursor-pointer"
                >
                  {analytics.sentiment_distribution.map((entry) => (
                    <Cell key={entry.name} fill={SENTIMENT_COLORS[entry.name] || "#64748b"} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 space-y-1.5 border-t border-slate-100 pt-3">
            {analytics.rating_distribution.map((r) => (
              <div key={r.rating} className="flex items-center gap-2 text-xs">
                <span className="w-14 font-medium text-slate-600">{r.rating}</span>
                <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100">
                  <div
                    className="h-full rounded-full bg-sky-600"
                    style={{ width: `${Math.min(100, r.percentage)}%` }}
                  />
                </div>
                <span className="w-12 text-right font-semibold text-slate-700">
                  {r.percentage}%
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Actionable Business Insights Preview Cards */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-teal-600" />
              <h2 className="text-base font-bold text-slate-900">
                Priority Evidence-Backed Business Insights
              </h2>
            </div>
            <p className="text-xs text-slate-500">
              Automatically synthesized operational risks and quality improvement opportunities with
              direct review traceability
            </p>
          </div>
          <Link to="/reports" className="text-xs font-semibold text-sky-600 hover:text-sky-700">
            View All Insight Cards & Competitor Benchmarks →
          </Link>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {topInsights.map((ins) => (
            <div
              key={ins.insight_code}
              className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/60 p-4 transition hover:border-sky-300 hover:bg-white"
            >
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase ${
                      ins.severity === "critical"
                        ? "bg-rose-100 text-rose-800 border border-rose-300"
                        : ins.severity === "high"
                          ? "bg-amber-100 text-amber-800 border border-amber-300"
                          : "bg-sky-100 text-sky-800 border border-sky-200"
                    }`}
                  >
                    {ins.severity} • {ins.insight_type.replace("_", " ")}
                  </span>
                  <span className="font-mono text-xs text-slate-500">
                    {ins.supporting_review_count.toLocaleString()} supporting reviews (
                    {ins.trend_delta_pct >= 0 ? "+" : ""}
                    {ins.trend_delta_pct}% 30d trend)
                  </span>
                </div>
                <h3 className="mt-2 text-sm font-bold text-slate-900">{ins.title}</h3>
                <p className="mt-1 text-xs text-slate-600">{ins.business_issue}</p>
                <div className="mt-2.5 rounded-lg border border-teal-200 bg-teal-50/60 p-2.5 text-xs text-teal-950">
                  <strong>Recommended Action:</strong> {ins.suggested_action}
                </div>
              </div>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/80 pt-2.5 text-xs">
                <div className="flex flex-wrap items-center gap-1">
                  <span className="text-slate-400">Sample IDs:</span>
                  {ins.supporting_review_ids.slice(0, 3).map((id) => (
                    <button
                      key={id}
                      onClick={() =>
                        openDrilldown({
                          title: `Evidence Record ${id}`,
                          subtitle: ins.title,
                          reviewIds: [id],
                        })
                      }
                      className="rounded bg-slate-200/80 px-1.5 py-0.5 font-mono text-[11px] font-medium text-slate-800 hover:bg-sky-100 hover:text-sky-800"
                    >
                      {id}
                    </button>
                  ))}
                </div>
                <button
                  onClick={() =>
                    openDrilldown({
                      title: ins.title,
                      subtitle: `${ins.supporting_review_count} supporting review records`,
                      topicCode: ins.topic_code,
                      isIssueOnly: true,
                    })
                  }
                  className="font-semibold text-sky-600 hover:text-sky-800"
                >
                  Inspect All {ins.supporting_review_count} Reviews →
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Product Sentiment & Defect Overview Table */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-base font-bold text-slate-900">SKU Performance & Defect Matrix</h2>
            <p className="text-xs text-slate-500">
              Click any SKU row to inspect its supporting customer reviews
            </p>
          </div>
          <Link to="/products" className="text-xs font-semibold text-sky-600 hover:text-sky-700">
            Open Product Comparison Studio →
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold text-slate-600 uppercase">
                <th className="px-3 py-2.5">SKU / Product</th>
                <th className="px-3 py-2.5">Brand</th>
                <th className="px-3 py-2.5">Category</th>
                <th className="px-3 py-2.5 text-right">Reviews</th>
                <th className="px-3 py-2.5 text-right">Avg Rating</th>
                <th className="px-3 py-2.5 text-right">Positive %</th>
                <th className="px-3 py-2.5 text-right">Negative %</th>
                <th className="px-3 py-2.5 text-right">Issue Flags</th>
                <th className="px-3 py-2.5 text-right">Traceability</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {analytics.sentiment_by_product.map((p) => (
                <tr key={p.product_id} className="hover:bg-slate-50/80">
                  <td className="px-3 py-2.5 font-semibold text-slate-900">
                    <div>{p.product_name}</div>
                    <div className="font-mono text-[10px] text-slate-400">{p.product_id}</div>
                  </td>
                  <td className="px-3 py-2.5 text-slate-600">{p.brand}</td>
                  <td className="px-3 py-2.5">
                    <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                      {p.category}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-right font-medium">{p.total.toLocaleString()}</td>
                  <td className="px-3 py-2.5 text-right font-bold text-slate-900">
                    {p.avg_rating.toFixed(2)} ★
                  </td>
                  <td className="px-3 py-2.5 text-right font-semibold text-teal-700">
                    {p.positive_pct}%
                  </td>
                  <td className="px-3 py-2.5 text-right font-semibold text-rose-600">
                    {p.negative_pct}%
                  </td>
                  <td className="px-3 py-2.5 text-right font-medium text-amber-700">
                    {p.issue_count.toLocaleString()}
                  </td>
                  <td className="px-3 py-2.5 text-right">
                    <button
                      onClick={() =>
                        openDrilldown({
                          title: `${p.product_name} (${p.product_id})`,
                          subtitle: `${p.total} reviews • Avg Rating ${p.avg_rating}/5`,
                          productId: p.product_id,
                        })
                      }
                      className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-sky-600 hover:border-sky-300 hover:bg-sky-50"
                    >
                      Inspect Reviews
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
