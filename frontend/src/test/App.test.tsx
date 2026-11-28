import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "../App";

const mockHealth = {
  status: "healthy",
  app_name: "InsightPulse AI",
  version: "1.0.0",
  database_dialect: "postgresql",
  pgvector_enabled: true,
  total_reviews_indexed: 10250,
  ai_provider_mode: "demo",
  is_demo_mode: true,
  synthetic_seed: 42,
};

const mockMetadata = {
  brands: ["LuminaGlow Botanicals (Synthetic)", "HydraPure DermLabs (Synthetic)"],
  products: [
    {
      product_id: "PRD-SKIN-001",
      product_name: "LuminaGlow 15% Vitamin C Face Serum",
      brand: "LuminaGlow Botanicals (Synthetic)",
      category: "Skincare",
    },
  ],
  categories: ["Skincare", "Hair Care"],
  platforms: ["Direct Brand Webstore", "Amazon Marketplace"],
  sentiments: ["Positive", "Negative", "Neutral", "Mixed"],
  ratings: [5, 4, 3, 2, 1],
  topics: [],
};

const mockAnalytics = {
  overview: {
    total_reviews: 10250,
    average_rating: 3.42,
    positive_pct: 44.5,
    negative_pct: 38.2,
    neutral_pct: 7.1,
    mixed_pct: 10.2,
    identified_issues_count: 4820,
    emerging_complaints_count: 4,
    verified_purchase_pct: 88.1,
    discrepancy_count: 12,
  },
  sentiment_distribution: [
    { name: "Positive", count: 4561, percentage: 44.5 },
    { name: "Negative", count: 3915, percentage: 38.2 },
  ],
  rating_distribution: [
    { rating: "5 Stars", stars: 5, count: 3100, percentage: 30.2 },
    { rating: "1 Stars", stars: 1, count: 2100, percentage: 20.5 },
  ],
  sentiment_trends: [
    {
      period: "2026-11",
      Positive: 800,
      Negative: 620,
      Neutral: 90,
      Mixed: 140,
      total: 1650,
      avg_rating: 3.45,
      positive_pct: 48.5,
      negative_pct: 37.5,
    },
  ],
  sentiment_by_product: [
    {
      product_id: "PRD-SKIN-001",
      product_name: "LuminaGlow 15% Vitamin C Face Serum",
      brand: "LuminaGlow Botanicals (Synthetic)",
      category: "Skincare",
      Positive: 410,
      Negative: 340,
      Neutral: 40,
      Mixed: 60,
      total: 850,
      avg_rating: 3.31,
      positive_pct: 48.2,
      negative_pct: 40.0,
      issue_count: 390,
    },
  ],
  sentiment_by_category: [],
  sentiment_by_platform: [],
  rating_vs_sentiment: [],
  sample_discrepancy_reviews: [],
};

const mockInsights = {
  insights: [
    {
      insight_code: "INS-001-PACKAGIN",
      title: "Pump Dispenser Failure & Cap Breakage Spike on Serum & Lotion SKUs",
      business_issue: "Verified customer reviews report issues with Packaging Quality.",
      insight_type: "emerging_complaint",
      severity: "critical",
      evidence_summary: "Supporting reviews average 1.95/5.0 stars.",
      supporting_review_count: 940,
      impact_assessment: "Observed correlation with lower star ratings.",
      affected_products: [
        {
          product_id: "PRD-SKIN-001",
          product_name: "LuminaGlow 15% Vitamin C Face Serum",
          brand: "LuminaGlow Botanicals (Synthetic)",
          count: 310,
        },
      ],
      affected_category: "Skincare",
      topic_code: "packaging_quality",
      trend_delta_pct: 24.5,
      suggested_action: "Replace spring-actuator pump assembly.",
      supporting_review_ids: ["REV-00012", "REV-00045"],
      is_synthetic_data: true,
      generated_at: "2026-11-28T12:00:00Z",
    },
  ],
  product_satisfaction_ranking: [],
  competitor_comparisons: [],
};

const mockImports = {
  imports: [
    {
      batch_id: "IMP-SEED-42-10K",
      filename: "synthetic_voc_corpus_seed_42.csv",
      source_type: "synthetic_seed",
      status: "completed",
      total_records: 10250,
      valid_records: 10250,
      duplicate_records: 0,
      rejected_records: 0,
      has_rejected_csv: false,
      started_at: "2026-11-28T12:00:00Z",
    },
  ],
};

describe("InsightPulse AI Frontend Suite", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    global.fetch = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      let body: any = {};
      if (url.includes("/api/v1/health")) body = mockHealth;
      else if (url.includes("/api/v1/filters/metadata")) body = mockMetadata;
      else if (url.includes("/api/v1/reviews/analytics")) body = mockAnalytics;
      else if (url.includes("/api/v1/insights")) body = mockInsights;
      else if (url.includes("/api/v1/reviews/imports")) body = mockImports;
      return {
        ok: true,
        status: 200,
        json: async () => body,
      } as Response;
    });
  });

  it("renders Executive Command Center KPIs, navigation sidebar, and Demo Mode disclosure banner", async () => {
    render(<App />);

    expect(screen.getByText(/Portfolio Demonstration Mode:/i)).toBeInTheDocument();
    expect(screen.getByText("Executive Overview")).toBeInTheDocument();
    expect(screen.getByText("RAG Intelligence Copilot")).toBeInTheDocument();
    expect(screen.getByText("LLM Evaluation Lab")).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Voice of Consumer Executive Command Center")).toBeInTheDocument();
    });

    expect(screen.getByText("44.5%")).toBeInTheDocument();
    expect(screen.getByText("38.2%")).toBeInTheDocument();
    expect(screen.getByText(/Pump Dispenser Failure & Cap Breakage Spike/i)).toBeInTheDocument();
  });

  it("navigates to Data Ingestion Engine and renders schema column mapper and history", async () => {
    render(<App />);
    const dataNav = screen.getByRole("link", { name: /Data Ingestion Engine/i });
    fireEvent.click(dataNav);

    await waitFor(() => {
      expect(
        screen.getByText(/Data Ingestion Engine & Schema Validation Studio/i),
      ).toBeInTheDocument();
    });

    expect(screen.getByText("2. Schema Column Mapping")).toBeInTheDocument();
    await waitFor(() => {
      expect(screen.getByText("IMP-SEED-42-10K")).toBeInTheDocument();
    });
  });
});
