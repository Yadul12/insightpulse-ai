import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, ArrowLeftRight, Layers, Package, Sparkles, Star } from "lucide-react";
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

export const ProductIntelligencePage: React.FC = () => {
  const { filters, openDrilldown } = useFilters();
  const [selectedSkuA, setSelectedSkuA] = useState<string>("PRD-SKIN-001");
  const [selectedSkuB, setSelectedSkuB] = useState<string>("PRD-SKIN-002");
  const [detailSku, setDetailSku] = useState<string>("PRD-SKIN-001");

  const { data: productsData, isLoading } = useQuery({
    queryKey: ["products-list", filters.brand, filters.category],
    queryFn: () =>
      api.getProducts({
        brand: filters.brand,
        category: filters.category,
      }),
  });

  const { data: productDetail } = useQuery({
    queryKey: ["product-detail", detailSku],
    queryFn: () => api.getProductDetail(detailSku),
    enabled: Boolean(detailSku),
  });

  if (isLoading || !productsData) {
    return (
      <div className="space-y-6">
        <div className="h-40 animate-pulse rounded-xl border border-slate-200 bg-white" />
        <div className="h-96 animate-pulse rounded-xl border border-slate-200 bg-white" />
      </div>
    );
  }

  const products = productsData.items;
  const prodA = products.find((p) => p.product_id === selectedSkuA) || products[0];
  const prodB = products.find((p) => p.product_id === selectedSkuB) || products[1] || products[0];

  // Combine rating trends for Product A vs Product B
  const periodMap: Record<string, any> = {};
  prodA?.rating_trend?.forEach((pt: any) => {
    periodMap[pt.period] = {
      period: pt.period,
      [prodA.product_name]: pt.avg_rating,
    };
  });
  prodB?.rating_trend?.forEach((pt: any) => {
    periodMap[pt.period] = {
      ...(periodMap[pt.period] || { period: pt.period }),
      [prodB.product_name]: pt.avg_rating,
    };
  });
  const combinedRatingTrend = Object.values(periodMap).sort((a: any, b: any) =>
    a.period.localeCompare(b.period),
  );

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Product Intelligence & Head-to-Head SKU Comparison
        </h1>
        <p className="text-sm text-slate-500">
          Compare product rating trajectories, sentiment distribution, packaging configurations, and
          defect drivers across SKUs.
        </p>
      </div>

      {/* Head-to-Head Product Comparison Studio */}
      {prodA && prodB && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
            <div className="flex items-center gap-2">
              <ArrowLeftRight className="h-5 w-5 text-sky-600" />
              <h2 className="text-base font-bold text-slate-900">
                Head-to-Head Product Comparison Studio
              </h2>
            </div>
            <div className="flex flex-wrap items-center gap-3">
              <div>
                <label className="mr-1.5 text-xs font-semibold text-slate-500">Product A:</label>
                <select
                  aria-label="Select Product A"
                  value={prodA.product_id}
                  onChange={(e) => setSelectedSkuA(e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800"
                >
                  {products.map((p) => (
                    <option key={p.product_id} value={p.product_id}>
                      {p.product_name} ({p.product_id})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mr-1.5 text-xs font-semibold text-slate-500">Product B:</label>
                <select
                  aria-label="Select Product B"
                  value={prodB.product_id}
                  onChange={(e) => setSelectedSkuB(e.target.value)}
                  className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800"
                >
                  {products.map((p) => (
                    <option key={p.product_id} value={p.product_id}>
                      {p.product_name} ({p.product_id})
                    </option>
                  ))}
                </select>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {[prodA, prodB].map((prod, idx) => (
              <div
                key={`${prod.product_id}-${idx}`}
                className="rounded-xl border border-slate-200 bg-slate-50/60 p-4"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="rounded bg-slate-900 px-2 py-0.5 font-mono text-[11px] font-semibold text-white">
                      {prod.product_id}
                    </span>
                    <h3 className="mt-1.5 text-base font-bold text-slate-900">
                      {prod.product_name}
                    </h3>
                    <p className="text-xs text-slate-500">
                      {prod.brand} • {prod.category} ({prod.sub_category})
                    </p>
                  </div>
                  <div className="text-right">
                    <div className="flex items-center gap-1 text-lg font-bold text-slate-900">
                      <Star className="h-4 w-4 fill-amber-400 text-amber-500" />
                      {prod.avg_rating.toFixed(2)}
                    </div>
                    <span className="text-[11px] text-slate-500">
                      {prod.total_reviews.toLocaleString()} reviews
                    </span>
                  </div>
                </div>

                <div className="mt-3 grid grid-cols-3 gap-2 text-center text-xs">
                  <div className="rounded-lg bg-white p-2 border border-slate-200">
                    <div className="text-slate-400 text-[10px]">Positive Share</div>
                    <div className="font-bold text-teal-700 text-sm">{prod.positive_pct}%</div>
                  </div>
                  <div className="rounded-lg bg-white p-2 border border-slate-200">
                    <div className="text-slate-400 text-[10px]">Negative Share</div>
                    <div className="font-bold text-rose-600 text-sm">{prod.negative_pct}%</div>
                  </div>
                  <div className="rounded-lg bg-white p-2 border border-slate-200">
                    <div className="text-slate-400 text-[10px]">Packaging</div>
                    <div className="font-semibold text-slate-800 text-[11px] truncate">
                      {prod.packaging_type}
                    </div>
                  </div>
                </div>

                <div className="mt-3">
                  <div className="text-[11px] font-semibold text-slate-600 uppercase">
                    Top Product-Level Complaints:
                  </div>
                  <div className="mt-1.5 flex flex-wrap gap-1.5">
                    {prod.top_complaints.map((c: any) => (
                      <span
                        key={c.topic_name}
                        className="inline-flex items-center gap-1 rounded-md border border-rose-200 bg-rose-50 px-2 py-0.5 text-xs font-medium text-rose-700"
                      >
                        <AlertTriangle className="h-3 w-3" />
                        {c.topic_name}: {c.issue_count} ({c.share_pct}%)
                      </span>
                    ))}
                  </div>
                </div>

                <div className="mt-3 flex items-center justify-between border-t border-slate-200/80 pt-2.5 text-xs">
                  <span className="text-slate-500 truncate max-w-[260px]">
                    Actives: {prod.key_ingredients}
                  </span>
                  <button
                    onClick={() =>
                      openDrilldown({
                        title: `${prod.product_name} Reviews`,
                        subtitle: `Direct evidence records for ${prod.product_id}`,
                        productId: prod.product_id,
                      })
                    }
                    className="font-semibold text-sky-600 hover:text-sky-800"
                  >
                    Inspect Reviews →
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Head-to-Head Rating Trajectory Chart */}
          <div className="mt-6">
            <h3 className="mb-2 text-xs font-bold tracking-wider text-slate-600 uppercase">
              Comparative Star Rating Trajectory Over Time
            </h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={combinedRatingTrend}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="period" tick={{ fontSize: 12 }} />
                  <YAxis domain={[1, 5]} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Legend />
                  <Line
                    type="monotone"
                    dataKey={prodA.product_name}
                    stroke="#0284c7"
                    strokeWidth={2.5}
                    dot={{ r: 4 }}
                  />
                  <Line
                    type="monotone"
                    dataKey={prodB.product_name}
                    stroke="#0d9488"
                    strokeWidth={2.5}
                    dot={{ r: 4 }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* Portfolio-Wide Sentiment Distribution by Product Chart */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <h2 className="text-base font-bold text-slate-900">
          Sentiment Share Distribution Across All Products
        </h2>
        <p className="text-xs text-slate-500">
          Positive vs. Negative percentage share across every monitored SKU
        </p>
        <div className="mt-4 h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart
              data={products}
              layout="vertical"
              margin={{ top: 5, right: 25, left: 140, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis type="number" domain={[0, 100]} unit="%" tick={{ fontSize: 11 }} />
              <YAxis type="category" dataKey="product_name" width={135} tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="positive_pct" name="Positive %" fill="#0d9488" radius={[0, 4, 4, 0]} />
              <Bar dataKey="negative_pct" name="Negative %" fill="#e11d48" radius={[0, 4, 4, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Deep-Dive Product Inspector */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              Deep-Dive SKU Complaint & Topic Breakdown
            </h2>
            <p className="text-xs text-slate-500">
              Select any product to inspect its topic-level defect frequency and traceable review
              IDs
            </p>
          </div>
          <select
            aria-label="Select SKU for Deep Dive"
            value={detailSku}
            onChange={(e) => setDetailSku(e.target.value)}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800"
          >
            {products.map((p) => (
              <option key={p.product_id} value={p.product_id}>
                {p.product_name} ({p.product_id})
              </option>
            ))}
          </select>
        </div>

        {productDetail && (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            {productDetail.topic_breakdown.map((tb: any) => (
              <div
                key={tb.topic_code}
                className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/50 p-4"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-bold text-slate-900">{tb.topic_name}</span>
                    <span className="rounded-full bg-rose-100 px-2 py-0.5 text-xs font-bold text-rose-700">
                      {tb.issue_count} issues
                    </span>
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Total mentions: <strong>{tb.total_mentions}</strong> • Positive mentions:{" "}
                    <strong className="text-teal-700">{tb.positive_count}</strong>
                  </p>
                </div>
                <div className="mt-3 flex items-center justify-between border-t border-slate-200/80 pt-2.5 text-xs">
                  <span className="font-mono text-[11px] text-slate-500">
                    e.g. {tb.sample_review_ids.slice(0, 2).join(", ")}
                  </span>
                  <button
                    onClick={() =>
                      openDrilldown({
                        title: `${productDetail.product.product_name} — ${tb.topic_name}`,
                        productId: productDetail.product.product_id,
                        topicCode: tb.topic_code,
                      })
                    }
                    className="font-semibold text-sky-600 hover:text-sky-800"
                  >
                    Drill Down →
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
