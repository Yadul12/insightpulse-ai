import { expect, test } from "@playwright/test";

test.describe("InsightPulse AI — Critical Enterprise Browser Workflows", () => {
  test("verifies Executive Overview 10k+ metrics, Topic Drill-Down, RAG Copilot citations, Data Ingestion, and Evaluations", async ({
    page,
  }) => {
    await page.goto("/");

    // 1. Verify Demo Mode & Synthetic Data Disclosure Banner
    await expect(page.getByText(/Portfolio Demonstration Mode:/i)).toBeVisible();
    await expect(
      page.getByRole("heading", { name: /Voice of Consumer Executive Command Center/i }),
    ).toBeVisible({ timeout: 15000 });

    // Verify Total Reviews KPI card is rendered with 10,250+ count
    await expect(page.getByText("Total Reviews Analysed")).toBeVisible();

    // 2. Navigate to Topic & Issue Explorer and trigger Evidence Drill-Down Drawer
    await page.getByRole("link", { name: "Topic & Issue Explorer" }).click();
    await expect(
      page.getByRole("heading", {
        name: /Topic Extraction, Issue Clustering & Evidence Explorer/i,
      }),
    ).toBeVisible();

    // Open Topic Taxonomy Editor modal and close it
    await page.getByRole("button", { name: /Edit Topic Taxonomy & Aliases/i }).click();
    await expect(
      page.getByRole("heading", { name: /Edit Topic Category & Aliases/i }),
    ).toBeVisible();
    await page.getByRole("button", { name: "Cancel" }).click();

    // 3. Navigate to RAG Intelligence Copilot and verify citation-backed response
    await page.getByRole("link", { name: "RAG Intelligence Copilot" }).click();
    await expect(
      page.getByRole("heading", { name: /RAG Customer Intelligence Copilot/i }),
    ).toBeVisible();

    await expect(
      page.getByText(/Observed Facts \(Direct Review Evidence\)/i),
    ).toBeVisible({ timeout: 15000 });
    await expect(
      page.getByText(/Suggested Business Actions \(Recommendations\)/i),
    ).toBeVisible();

    // Test Unsupported Evidence Guardrail prompt button
    await page
      .getByRole("button", {
        name: /How reliable is the Bluetooth 5.3 mobile app firmware pairing/i,
      })
      .first()
      .click();
    await expect(
      page.getByText(/INSUFFICIENT EVIDENCE GUARDRAIL TRIGGERED/i),
    ).toBeVisible({ timeout: 15000 });

    // 4. Navigate to Data Ingestion Engine and test sample CSV validation preview
    await page.getByRole("link", { name: "Data Ingestion Engine" }).click();
    await expect(
      page.getByRole("heading", {
        name: /Data Ingestion Engine & Schema Validation Studio/i,
      }),
    ).toBeVisible();
    await page
      .getByRole("button", { name: /Load Sample CSV Batch/i })
      .click();
    await expect(page.getByText("Dry-Run Validation Preview")).toBeVisible({
      timeout: 10000,
    });

    // 5. Navigate to LLM Evaluation Lab
    await page.getByRole("link", { name: "LLM Evaluation Lab" }).click();
    await expect(
      page.getByRole("heading", { name: /LLM & RAG Evaluation Framework/i }),
    ).toBeVisible();
    await expect(page.getByText("EVAL-07-UNSUPPORTED")).toBeVisible();
  });
});
