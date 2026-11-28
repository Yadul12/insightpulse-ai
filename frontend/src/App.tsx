import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { FilterProvider } from "./context/FilterContext";
import { Layout } from "./components/Layout";
import { OverviewPage } from "./pages/OverviewPage";
import { ProductIntelligencePage } from "./pages/ProductIntelligencePage";
import { ConsumerSentimentPage } from "./pages/ConsumerSentimentPage";
import { TopicExplorerPage } from "./pages/TopicExplorerPage";
import { AICopilotPage } from "./pages/AICopilotPage";
import { DataManagementPage } from "./pages/DataManagementPage";
import { ReportsPage } from "./pages/ReportsPage";
import { EvaluationPage } from "./pages/EvaluationPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

export const App: React.FC = () => {
  return (
    <QueryClientProvider client={queryClient}>
      <FilterProvider>
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<Layout />}>
              <Route index element={<OverviewPage />} />
              <Route path="products" element={<ProductIntelligencePage />} />
              <Route path="sentiment" element={<ConsumerSentimentPage />} />
              <Route path="topics" element={<TopicExplorerPage />} />
              <Route path="copilot" element={<AICopilotPage />} />
              <Route path="data" element={<DataManagementPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="evaluations" element={<EvaluationPage />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </FilterProvider>
    </QueryClientProvider>
  );
};

export default App;
