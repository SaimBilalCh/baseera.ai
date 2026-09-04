"use client";

import React, { useEffect, useState } from "react";
import {
  Play,
  AlertTriangle,
  Loader2,
  ExternalLink,
  Calendar,
  Trash2,
  FileText,
  Shield,
} from "lucide-react";
import Link from "next/link";
import { toast } from "sonner";
import { useAuth } from "@/components/AuthProvider";
import { fetchApi } from "@/lib/api";

interface SavedReportSummary {
  job_id: string;
  video_url: string;
  overall_score: number;
  verdict: string;
  created_at: string;
}

export default function ReportsPage() {
  const [reports, setReports] = useState<SavedReportSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();

  useEffect(() => {
    async function fetchReports() {
      if (!user) return;
      try {
        const res = await fetchApi(`/saved-reports?user_id=${user.uid}`);
        if (res.ok) setReports(await res.json());
      } catch (error) {
        console.error("Error fetching reports:", error);
      } finally {
        setLoading(false);
      }
    }
    fetchReports();
  }, [user]);

  const handleDelete = async (e: React.MouseEvent, jobId: string) => {
    e.preventDefault();
    e.stopPropagation();
    if (!confirm("Are you sure you want to delete this report?")) return;

    try {
      const res = await fetchApi(`/saved/${jobId}`, { method: "DELETE" });
      if (res.ok) {
        setReports(reports.filter((r) => r.job_id !== jobId));
        toast.success("Report deleted successfully");
      } else {
        toast.error("Failed to delete report");
      }
    } catch (error) {
      console.error("Delete failed", error);
      toast.error("Error deleting report");
    }
  };

  if (loading) {
    return (
      <div className="h-full flex items-center justify-center">
        <Loader2 className="animate-spin text-(--primary) size-10" />
      </div>
    );
  }

  return (
    <div className="pb-20 max-w-7xl mx-auto w-full px-4 sm:px-6">
      <div className="mb-8 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-(--primary) tracking-tight">
            Reports
          </h1>
          <p className="text-(--primary)/70 font-medium text-sm mt-1">
            All your saved analysis reports in one place.
          </p>
        </div>

        <Link
          href="/analyze"
          className="px-6 py-3 rounded-xl bg-(--primary) text-white font-bold text-sm shadow-md shadow-(--primary)/20 hover:bg-(--primary)/90 active:scale-95 transition-all text-center w-fit"
        >
          New Analysis
        </Link>
      </div>

      {reports.length > 0 && (
        <div className="mb-6 flex items-center gap-2">
          <span className="text-sm font-bold text-(--primary)/70">
            {reports.length} {reports.length === 1 ? "report" : "reports"} saved
          </span>
        </div>
      )}

      {reports.length === 0 ? (
        <div className="glass-panel rounded-2xl p-12 text-center">
          <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-(--primary)/10 flex items-center justify-center">
            <FileText size={32} className="text-(--primary)/40" />
          </div>
          <h3 className="text-lg font-bold text-(--primary) mb-2">
            No reports yet
          </h3>
          <p className="text-sm text-(--primary)/60 mb-6 max-w-sm mx-auto">
            Analyze a video and save the report to see it here. Your saved
            reports will be stored for future reference.
          </p>
          <Link
            href="/analyze"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-(--primary) text-white font-bold text-sm shadow-md shadow-(--primary)/20 hover:bg-(--primary)/90 active:scale-95 transition-all"
          >
            <Play size={16} />
            Analyze a Video
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-5">
          {reports.map((report) => {
            const score = report.overall_score;
            const isRisk = score > 50;
            const videoName =
              (report.video_url || "").split("/").pop() || "Unknown Source";

            return (
              <Link
                key={report.job_id}
                href={`/saved/${report.job_id}`}
                className="glass-panel glass-panel-hover rounded-2xl p-5 flex flex-col gap-4 cursor-pointer group"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="w-10 h-10 rounded-xl bg-(--primary)/10 flex items-center justify-center shrink-0 group-hover:bg-(--primary) transition-colors">
                    <Play
                      size={18}
                      className="text-(--primary) group-hover:text-white transition-colors"
                    />
                  </div>
                  <div className="flex items-center gap-1.5">
                    <button
                      onClick={(e) => handleDelete(e, report.job_id)}
                      className="p-2 hover:bg-red-50 rounded-lg text-red-500 hover:text-red-700 transition-colors"
                      title="Delete Report"
                    >
                      <Trash2 size={14} />
                    </button>
                    <ExternalLink
                      size={15}
                      className="text-(--primary)/30 group-hover:text-(--primary) transition-colors"
                    />
                  </div>
                </div>

                <div className="min-w-0">
                  <h3 className="font-bold text-(--primary) truncate text-sm">
                    {videoName}
                  </h3>
                </div>

                <div className="flex items-center gap-2 flex-wrap">
                  <span
                    className={`text-[11px] font-bold px-2.5 py-1 rounded-full border ${
                      isRisk
                        ? "bg-red-100 text-red-700 border-red-200"
                        : "bg-emerald-100 text-emerald-700 border-emerald-200"
                    }`}
                  >
                    {score}% {isRisk ? "Risk" : "Authentic"}
                  </span>
                  {report.verdict && (
                    <span className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-(--primary)/5 text-(--primary)/70 border border-(--primary)/10">
                      {report.verdict}
                    </span>
                  )}
                </div>

                <div className="flex items-center gap-1.5 text-[11px] text-(--primary)/50 font-semibold mt-auto pt-2 border-t border-(--primary)/5">
                  <Calendar size={11} />
                  {new Date(report.created_at).toLocaleDateString(undefined, {
                    year: "numeric",
                    month: "short",
                    day: "numeric",
                  })}
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
