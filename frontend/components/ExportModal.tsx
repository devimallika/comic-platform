"use client";

import { useState } from "react";
import { Download, FileText, Image as ImageIcon, Loader2, ExternalLink } from "lucide-react";
import { api } from "@/lib/api";

interface ExportModalProps {
  projectId: string;
}

export function ExportModal({ projectId }: ExportModalProps) {
  const [format, setFormat] = useState<"pdf" | "png">("pdf");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<{
    format: string;
    page_count: number;
    download_url?: string;
    urls?: string[];
    size_bytes?: number;
  } | null>(null);

  const handleExport = async () => {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.exportProject(projectId, format);
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="comic-card max-w-2xl p-6 space-y-5">
      <div>
        <h2 className="text-xl font-bold text-white">Export Your Comic</h2>
        <p className="text-sm text-slate-400">
          Export as a print-ready A4 PDF (cover + pages) or individual high-resolution PNG pages.
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <button
          type="button"
          onClick={() => setFormat("pdf")}
          className={`flex items-center gap-3 rounded-xl border-2 p-4 text-left transition ${
            format === "pdf"
              ? "border-pop-yellow bg-pop-yellow/10 text-white"
              : "border-slate-700 bg-slate-950 text-slate-300 hover:border-slate-500"
          }`}
        >
          <FileText className="h-6 w-6 text-pop-yellow" />
          <div>
            <p className="font-bold">PDF Comic Book</p>
            <p className="text-xs text-slate-400">FPDF2 • A4 • Cover + Pages</p>
          </div>
        </button>

        <button
          type="button"
          onClick={() => setFormat("png")}
          className={`flex items-center gap-3 rounded-xl border-2 p-4 text-left transition ${
            format === "png"
              ? "border-pop-yellow bg-pop-yellow/10 text-white"
              : "border-slate-700 bg-slate-950 text-slate-300 hover:border-slate-500"
          }`}
        >
          <ImageIcon className="h-6 w-6 text-sky-400" />
          <div>
            <p className="font-bold">PNG Page Pack</p>
            <p className="text-xs text-slate-400">2480×3508 px per page</p>
          </div>
        </button>
      </div>

      <button
        onClick={handleExport}
        disabled={loading}
        className="comic-btn-primary w-full py-3"
      >
        {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
        {loading ? `Building ${format.toUpperCase()}...` : `Generate ${format.toUpperCase()} Export`}
      </button>

      {error && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-300">
          {error}
        </div>
      )}

      {result && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-4 space-y-3">
          <p className="text-sm font-semibold text-emerald-300">
            Export ready — {result.page_count} page{result.page_count === 1 ? "" : "s"}
            {result.size_bytes ? ` (${(result.size_bytes / 1024).toFixed(0)} KB)` : ""}
          </p>
          {result.download_url && (
            <a
              href={result.download_url}
              target="_blank"
              rel="noreferrer"
              className="comic-btn-primary text-sm"
            >
              <ExternalLink className="h-4 w-4" />
              Download PDF
            </a>
          )}
          {result.urls && (
            <div className="space-y-1.5">
              {result.urls.map((u, idx) => (
                <a
                  key={u}
                  href={u}
                  target="_blank"
                  rel="noreferrer"
                  className="flex items-center justify-between rounded-lg bg-slate-900 px-3 py-2 text-xs text-pop-yellow hover:bg-slate-800"
                >
                  <span>Page {idx + 1}.png</span>
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
