import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Cpu,
  ExternalLink,
  FileText,
  Star,
  X,
} from "lucide-react";
import { useFilters } from "../context/FilterContext";
import { api } from "../lib/api";

export const ReviewDrawer: React.FC = () => {
  const { drilldown, closeDrilldown, filters } = useFilters();
  const [page, setPage] = useState(1);

  const queryParams = {
    page,
    page_size: 12,
    brand: filters.brand,
    category: filters.category,
    platform: filters.platform,
    date_from: filters.date_from,
    date_to: filters.date_to,
    product_id: drilldown.productId || filters.product_id,
    sentiment: drilldown.sentiment || filters.sentiment,
    topic_code: drilldown.topicCode,
    is_issue_only: drilldown.isIssueOnly,
    review_ids: drilldown.reviewIds?.length ? drilldown.reviewIds.join(",") : undefined,
  };

  const { data, isLoading, isError } = useQuery({
    queryKey: ["drilldown-reviews", drilldown, page, filters],
    queryFn: () => api.getReviews(queryParams),
    enabled: drilldown.isOpen,
  });

  if (!drilldown.isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-slate-900/50 backdrop-blur-xs"
      role="dialog"
      aria-label="Supporting Review Evidence Drawer"
    >
      <div className="flex h-full w-full max-w-3xl flex-col bg-white shadow-2xl">
        {/* Drawer Header */}
        <div className="flex items-center justify-between border-b border-slate-200 bg-slate-900 px-6 py-4 text-white">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold tracking-wider text-teal-400 uppercase">
              <FileText className="h-3.5 w-3.5" />
              Traceable Review Evidence Drill-Down
            </div>
            <h2 className="mt-0.5 text-lg font-bold">{drilldown.title}</h2>
            {drilldown.subtitle && <p className="text-xs text-slate-300">{drilldown.subtitle}</p>}
          </div>
          <button
            onClick={closeDrilldown}
            className="rounded-lg p-1.5 text-slate-300 hover:bg-slate-800 hover:text-white"
            aria-label="Close evidence drawer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Drawer Body */}
        <div className="flex-1 overflow-y-auto p-6">
          {isLoading ? (
            <div className="space-y-4">
              {[1, 2, 3, 4].map((n) => (
                <div
                  key={n}
                  className="h-28 animate-pulse rounded-xl border border-slate-200 bg-slate-100 p-4"
                />
              ))}
            </div>
          ) : isError ? (
            <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-center text-rose-700">
              Failed to load supporting review records. Please retry.
            </div>
          ) : !data?.items.length ? (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-10 text-center text-slate-500">
              No matching review records found for the current filter combination.
            </div>
          ) : (
            <div className="space-y-4">
              <div className="flex items-center justify-between text-xs text-slate-500">
                <span>
                  Showing <strong>{data.items.length}</strong> of{" "}
                  <strong>{data.total.toLocaleString()}</strong> traceable review records
                </span>
                <span className="rounded-full bg-amber-50 px-2.5 py-0.5 font-medium text-amber-800 border border-amber-200">
                  Synthetic Corpus Record Traceability
                </span>
              </div>

              {data.items.map((rev) => (
                <div
                  key={rev.review_id}
                  className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs transition hover:border-sky-300"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
                    <div className="flex items-center gap-2">
                      <span className="rounded-md bg-slate-900 px-2 py-0.5 font-mono text-xs font-semibold text-white">
                        {rev.review_id}
                      </span>
                      <span className="text-sm font-semibold text-slate-800">
                        {rev.product_name}
                      </span>
                      <span className="text-xs text-slate-400">({rev.product_id})</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="flex items-center gap-0.5 rounded-md bg-amber-50 px-2 py-0.5 text-xs font-bold text-amber-700 border border-amber-200">
                        <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-500" />
                        {rev.rating}/5
                      </span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                          rev.sentiment_label === "Positive"
                            ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                            : rev.sentiment_label === "Negative"
                              ? "bg-rose-50 text-rose-700 border border-rose-200"
                              : rev.sentiment_label === "Mixed"
                                ? "bg-amber-50 text-amber-700 border border-amber-200"
                                : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {rev.sentiment_label} ({rev.sentiment_score > 0 ? "+" : ""}
                        {rev.sentiment_score.toFixed(2)})
                      </span>
                    </div>
                  </div>

                  <p className="mt-3 text-sm leading-relaxed text-slate-700">{rev.review_text}</p>

                  {rev.topics.length > 0 && (
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {rev.topics.map((t) => (
                        <span
                          key={t.topic_code}
                          className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-medium ${
                            t.is_issue
                              ? "bg-rose-50 text-rose-700 border border-rose-200"
                              : "bg-sky-50 text-sky-700 border border-sky-200"
                          }`}
                        >
                          {t.is_issue && <AlertTriangle className="h-3 w-3" />}
                          {t.topic_name}
                          {t.matched_keywords.length > 0 && (
                            <span className="text-[10px] opacity-75">
                              [{t.matched_keywords.slice(0, 2).join(", ")}]
                            </span>
                          )}
                        </span>
                      ))}
                    </div>
                  )}

                  <div className="mt-3 flex flex-wrap items-center justify-between gap-2 pt-2 text-[11px] text-slate-500 border-t border-slate-50">
                    <div className="flex items-center gap-3">
                      <span>Date: {rev.review_date}</span>
                      <span>Platform: {rev.platform}</span>
                      {rev.verified_purchase && (
                        <span className="inline-flex items-center gap-1 text-emerald-600 font-medium">
                          <CheckCircle2 className="h-3 w-3" /> Verified Buyer
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-1.5 text-slate-400">
                      <Cpu className="h-3 w-3" />
                      <span>
                        Classifier: {rev.sentiment_provider} (
                        {Math.round(rev.sentiment_confidence * 100)}% conf)
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Drawer Footer Pagination */}
        {data && data.total_pages > 1 && (
          <div className="flex items-center justify-between border-t border-slate-200 bg-slate-50 px-6 py-3">
            <span className="text-xs text-slate-600">
              Page <strong>{data.page}</strong> of <strong>{data.total_pages}</strong>
            </span>
            <div className="flex items-center gap-2">
              <button
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
              >
                <ChevronLeft className="h-3.5 w-3.5" /> Previous
              </button>
              <button
                disabled={page >= data.total_pages}
                onClick={() => setPage((p) => p + 1)}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
              >
                Next <ChevronRight className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
