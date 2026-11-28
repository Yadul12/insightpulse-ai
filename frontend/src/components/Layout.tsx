import React, { useState } from "react";
import { NavLink, Outlet } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  BarChart3,
  Bot,
  Database,
  FileBarChart,
  Filter,
  FlaskConical,
  Layers,
  Menu,
  MessageSquareHeart,
  RotateCcw,
  Search,
  ShieldAlert,
  Sparkles,
  X,
} from "lucide-react";
import { useFilters } from "../context/FilterContext";
import { api } from "../lib/api";
import { ReviewDrawer } from "./ReviewDrawer";

const NAV_ITEMS = [
  { to: "/", label: "Executive Overview", icon: BarChart3, end: true },
  { to: "/products", label: "Product Intelligence", icon: Layers },
  { to: "/sentiment", label: "Consumer Sentiment", icon: MessageSquareHeart },
  { to: "/topics", label: "Topic & Issue Explorer", icon: Activity },
  { to: "/copilot", label: "RAG Intelligence Copilot", icon: Bot },
  { to: "/data", label: "Data Ingestion Engine", icon: Database },
  { to: "/reports", label: "Insights & Reports", icon: FileBarChart },
  { to: "/evaluations", label: "LLM Evaluation Lab", icon: FlaskConical },
];

