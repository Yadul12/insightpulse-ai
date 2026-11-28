import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  Award,
  Download,
  FileSpreadsheet,
  FileText,
  Sparkles,
  TrendingUp,
} from "lucide-react";
import { useFilters } from "../context/FilterContext";
import { api } from "../lib/api";
import type { BusinessInsightCard } from "../types/api";

export const ReportsPage: React.FC = () => {
  const { filters, openDrilldown } = useFilters();
  const [severityFilter, setSeverityFilter] = useState("All");
  const [typeFilter, setTypeFilter] = useState("All");

  const { data, isLoading } = useQuery({
    queryKey: ["business-insights-full", severityFilter, typeFilter],
    queryFn: () =>
      api.getInsights({
        severity: severityFilter,
        insight_type: typeFilter,
      }),
  });

  if (isLoading || !data) {
    return (
      <div className="space-y-6">
        <div className="h-44 animate-pulse rounded-xl border border-slate-200 bg-white" />
        <div className="h-96 animate-pulse rounded-xl border border-slate-200 bg-white" />
      </div>
    );
  }

  const insights: BusinessInsightCard[] = data.insights || [];

  return (
    <div className="space-y-6">
      {/* Header & Export Center */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Business Insights Engine & Executive Report Exports
          </h1>
          <p className="text-sm text-slate-500">
            Evidence-backed product improvement recommendations, satisfaction rankings, competitor
            benchmarks, and downloadable PDF/CSV reports.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <a
            href={api.getPdfReportUrl(filters)}
            className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2.5 text-xs font-semibold text-white shadow-xs hover:bg-slate-800"
          >
            <FileText className="h-4 w-4 text-teal-400" />
            Download PDF Executive Report
          </a>
          <a
            href={api.getCsvExportUrl(filters, 2500)}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-300 bg-white px-4 py-2.5 text-xs font-semibold text-slate-700 shadow-xs hover:bg-slate-50"
          >
            <FileSpreadsheet className="h-4 w-4 text-sky-600" />
            Export Filtered Reviews CSV
          </a>
        </div>
      </div>

      {/* Structured Insight Cards Filter & Catalog */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
          <div className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-teal-600" />
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Structured Consumer Intelligence Insight Cards ({insights.length})
              </h2>
              <p className="text-xs text-slate-500">
                Observational evidence synthesis — zero fabricated financial metrics or unverified
                causal claims
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <select
              aria-label="Filter Insights by Severity"
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700"
            >
              <option value="All">All Severities</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>

            <select
              aria-label="Filter Insights by Type"
              value={typeFilter}
              onChange={(e) => setTypeFilter(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700"
            >
              <option value="All">All Insight Types</option>
              <option value="emerging_complaint">Emerging Complaint</option>
              <option value="quality_alert">Quality Alert</option>
              <option value="improvement_opportunity">Improvement Opportunity</option>
              <option value="preference_trend">Preference Trend</option>
              <option value="competitor_gap">Competitor Gap</option>
            </select>
          </div>
        </div>

        <div className="space-y-4">
          {insights.map((ins) => (
            <div
              key={ins.insight_code}
              className="rounded-xl border border-slate-200 bg-slate-50/50 p-5 transition hover:border-sky-300 hover:bg-white"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="rounded bg-slate-900 px-2 py-0.5 font-mono text-xs font-bold text-white">
                    {ins.insight_code}
                  </span>
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-xs font-bold uppercase ${
                      ins.severity === "critical"
                        ? "bg-rose-100 text-rose-800 border border-rose-300"
                        : ins.severity === "high"
                          ? "bg-amber-100 text-amber-800 border border-amber-300"
                          : "bg-sky-100 text-sky-800 border border-sky-200"
                    }`}
                  >
                    {ins.severity} • {ins.insight_type.replace("_", " ")}
                  </span>
                </div>
                <span className="text-xs font-semibold text-slate-600">
                  Supporting Evidence:{" "}
                  <strong className="text-slate-900">
                    {ins.supporting_review_count.toLocaleString()} reviews
                  </strong>{" "}
                  ({ins.trend_delta_pct >= 0 ? "+" : ""}
                  {ins.trend_delta_pct}% 30d delta)
                </span>
              </div>

              <h3 className="mt-2.5 text-base font-bold text-slate-900">{ins.title}</h3>

              <div className="mt-3 grid grid-cols-1 gap-4 md:grid-cols-3 text-xs">
                <div className="rounded-lg border border-slate-200 bg-white p-3">
                  <div className="font-bold text-slate-500 uppercase text-[10px]">
                    1. Business Issue & Evidence
                  </div>
                  <p className="mt-1 text-slate-800 font-medium">{ins.business_issue}</p>
                  <p className="mt-1.5 text-slate-600">{ins.evidence_summary}</p>
                </div>

                <div className="rounded-lg border border-slate-200 bg-white p-3">
                  <div className="font-bold text-slate-500 uppercase text-[10px]">
                    2. Operational Impact & Affected Products
                  </div>
                  <p className="mt-1 text-slate-700">{ins.impact_assessment}</p>
                  <div className="mt-2 flex flex-wrap gap-1">
                    {ins.affected_products.map((ap) => (
                      <span
                        key={ap.product_id}
                        className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-800"
                      >
                        {ap.product_name} ({ap.count})
                      </span>
                    ))}
                  </div>
                </div>

                <div className="rounded-lg border border-teal-200 bg-teal-50/50 p-3">
                  <div className="font-bold text-teal-800 uppercase text-[10px]">
                    3. Recommended Business Action
                  </div>
                  <p className="mt-1 text-teal-950 font-medium leading-relaxed">
                    {ins.suggested_action}
                  </p>
                </div>
              </div>

              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200/80 pt-3 text-xs">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="font-semibold text-slate-500">
                    Supporting Review References:
                  </span>
                  {ins.supporting_review_ids.slice(0, 6).map((rid) => (
                    <button
                      key={rid}
                      onClick={() =>
                        openDrilldown({
                          title: `Supporting Review ${rid}`,
                          subtitle: ins.title,
                          reviewIds: [rid],
                        })
                      }
                      className="rounded bg-slate-200/80 px-2 py-0.5 font-mono text-[11px] font-semibold text-slate-800 hover:bg-sky-100 hover:text-sky-800"
                    >
                      {rid}
                    </button>
                  ))}
                </div>
                <button
                  onClick={() =>
                    openDrilldown({
                      title: ins.title,
                      subtitle: `All ${ins.supporting_review_count} supporting review records`,
                      topicCode: ins.topic_code,
                      isIssueOnly: true,
                    })
                  }
                  className="font-semibold text-sky-600 hover:text-sky-800"
                >
                  Drill Down into All {ins.supporting_review_count} Supporting Reviews →
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Competitor Benchmark & Product Satisfaction Ranking Tables */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Competitor Benchmark Comparison */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-bold text-slate-900">
            Portfolio vs. Competitor Brand Benchmark (Supplied Dataset)
          </h2>
          <p className="text-xs text-slate-500">
            Comparative performance against synthetic competitor benchmark SKUs
          </p>
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold text-slate-600">
                  <th className="px-3 py-2">Brand</th>
                  <th className="px-3 py-2">Role</th>
                  <th className="px-3 py-2 text-right">Reviews</th>
                  <th className="px-3 py-2 text-right">Avg Rating</th>
                  <th className="px-3 py-2 text-right">Pos %</th>
                  <th className="px-3 py-2 text-right">Neg %</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.competitor_comparisons.map((c: any) => (
                  <tr key={c.brand}>
                    <td className="px-3 py-2.5 font-semibold text-slate-900">{c.brand}</td>
                    <td className="px-3 py-2.5">
                      <span
                        className={`rounded px-2 py-0.5 text-[10px] font-bold ${
                          c.is_portfolio_brand
                            ? "bg-sky-50 text-sky-800"
                            : "bg-amber-50 text-amber-800"
                        }`}
                      >
                        {c.segment_role}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 text-right">{c.total_reviews}</td>
                    <td className="px-3 py-2.5 text-right font-bold">{c.avg_rating}★</td>
                    <td className="px-3 py-2.5 text-right text-teal-700 font-semibold">
                      {c.positive_pct}%
                    </td>
                    <td className="px-3 py-2.5 text-right text-rose-600 font-semibold">
                      {c.negative_pct}%
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Product Satisfaction Ranking */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-bold text-slate-900">
            Product Satisfaction & Quality Index Leaderboard
          </h2>
          <p className="text-xs text-slate-500">
            Ranked by composite CSAT Index and issue density per 100 reviews
          </p>
          <div className="mt-4 max-h-72 overflow-y-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold text-slate-600">
                  <th className="px-3 py-2">Rank / SKU</th>
                  <th className="px-3 py-2 text-right">CSAT Index</th>
                  <th className="px-3 py-2 text-right">Rating</th>
                  <th className="px-3 py-2 text-right">Issues / 100</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.product_satisfaction_ranking.map((p: any, idx: number) => (
                  <tr key={p.product_id} className="hover:bg-slate-50">
                    <td className="px-3 py-2">
                      <span className="mr-2 font-mono font-bold text-slate-400">#{idx + 1}</span>
                      <span className="font-semibold text-slate-800">{p.product_name}</span>
                    </td>
                    <td className="px-3 py-2 text-right font-bold text-sky-700">
                      {p.satisfaction_index}
                    </td>
                    <td className="px-3 py-2 text-right font-semibold">{p.avg_rating}★</td>
                    <td className="px-3 py-2 text-right text-rose-600 font-medium">
                      {p.issue_density_per_100}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
