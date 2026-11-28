import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Cpu,
  MessageSquareHeart,
  Star,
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

export const ConsumerSentimentPage: React.FC = () => {
  const { filters, openDrilldown } = useFilters();
  const [tablePage, setTablePage] = useState(1);

  const { data: analytics, isLoading } = useQuery({
    queryKey: ["sentiment-page-analytics", filters],
    queryFn: () => api.getAnalytics(filters),
  });

  const { data: reviewsPage, isLoading: loadingReviews } = useQuery({
    queryKey: ["sentiment-page-reviews", filters, tablePage],
    queryFn: () =>
      api.getReviews({
        ...filters,
        page: tablePage,
        page_size: 15,
      }),
  });

  if (isLoading || !analytics) {
    return (
      <div className="space-y-6">
        <div className="h-80 animate-pulse rounded-xl border border-slate-200 bg-white" />
        <div className="h-80 animate-pulse rounded-xl border border-slate-200 bg-white" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Consumer Sentiment Engine & Classifier Diagnostics
          </h1>
          <p className="text-sm text-slate-500">
            Multi-class sentiment distribution (Positive, Negative, Neutral, Mixed), platform
            comparison, and rating-vs-text polarity discrepancy detection.
          </p>
        </div>
        <div className="flex items-center gap-2 rounded-xl border border-sky-200 bg-sky-50 px-3.5 py-2 text-xs text-sky-900">
          <Cpu className="h-4 w-4 text-sky-600" />
          <span>
            Active Classifier: <strong>heuristic_baseline_v1</strong> (Explainable Lexicon +
            Negation Rule Engine)
          </span>
        </div>
      </div>

      {/* Row 1: Sentiment Over Time % & Platform Comparison */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Sentiment Percentage Trajectory Over Time */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-bold text-slate-900">
            Positive vs. Negative Sentiment Rate Over Time
          </h2>
          <p className="text-xs text-slate-500">
            Monthly share of Positive (%) and Negative (%) consumer reviews
          </p>
          <div className="mt-4 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={analytics.sentiment_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 12 }} />
                <YAxis domain={[0, 100]} unit="%" tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="positive_pct"
                  name="Positive Share %"
                  stroke="#0d9488"
                  strokeWidth={2.5}
                />
                <Line
                  type="monotone"
                  dataKey="negative_pct"
                  name="Negative Share %"
                  stroke="#e11d48"
                  strokeWidth={2.5}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Platform Sentiment Comparison */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-bold text-slate-900">
            Sentiment by Marketplace & Retail Channel
          </h2>
          <p className="text-xs text-slate-500">
            Comparison across Direct Webstore, Amazon, Nykaa, Flipkart, and QuickCommerce
          </p>
          <div className="mt-4 h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.sentiment_by_platform}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="platform" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="Positive" stackId="a" fill="#0d9488" />
                <Bar dataKey="Mixed" stackId="a" fill="#d97706" />
                <Bar dataKey="Neutral" stackId="a" fill="#64748b" />
                <Bar dataKey="Negative" stackId="a" fill="#e11d48" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Row 2: Rating vs Sentiment Matrix & Category Breakdown */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Rating vs Sentiment Alignment Chart */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-bold text-slate-900">
            Star Rating vs. Text Sentiment Alignment
          </h2>
          <p className="text-xs text-slate-500">
            Identifies mixed feedback and 4-star reviews containing hidden packaging or delivery
            complaints
          </p>
          <div className="mt-4 h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics.rating_vs_sentiment}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="rating" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="Positive" fill="#0d9488" />
                <Bar dataKey="Mixed" fill="#d97706" />
                <Bar dataKey="Neutral" fill="#64748b" />
                <Bar dataKey="Negative" fill="#e11d48" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Rating vs Text Polarity Discrepancy Detector */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-900">
                Rating vs. Sentiment Discrepancy Detector
              </h2>
              <p className="text-xs text-slate-500">
                High-star ratings (4-5★) where NLP detected negative defect complaints in the text
              </p>
            </div>
            <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-bold text-amber-800">
              {analytics.sample_discrepancy_reviews.length} Sample Discrepancies
            </span>
          </div>

          <div className="mt-3 max-h-64 space-y-2.5 overflow-y-auto pr-1">
            {analytics.sample_discrepancy_reviews.length === 0 ? (
              <p className="py-8 text-center text-xs text-slate-400">
                No rating-sentiment discrepancies in current filter view.
              </p>
            ) : (
              analytics.sample_discrepancy_reviews.map((d) => (
                <div
                  key={d.review_id}
                  className="rounded-lg border border-amber-200 bg-amber-50/40 p-3 text-xs"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-bold text-slate-800">
                      {d.review_id} • {d.product_name}
                    </span>
                    <div className="flex items-center gap-1.5">
                      <span className="rounded bg-amber-100 px-1.5 py-0.5 font-bold text-amber-800">
                        {d.rating}★ Rated
                      </span>
                      <span className="rounded bg-rose-100 px-1.5 py-0.5 font-bold text-rose-700">
                        Text: {d.sentiment_label} ({d.sentiment_score})
                      </span>
                    </div>
                  </div>
                  <p className="mt-1.5 text-slate-700">{d.review_text}</p>
                  <p className="mt-1 text-[11px] text-slate-500">
                    <strong>Classifier Explanation:</strong> {d.reasoning}
                  </p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      {/* Full Paginated Review Breakdown Table */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Classified Review Breakdown & Provenance Table
            </h2>
            <p className="text-xs text-slate-500">
              Every record stores its sentiment label, polarity score, confidence, and explicit
              model/provider attribution
            </p>
          </div>
          {reviewsPage && (
            <span className="text-xs text-slate-500">
              Total Matching Records: <strong>{reviewsPage.total.toLocaleString()}</strong>
            </span>
          )}
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold text-slate-600 uppercase">
                <th className="px-3 py-2.5">Review ID</th>
                <th className="px-3 py-2.5">Product</th>
                <th className="px-3 py-2.5">Rating</th>
                <th className="px-3 py-2.5">Sentiment</th>
                <th className="px-3 py-2.5">Review Excerpt</th>
                <th className="px-3 py-2.5">Platform & Date</th>
                <th className="px-3 py-2.5">Provider / Confidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loadingReviews ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    Loading classified review records...
                  </td>
                </tr>
              ) : (
                reviewsPage?.items.map((r) => (
                  <tr key={r.review_id} className="hover:bg-slate-50">
                    <td className="px-3 py-2.5 font-mono font-semibold text-slate-900">
                      <button
                        onClick={() =>
                          openDrilldown({
                            title: `Review Record ${r.review_id}`,
                            reviewIds: [r.review_id],
                          })
                        }
                        className="text-sky-600 hover:underline"
                      >
                        {r.review_id}
                      </button>
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="font-medium text-slate-800">{r.product_name}</div>
                      <div className="text-[10px] text-slate-400">{r.brand}</div>
                    </td>
                    <td className="px-3 py-2.5 font-bold text-amber-600">{r.rating} ★</td>
                    <td className="px-3 py-2.5">
                      <span
                        className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                          r.sentiment_label === "Positive"
                            ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
                            : r.sentiment_label === "Negative"
                              ? "bg-rose-50 text-rose-700 border border-rose-200"
                              : r.sentiment_label === "Mixed"
                                ? "bg-amber-50 text-amber-700 border border-amber-200"
                                : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {r.sentiment_label} ({r.sentiment_score.toFixed(2)})
                      </span>
                    </td>
                    <td className="max-w-md px-3 py-2.5 text-slate-600">
                      <p className="line-clamp-2">{r.review_text}</p>
                    </td>
                    <td className="px-3 py-2.5 text-slate-500">
                      <div>{r.platform}</div>
                      <div className="text-[10px]">{r.review_date}</div>
                    </td>
                    <td className="px-3 py-2.5 text-[11px] text-slate-500">
                      <div className="font-mono text-slate-700">{r.sentiment_provider}</div>
                      <div>Conf: {Math.round(r.sentiment_confidence * 100)}%</div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination Controls */}
        {reviewsPage && reviewsPage.total_pages > 1 && (
          <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
            <span className="text-xs text-slate-500">
              Page <strong>{reviewsPage.page}</strong> of <strong>{reviewsPage.total_pages}</strong>
            </span>
            <div className="flex items-center gap-2">
              <button
                disabled={tablePage <= 1}
                onClick={() => setTablePage((p) => Math.max(1, p - 1))}
                className="inline-flex items-center gap-1 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
              >
                <ChevronLeft className="h-3.5 w-3.5" /> Prev
              </button>
              <button
                disabled={tablePage >= reviewsPage.total_pages}
                onClick={() => setTablePage((p) => p + 1)}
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