export const Layout: React.FC = () => {
  const { filters, updateFilter, resetFilters, openDrilldown } = useFilters();
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: api.getHealth,
  });

  const { data: meta } = useQuery({
    queryKey: ["filter-metadata"],
    queryFn: api.getFilterMetadata,
  });

  const hasActiveFilters =
    filters.brand !== "All" ||
    filters.product_id !== "All" ||
    filters.category !== "All" ||
    filters.platform !== "All" ||
    filters.sentiment !== "All" ||
    filters.rating !== null ||
    Boolean(filters.date_from) ||
    Boolean(filters.date_to) ||
    Boolean(filters.search);

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      {/* Deep Navy Enterprise Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-slate-900 text-slate-100 transition-transform lg:static lg:translate-x-0 ${
          mobileNavOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        {/* Brand Header */}
        <div className="flex items-center justify-between border-b border-slate-800 px-5 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-sky-500 to-teal-500 text-white shadow-md">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <span className="text-base font-bold tracking-tight text-white">InsightPulse</span>
                <span className="rounded bg-teal-500/20 px-1.5 py-0.5 text-[10px] font-bold text-teal-300 border border-teal-500/30">
                  AI
                </span>
              </div>
              <p className="text-[11px] text-slate-400">Voice of Consumer Platform</p>
            </div>
          </div>
          <button
            onClick={() => setMobileNavOpen(false)}
            className="rounded-lg p-1 text-slate-400 hover:text-white lg:hidden"
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 space-y-1 px-3 py-4" aria-label="Main Navigation">
          <div className="px-3 pb-2 text-[10px] font-semibold tracking-wider text-slate-400 uppercase">
            Analytics & Intelligence
          </div>
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setMobileNavOpen(false)}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                    isActive
                      ? "bg-gradient-to-r from-sky-600 to-teal-600 text-white shadow-sm"
                      : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                  }`
                }
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        {/* System Status & Portfolio Disclosure Card */}
        <div className="border-t border-slate-800 p-4">
          <div className="rounded-xl bg-slate-800/90 p-3 text-xs">
            <div className="flex items-center justify-between">
              <span className="font-semibold text-teal-300">
                {health?.is_demo_mode !== false ? "DEMO MODE ACTIVE" : "LIVE LLM MODE"}
              </span>
              <span className="flex h-2 w-2 rounded-full bg-emerald-400" />
            </div>
            <p className="mt-1.5 text-[11px] leading-relaxed text-slate-300">
              Corpus: <strong>{(health?.total_reviews_indexed ?? 10250).toLocaleString()}</strong>{" "}
              synthetic reviews indexed ({health?.database_dialect ?? "postgresql"} + pgvector).
            </p>
            <p className="mt-1 text-[10px] text-slate-400">
              Independent conceptual portfolio project. No affiliation with any real brand.
            </p>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Disclosure & Global Search Header */}
        <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur-xs">
          {/* Synthetic Data & Demo Mode Disclosure Banner */}
          <div className="flex flex-wrap items-center justify-between gap-2 bg-slate-900 px-4 py-1.5 text-xs text-slate-200 sm:px-6">
            <div className="flex items-center gap-2">
              <ShieldAlert className="h-3.5 w-3.5 text-amber-400 shrink-0" />
              <span>
                <strong>Portfolio Demonstration Mode:</strong> Using deterministic synthetic
                consumer data (Seed #{health?.synthetic_seed ?? 42}) & explainable grounded AI
                synthesis.
              </span>
            </div>
            <button
              onClick={() =>
                openDrilldown({
                  title: "Complete Review Corpus Explorer",
                  subtitle: "Direct traceability into all indexed consumer review records",
                })
              }
              className="text-teal-300 underline hover:text-teal-200 font-medium"
            >
              Inspect Raw Review Records →
            </button>
          </div>

          {/* Global Search & Filter Bar */}
          <div className="px-4 py-3 sm:px-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2">
                <button
                  onClick={() => setMobileNavOpen(true)}
                  className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
                  aria-label="Open menu"
                >
                  <Menu className="h-5 w-5" />
                </button>
                <div className="relative w-64 sm:w-80">
                  <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
                  <input
                    type="text"
                    value={filters.search}
                    onChange={(e) => updateFilter("search", e.target.value)}
                    placeholder="Search reviews, SKU IDs, keywords..."
                    aria-label="Global review search"
                    className="w-full rounded-lg border border-slate-200 bg-slate-50 py-1.5 pr-3 pl-9 text-sm text-slate-800 placeholder:text-slate-400 focus:border-sky-500 focus:bg-white focus:outline-none"
                  />
                </div>
              </div>

              {/* Filter Controls */}
              <div className="flex flex-wrap items-center gap-2">
                <div className="flex items-center gap-1 text-xs font-semibold text-slate-500 mr-1">
                  <Filter className="h-3.5 w-3.5 text-sky-600" />
                  <span>Filters:</span>
                </div>

                {/* Brand Filter */}
                <select
                  aria-label="Filter by Brand"
                  value={filters.brand}
                  onChange={(e) => updateFilter("brand", e.target.value)}
                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-sky-500 focus:outline-none"
                >
                  <option value="All">All Brands</option>
                  {meta?.brands?.map((b: string) => (
                    <option key={b} value={b}>
                      {b}
                    </option>
                  ))}
                </select>

                {/* Category Filter */}
                <select
                  aria-label="Filter by Category"
                  value={filters.category}
                  onChange={(e) => updateFilter("category", e.target.value)}
                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-sky-500 focus:outline-none"
                >
                  <option value="All">All Categories</option>
                  {meta?.categories?.map((c: string) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>

                {/* Product Filter */}
                <select
                  aria-label="Filter by Product"
                  value={filters.product_id}
                  onChange={(e) => updateFilter("product_id", e.target.value)}
                  className="max-w-[190px] truncate rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-sky-500 focus:outline-none"
                >
                  <option value="All">All Products (12 SKUs)</option>
                  {meta?.products?.map((p: any) => (
                    <option key={p.product_id} value={p.product_id}>
                      {p.product_name}
                    </option>
                  ))}
                </select>

                {/* Platform Filter */}
                <select
                  aria-label="Filter by Platform"
                  value={filters.platform}
                  onChange={(e) => updateFilter("platform", e.target.value)}
                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-sky-500 focus:outline-none"
                >
                  <option value="All">All Platforms</option>
                  {meta?.platforms?.map((pl: string) => (
                    <option key={pl} value={pl}>
                      {pl}
                    </option>
                  ))}
                </select>

                {/* Sentiment Filter */}
                <select
                  aria-label="Filter by Sentiment"
                  value={filters.sentiment}
                  onChange={(e) => updateFilter("sentiment", e.target.value)}
                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-sky-500 focus:outline-none"
                >
                  <option value="All">All Sentiments</option>
                  <option value="Positive">Positive</option>
                  <option value="Negative">Negative</option>
                  <option value="Mixed">Mixed</option>
                  <option value="Neutral">Neutral</option>
                </select>

                {/* Rating Filter */}
                <select
                  aria-label="Filter by Star Rating"
                  value={filters.rating ?? ""}
                  onChange={(e) =>
                    updateFilter("rating", e.target.value ? Number(e.target.value) : null)
                  }
                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 focus:border-sky-500 focus:outline-none"
                >
                  <option value="">All Ratings</option>
                  {[5, 4, 3, 2, 1].map((r) => (
                    <option key={r} value={r}>
                      {r} Stars
                    </option>
                  ))}
                </select>

                {/* Date Range Inputs */}
                <input
                  type="date"
                  aria-label="Filter start date"
                  value={filters.date_from || ""}
                  onChange={(e) => updateFilter("date_from", e.target.value)}
                  className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs text-slate-700"
                />
                <input
                  type="date"
                  aria-label="Filter end date"
                  value={filters.date_to || ""}
                  onChange={(e) => updateFilter("date_to", e.target.value)}
                  className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs text-slate-700"
                />

                {hasActiveFilters && (
                  <button
                    onClick={resetFilters}
                    className="inline-flex items-center gap-1 rounded-lg bg-slate-100 px-2.5 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-200"
                  >
                    <RotateCcw className="h-3 w-3" /> Reset
                  </button>
                )}
              </div>
            </div>
          </div>
        </header>

        {/* Page View Outlet */}
        <main className="flex-1 p-4 sm:p-6">
          <Outlet />
        </main>
      </div>

      {/* Traceable Review Evidence Drill-down Drawer */}
      <ReviewDrawer />
    </div>
  );
};
