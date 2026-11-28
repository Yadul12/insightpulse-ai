import { z } from "zod";

export const GlobalFiltersSchema = z.object({
  date_from: z.string().optional(),
  date_to: z.string().optional(),
  brand: z.string().default("All"),
  product_id: z.string().default("All"),
  category: z.string().default("All"),
  platform: z.string().default("All"),
  sentiment: z.string().default("All"),
  rating: z.number().int().min(1).max(5).nullable().default(null),
  search: z.string().default(""),
});

export type GlobalFilters = z.infer<typeof GlobalFiltersSchema>;

export interface TopicTag {
  topic_code: string;
  topic_name: string;
  category_group: string;
  is_issue: boolean;
  matched_keywords: string[];
  extracted_phrase: string;
  relevance_score: number;
  topic_sentiment: string;
}

export interface ReviewRecord {
  review_id: string;
  product_id: string;
  product_name: string;
  brand: string;
  rating: number;
  review_text: string;
  review_date: string;
  platform: string;
  verified_purchase: boolean;
  helpful_votes: number;
  category: string;
  language: string;
  is_synthetic: boolean;
  sentiment_label: "Positive" | "Negative" | "Neutral" | "Mixed";
  sentiment_score: number;
  sentiment_confidence: number;
  sentiment_provider: string;
  sentiment_model: string;
  rating_discrepancy: boolean;
  topics: TopicTag[];
}

export interface PaginatedReviewsResponse {
  items: ReviewRecord[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface AnalyticsOverview {
  total_reviews: number;
  average_rating: number;
  positive_pct: number;
  negative_pct: number;
  neutral_pct: number;
  mixed_pct: number;
  identified_issues_count: number;
  emerging_complaints_count: number;
  verified_purchase_pct: number;
  discrepancy_count: number;
}

export interface AnalyticsResponse {
  overview: AnalyticsOverview;
  sentiment_distribution: Array<{ name: string; count: number; percentage: number }>;
  rating_distribution: Array<{ rating: string; stars: number; count: number; percentage: number }>;
  sentiment_trends: Array<{
    period: string;
    Positive: number;
    Negative: number;
    Neutral: number;
    Mixed: number;
    total: number;
    avg_rating: number;
    positive_pct: number;
    negative_pct: number;
  }>;
  sentiment_by_product: Array<{
    product_id: string;
    product_name: string;
    brand: string;
    category: string;
    Positive: number;
    Negative: number;
    Neutral: number;
    Mixed: number;
    total: number;
    avg_rating: number;
    positive_pct: number;
    negative_pct: number;
    issue_count: number;
  }>;
  sentiment_by_category: Array<{
    category: string;
    Positive: number;
    Negative: number;
    Neutral: number;
    Mixed: number;
    total: number;
    avg_rating: number;
    positive_pct: number;
    negative_pct: number;
  }>;
  sentiment_by_platform: Array<{
    platform: string;
    Positive: number;
    Negative: number;
    Neutral: number;
    Mixed: number;
    total: number;
    avg_rating: number;
    positive_pct: number;
    negative_pct: number;
  }>;
  rating_vs_sentiment: Array<{
    rating: string;
    stars: number;
    Positive: number;
    Negative: number;
    Neutral: number;
    Mixed: number;
  }>;
  sample_discrepancy_reviews: Array<{
    review_id: string;
    product_name: string;
    rating: number;
    sentiment_label: string;
    sentiment_score: number;
    reasoning: string;
    review_text: string;
    review_date: string;
  }>;
}

export interface TopicAnalyticsItem {
  topic_code: string;
  topic_name: string;
  category_group: string;
  description: string;
  aliases: string[];
  issue_keywords: string[];
  is_active: boolean;
  total_mentions: number;
  issue_count: number;
  positive_count: number;
  neutral_count: number;
  issue_rate_pct: number;
  top_keywords: Array<{ keyword: string; count: number }>;
  trend_series: Array<{ period: string; mentions: number; issues: number }>;
  product_comparison: Array<{
    product_id: string;
    product_name: string;
    mentions: number;
    issues: number;
  }>;
  sample_review_ids: string[];
}

export interface BusinessInsightCard {
  insight_code: string;
  title: string;
  business_issue: string;
  insight_type: string;
  severity: "critical" | "high" | "medium" | "low";
  evidence_summary: string;
  supporting_review_count: number;
  impact_assessment: string;
  affected_products: Array<{
    product_id: string;
    product_name: string;
    brand: string;
    count: number;
  }>;
  affected_category: string;
  topic_code: string;
  trend_delta_pct: number;
  suggested_action: string;
  supporting_review_ids: string[];
  is_synthetic_data: boolean;
  generated_at: string;
}

export interface CitedReviewEvidence {
  review_id: string;
  product_id: string;
  product_name: string;
  brand: string;
  rating: number;
  review_date: string;
  platform: string;
  sentiment_label: string;
  review_text: string;
  semantic_score: number;
  lexical_score: number;
  hybrid_score: number;
  matched_topics: string[];
}

export interface CopilotStructuredAnswer {
  session_id: string;
  query: string;
  executive_summary: string;
  key_findings: string[];
  observed_facts: string[];
  suggested_actions: string[];
  supporting_evidence: CitedReviewEvidence[];
  relevant_review_ids: string[];
  applied_filters: Record<string, any>;
  confidence_level: string;
  evidence_strength_score: number;
  insufficient_evidence: boolean;
  insufficient_evidence_reason: string | null;
  provider_used: string;
  model_name: string;
  is_demo_mode: boolean;
  prompt_version_tag: string;
  latency_ms: number;
  retrieval_diagnostics: Record<string, any>;
}
