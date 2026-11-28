import React, { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertCircle,
  CheckCircle2,
  Database,
  Download,
  FileSpreadsheet,
  FileText,
  Play,
  Upload,
} from "lucide-react";
import { api } from "../lib/api";

const TARGET_SCHEMA_FIELDS = [
  "review_id",
  "product_id",
  "product_name",
  "brand",
  "rating",
  "review_text",
  "review_date",
  "platform",
  "verified_purchase",
  "helpful_votes",
  "category",
  "language",
];

const SAMPLE_DEMO_CSV = `review_id,product_id,product_name,brand,rating,review_text,review_date,platform,verified_purchase,helpful_votes,category,language
REV-UPL-9001,PRD-SKIN-001,LuminaGlow 15% Vitamin C Face Serum,LuminaGlow Botanicals (Synthetic),5,"Loved the lightweight texture and visible glow within two weeks of daily use!",2026-11-26,Direct Brand Webstore,true,9,Skincare,en
REV-UPL-9002,PRD-SKIN-001,LuminaGlow 15% Vitamin C Face Serum,LuminaGlow Botanicals (Synthetic),1,"Very disappointed with packaging quality. The pump stopped working after 5 days and leaked in my bag.",2026-11-26,Amazon Marketplace,true,14,Skincare,en
REV-UPL-9003,PRD-SUN-004,HydraPure Ultra-Matte SPF 50 PA++++ Sunscreen Gel,HydraPure DermLabs (Synthetic),2,"Texture feels sticky in humidity and leaves a white cast under makeup.",2026-11-27,Nykaa Beauty Marketplace,true,4,Sun Care,en
REV-UPL-INVALID-1,PRD-SKIN-002,HydraPure 10% Niacinamide Gel Moisturizer,HydraPure DermLabs (Synthetic),9,"Invalid rating row to test schema validation rejection reporting.",2026-11-27,Amazon Marketplace,true,0,Skincare,en
REV-UPL-INVALID-2,PRD-SKIN-002,HydraPure 10% Niacinamide Gel Moisturizer,HydraPure DermLabs (Synthetic),4,"No",not-a-valid-date,Amazon Marketplace,true,0,Skincare,en`;

