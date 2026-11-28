import React, { createContext, useContext, useState } from "react";
import type { GlobalFilters } from "../types/api";

interface DrilldownState {
  isOpen: boolean;
  title: string;
  subtitle?: string;
  topicCode?: string;
  productId?: string;
  sentiment?: string;
  reviewIds?: string[];
  isIssueOnly?: boolean;
}

interface FilterContextValue {
  filters: GlobalFilters;
  updateFilter: <K extends keyof GlobalFilters>(key: K, value: GlobalFilters[K]) => void;
  resetFilters: () => void;
  drilldown: DrilldownState;
  openDrilldown: (params: Omit<DrilldownState, "isOpen">) => void;
  closeDrilldown: () => void;
}

const defaultFilters: GlobalFilters = {
  date_from: "",
  date_to: "",
  brand: "All",
  product_id: "All",
  category: "All",
  platform: "All",
  sentiment: "All",
  rating: null,
  search: "",
};

const FilterContext = createContext<FilterContextValue | undefined>(undefined);

export const FilterProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [filters, setFilters] = useState<GlobalFilters>(defaultFilters);
  const [drilldown, setDrilldown] = useState<DrilldownState>({
    isOpen: false,
    title: "",
  });

  const updateFilter = <K extends keyof GlobalFilters>(key: K, value: GlobalFilters[K]) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
  };

  const resetFilters = () => {
    setFilters(defaultFilters);
  };

  const openDrilldown = (params: Omit<DrilldownState, "isOpen">) => {
    setDrilldown({ ...params, isOpen: true });
  };

  const closeDrilldown = () => {
    setDrilldown((prev) => ({ ...prev, isOpen: false }));
  };

  return (
    <FilterContext.Provider
      value={{
        filters,
        updateFilter,
        resetFilters,
        drilldown,
        openDrilldown,
        closeDrilldown,
      }}
    >
      {children}
    </FilterContext.Provider>
  );
};

export function useFilters(): FilterContextValue {
  const ctx = useContext(FilterContext);
  if (!ctx) {
    throw new Error("useFilters must be used inside a FilterProvider");
  }
  return ctx;
}