export const DataManagementPage: React.FC = () => {
  const queryClient = useQueryClient();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [columnMapping, setColumnMapping] = useState<Record<string, string>>({});
  const [validationResult, setValidationResult] = useState<any | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const { data: importHistory, isLoading: loadingHistory } = useQuery({
    queryKey: ["import-history"],
    queryFn: api.getImportHistory,
  });

  const uploadMutation = useMutation({
    mutationFn: (params: { file: File; mapping: Record<string, string>; dryRun: boolean }) =>
      api.uploadReviews(params.file, params.mapping, params.dryRun, "demo"),
    onSuccess: (res) => {
      setValidationResult(res);
      if (res.column_mapping) {
        setColumnMapping(res.column_mapping);
      }
      setUploadError(null);
      if (!res.dry_run) {
        queryClient.invalidateQueries({ queryKey: ["import-history"] });
        queryClient.invalidateQueries({ queryKey: ["analytics-overview"] });
        queryClient.invalidateQueries({ queryKey: ["health"] });
      }
    },
    onError: (err: Error) => {
      setUploadError(err.message);
    },
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0] || null;
    setSelectedFile(file);
    setValidationResult(null);
    setUploadError(null);
    if (file) {
      uploadMutation.mutate({ file, mapping: {}, dryRun: true });
    }
  };

  const handleLoadSampleBatch = () => {
    const blob = new Blob([SAMPLE_DEMO_CSV], { type: "text/csv" });
    const sampleFile = new File([blob], "sample_customer_reviews_batch.csv", {
      type: "text/csv",
    });
    setSelectedFile(sampleFile);
    setUploadError(null);
    uploadMutation.mutate({ file: sampleFile, mapping: {}, dryRun: true });
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Data Ingestion Engine & Schema Validation Studio
          </h1>
          <p className="text-sm text-slate-500">
            Ingest CSV or JSON review batches with interactive column mapping, duplicate detection,
            date & rating validation, and downloadable rejection logs.
          </p>
        </div>
        <button
          type="button"
          onClick={handleLoadSampleBatch}
          className="inline-flex items-center gap-2 rounded-xl border border-sky-300 bg-sky-50 px-4 py-2 text-xs font-semibold text-sky-800 shadow-xs hover:bg-sky-100"
        >
          <FileSpreadsheet className="h-4 w-4 text-sky-600" />
          Load Sample CSV Batch (3 Valid + 2 Invalid Rows)
        </button>
      </div>

      {/* Upload & Column Mapping Section */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Step 1: File Selection Dropzone */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <h2 className="text-base font-bold text-slate-900">1. Upload CSV or JSON File</h2>
          <p className="text-xs text-slate-500">Supports UTF-8 CSV and JSON arrays up to 50 MB</p>

          <label className="mt-4 flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50/70 p-6 text-center transition hover:border-sky-400 hover:bg-sky-50/30">
            <Upload className="h-8 w-8 text-sky-600" />
            <span className="mt-2 text-xs font-semibold text-slate-800">
              {selectedFile ? selectedFile.name : "Click to select a .csv or .json dataset"}
            </span>
            <span className="mt-1 text-[11px] text-slate-400">
              Automatic header detection & dry-run validation
            </span>
            <input
              type="file"
              accept=".csv,.json"
              onChange={handleFileChange}
              aria-label="Upload review dataset file"
              className="hidden"
            />
          </label>

          {uploadError && (
            <div className="mt-3 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
              <strong>Upload Error:</strong> {uploadError}
            </div>
          )}

          {selectedFile && (
            <div className="mt-4 flex flex-col gap-2">
              <button
                type="button"
                disabled={uploadMutation.isPending}
                onClick={() =>
                  uploadMutation.mutate({
                    file: selectedFile,
                    mapping: columnMapping,
                    dryRun: true,
                  })
                }
                className="w-full rounded-xl border border-slate-300 bg-white py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
              >
                Re-Validate with Current Column Mapping
              </button>
              <button
                type="button"
                disabled={
                  uploadMutation.isPending ||
                  (validationResult && validationResult.valid_count === 0)
                }
                onClick={() =>
                  uploadMutation.mutate({
                    file: selectedFile,
                    mapping: columnMapping,
                    dryRun: false,
                  })
                }
                className="inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-slate-900 py-2.5 text-xs font-semibold text-white shadow-xs hover:bg-slate-800 disabled:opacity-50"
              >
                <Play className="h-3.5 w-3.5 text-teal-400" />
                {uploadMutation.isPending
                  ? "Processing..."
                  : `Import Valid Records (${validationResult?.valid_count ?? 0})`}
              </button>
            </div>
          )}
        </div>

        {/* Step 2: Interactive Column Mapper */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs lg:col-span-2">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-900">2. Schema Column Mapping</h2>
              <p className="text-xs text-slate-500">
                Map canonical InsightPulse schema attributes to columns detected in your uploaded
                file
              </p>
            </div>
            <span className="rounded-md bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">
              12 Canonical Attributes
            </span>
          </div>

          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 md:grid-cols-3">
            {TARGET_SCHEMA_FIELDS.map((field) => (
              <div
                key={field}
                className="rounded-lg border border-slate-200 bg-slate-50/60 p-2.5 text-xs"
              >
                <label className="block font-mono text-[11px] font-bold text-slate-700">
                  {field}
                </label>
                {validationResult?.detected_headers?.length ? (
                  <select
                    aria-label={`Map column for ${field}`}
                    value={columnMapping[field] || field}
                    onChange={(e) =>
                      setColumnMapping((prev) => ({ ...prev, [field]: e.target.value }))
                    }
                    className="mt-1 w-full rounded border border-slate-300 bg-white px-2 py-1 text-xs text-slate-800"
                  >
                    <option value={field}>{field} (Default)</option>
                    {validationResult.detected_headers.map((h: string) => (
                      <option key={h} value={h}>
                        {h}
                      </option>
                    ))}
                  </select>
                ) : (
                  <input
                    type="text"
                    value={columnMapping[field] || field}
                    onChange={(e) =>
                      setColumnMapping((prev) => ({ ...prev, [field]: e.target.value }))
                    }
                    className="mt-1 w-full rounded border border-slate-200 bg-white px-2 py-1 text-xs text-slate-600"
                  />
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Step 3: Validation Results, Preview & Error Reporting */}
      {validationResult && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-base font-bold text-slate-900">
                  {validationResult.dry_run
                    ? "Dry-Run Validation Preview"
                    : `Batch Committed: ${validationResult.batch_id}`}
                </h2>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-xs font-bold ${
                    validationResult.dry_run
                      ? "bg-amber-100 text-amber-800"
                      : "bg-emerald-100 text-emerald-800"
                  }`}
                >
                  {validationResult.dry_run ? "Preview Mode" : "Imported to PostgreSQL"}
                </span>
              </div>
              <p className="text-xs text-slate-500">
                File: {validationResult.filename} ({validationResult.source_type.toUpperCase()})
              </p>
            </div>

            {!validationResult.dry_run && validationResult.rejected_count > 0 && (
              <a
                href={`/api/v1/reviews/imports/${validationResult.batch_id}/rejected-csv`}
                className="inline-flex items-center gap-1.5 rounded-xl bg-rose-600 px-3.5 py-2 text-xs font-semibold text-white hover:bg-rose-700"
              >
                <Download className="h-3.5 w-3.5" />
                Download Rejected Records CSV ({validationResult.rejected_count})
              </a>
            )}
          </div>

          <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-center">
              <div className="text-xs text-slate-500">Total Rows Parsed</div>
              <div className="mt-1 text-xl font-bold text-slate-900">
                {validationResult.total_records}
              </div>
            </div>
            <div className="rounded-xl border border-emerald-200 bg-emerald-50/50 p-3 text-center">
              <div className="text-xs text-emerald-700">Valid Records</div>
              <div className="mt-1 text-xl font-bold text-emerald-700">
                {validationResult.valid_count}
              </div>
            </div>
            <div className="rounded-xl border border-amber-200 bg-amber-50/50 p-3 text-center">
              <div className="text-xs text-amber-700">Duplicate Records</div>
              <div className="mt-1 text-xl font-bold text-amber-700">
                {validationResult.duplicate_count}
              </div>
            </div>
            <div className="rounded-xl border border-rose-200 bg-rose-50/50 p-3 text-center">
              <div className="text-xs text-rose-700">Rejected Records</div>
              <div className="mt-1 text-xl font-bold text-rose-700">
                {validationResult.rejected_count}
              </div>
            </div>
          </div>

          {/* Valid Records Preview */}
          {validationResult.preview_valid?.length > 0 && (
            <div className="mt-5">
              <h3 className="text-xs font-bold tracking-wider text-slate-600 uppercase">
                Valid Records Preview
              </h3>
              <div className="mt-2 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold text-slate-600">
                      <th className="px-3 py-2">Review ID</th>
                      <th className="px-3 py-2">Product</th>
                      <th className="px-3 py-2">Rating</th>
                      <th className="px-3 py-2">Date</th>
                      <th className="px-3 py-2">Normalized Text</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {validationResult.preview_valid.map((r: any) => (
                      <tr key={r.review_id}>
                        <td className="px-3 py-2 font-mono font-semibold">{r.review_id}</td>
                        <td className="px-3 py-2">{r.product_name}</td>
                        <td className="px-3 py-2 font-bold">{r.rating}★</td>
                        <td className="px-3 py-2">{r.review_date}</td>
                        <td className="px-3 py-2 text-slate-600">{r.normalized_text}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Validation Error Logs */}
          {validationResult.error_logs?.length > 0 && (
            <div className="mt-5">
              <h3 className="text-xs font-bold tracking-wider text-rose-700 uppercase">
                Validation & Duplicate Rejection Log ({validationResult.error_logs.length})
              </h3>
              <div className="mt-2 space-y-2">
                {validationResult.error_logs.map((err: any, i: number) => (
                  <div
                    key={i}
                    className="flex items-center justify-between rounded-lg border border-rose-200 bg-rose-50/50 px-3 py-2 text-xs text-rose-900"
                  >
                    <span>
                      <strong>Row #{err.row_number}</strong> ({err.review_id}): {err.reasons}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* Ingestion History Table */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
        <h2 className="text-base font-bold text-slate-900">
          Dataset Ingestion History & Audit Logs
        </h2>
        <p className="text-xs text-slate-500">
          Complete lineage of synthetic seed datasets and user-uploaded CSV/JSON review batches
        </p>

        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-[11px] font-semibold text-slate-600 uppercase">
                <th className="px-3 py-2.5">Batch ID</th>
                <th className="px-3 py-2.5">Filename</th>
                <th className="px-3 py-2.5">Source Type</th>
                <th className="px-3 py-2.5">Status</th>
                <th className="px-3 py-2.5 text-right">Total</th>
                <th className="px-3 py-2.5 text-right">Valid</th>
                <th className="px-3 py-2.5 text-right">Duplicates</th>
                <th className="px-3 py-2.5 text-right">Rejected</th>
                <th className="px-3 py-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loadingHistory ? (
                <tr>
                  <td colSpan={9} className="py-6 text-center text-slate-400">
                    Loading ingestion history...
                  </td>
                </tr>
              ) : (
                importHistory?.imports?.map((imp: any) => (
                  <tr key={imp.batch_id} className="hover:bg-slate-50">
                    <td className="px-3 py-2.5 font-mono font-semibold text-slate-900">
                      {imp.batch_id}
                    </td>
                    <td className="px-3 py-2.5 font-medium text-slate-800">{imp.filename}</td>
                    <td className="px-3 py-2.5">
                      <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px]">
                        {imp.source_type}
                      </span>
                    </td>
                    <td className="px-3 py-2.5">
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-700 border border-emerald-200">
                        <CheckCircle2 className="h-3 w-3" /> {imp.status}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 text-right font-medium">
                      {imp.total_records.toLocaleString()}
                    </td>
                    <td className="px-3 py-2.5 text-right font-bold text-emerald-700">
                      {imp.valid_records.toLocaleString()}
                    </td>
                    <td className="px-3 py-2.5 text-right text-amber-700">
                      {imp.duplicate_records}
                    </td>
                    <td className="px-3 py-2.5 text-right text-rose-600">{imp.rejected_records}</td>
                    <td className="px-3 py-2.5 text-right">
                      {imp.has_rejected_csv ? (
                        <a
                          href={`/api/v1/reviews/imports/${imp.batch_id}/rejected-csv`}
                          className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 text-[11px] font-semibold text-rose-700 hover:bg-rose-100"
                        >
                          <Download className="h-3 w-3" /> Rejected CSV
                        </a>
                      ) : (
                        <span className="text-slate-400">0 Rejected</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
