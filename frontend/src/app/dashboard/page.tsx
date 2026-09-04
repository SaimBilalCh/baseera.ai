"use client";

import React, { useEffect, useState } from "react";
import { Play, AlertTriangle, Loader2, ExternalLink, Calendar, ArrowRight, Trash2 } from "lucide-react";
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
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

interface DailyAnalytics {
  date: string;
  count: number;
}

export default function DashboardPage() {
  const [reports, setReports] = useState<SavedReportSummary[]>([]);
  const [analytics, setAnalytics] = useState<DailyAnalytics[]>([]);
  const [loading, setLoading] = useState(true);
  const { user } = useAuth();

  useEffect(() => {
    async function fetchData() {
      if (!user) return;
      
      try {
        const [reportsRes, analyticsRes] = await Promise.all([
          fetchApi(`/saved-reports?user_id=${user.uid}`),
          fetchApi(`/analytics/daily?user_id=${user.uid}`)
        ]);
        
        if (reportsRes.ok) setReports(await reportsRes.json());
        if (analyticsRes.ok) setAnalytics(await analyticsRes.json());
      } catch (error) {
        console.error("Error fetching dashboard data:", error);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, [user]);

  const totalAnalyzed = reports.length;
  const deepfakesDetected = reports.filter(r => r.overall_score > 50).length;
  const recentReports = reports.slice(0, 5);

  const handleDelete = async (e: React.MouseEvent, jobId: string) => {
    e.preventDefault();
    e.stopPropagation();
    
    if (!confirm("Are you sure you want to delete this report?")) return;

    try {
      const res = await fetchApi(`/saved/${jobId}`, {
        method: "DELETE",
      });
      if (res.ok) {
        setReports(reports.filter(r => r.job_id !== jobId));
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
    <div className="pb-20 flex flex-col max-w-7xl mx-auto w-full px-4 sm:px-6">
      <div className="mb-8 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl sm:text-4xl font-extrabold text-(--primary) tracking-tight">
            Dashboard
          </h1>
          <p className="text-(--primary)/70 font-medium text-sm mt-1">
            Overview of your deepfake detection activity and recent reports.
          </p>
        </div>

        <Link
          href="/analyze"
          className="px-6 py-3 rounded-xl bg-(--primary) text-white font-bold text-sm shadow-md shadow-(--primary)/20 hover:bg-(--primary)/90 active:scale-95 transition-all text-center w-fit"
        >
          New Analysis
        </Link>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 mb-8 max-w-4xl">
        <div className="glass-panel glass-panel-hover p-6 rounded-2xl relative overflow-hidden group">
          <div className="absolute -right-6 -bottom-6 opacity-5 text-(--primary)">
            <Play size={110} />
          </div>
          <h3 className="text-(--primary)/70 font-bold text-xs uppercase tracking-wider mb-2">
            Total Videos Analyzed
          </h3>
          <div className="flex items-baseline gap-3">
            <span className="text-4xl sm:text-5xl font-black text-(--primary)">{totalAnalyzed}</span>
            <span className="text-xs font-bold text-emerald-700 bg-emerald-100 px-2.5 py-1 rounded-full border border-emerald-200">
              Live Sync
            </span>
          </div>
        </div>

        <div className="glass-panel glass-panel-hover p-6 rounded-2xl relative overflow-hidden group">
          <div className="absolute -right-6 -bottom-6 opacity-5 text-red-600">
            <AlertTriangle size={110} />
          </div>
          <h3 className="text-(--primary)/70 font-bold text-xs uppercase tracking-wider mb-2">
            Deepfakes Identified
          </h3>
          <div className="flex items-baseline gap-3">
            <span className="text-4xl sm:text-5xl font-black text-red-600">{deepfakesDetected}</span>
            <span className="text-xs font-bold text-red-700 bg-red-100 px-2.5 py-1 rounded-full border border-red-200">
              Score &gt; 50%
            </span>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 flex-1">
        {/* Activity Chart Section */}
        <div className="lg:col-span-2 glass-panel p-6 sm:p-8 rounded-2xl relative overflow-hidden flex flex-col shadow-xl">
          <div className="flex justify-between items-start mb-6">
            <div>
              <h2 className="text-xl sm:text-2xl font-extrabold text-(--primary)">
                Detection Activity
              </h2>
              <p className="text-xs font-bold text-(--primary)/60 mt-1 uppercase tracking-wider">
                Analyses performed over time
              </p>
            </div>
          </div>

          <div className="flex-1 w-full min-h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={analytics.length > 0 ? analytics : [{date: "No Data", count: 0}]}>
                <defs>
                  <linearGradient id="colorCount" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#373274" stopOpacity={0.35}/>
                    <stop offset="95%" stopColor="#373274" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#37327420" vertical={false} />
                <XAxis 
                  dataKey="date" 
                  stroke="#373274" 
                  fontSize={12} 
                  tickLine={false}
                  axisLine={false}
                  tickFormatter={(val) => val === "No Data" ? val : new Date(val).toLocaleDateString(undefined, {month: 'short', day: 'numeric'})}
                />
                <YAxis 
                  stroke="#373274" 
                  fontSize={12} 
                  tickLine={false}
                  axisLine={false}
                />
                <Tooltip 
                  contentStyle={{ backgroundColor: "#ffffff", border: "1px solid rgba(255,255,255,0.8)", borderRadius: "12px", boxShadow: "0 10px 25px rgba(55,50,116,0.15)" }}
                />
                <Area 
                  type="monotone" 
                  dataKey="count" 
                  stroke="#373274" 
                  strokeWidth={3}
                  fillOpacity={1} 
                  fill="url(#colorCount)" 
                  animationDuration={1200}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Recent Reports Section */}
        <div className="glass-panel p-6 rounded-2xl shadow-xl flex flex-col">
          <div className="flex justify-between items-center mb-6">
            <h2 className="text-xl font-bold text-(--primary)">Recent Reports</h2>
            <span className="text-xs font-bold px-2.5 py-1 rounded-full bg-(--primary)/10 text-(--primary)">
              {reports.length} Total
            </span>
          </div>

          <div className="space-y-3 flex-1 overflow-y-auto max-h-[480px] pr-1">
            {recentReports.length === 0 && (
              <div className="text-center py-12 text-(--primary)/60 text-sm font-semibold italic">
                No reports yet. Analyze a video to get started!
              </div>
            )}
            {recentReports.map((report) => (
              <Link
                key={report.job_id}
                href={`/saved/${report.job_id}`}
                className="bg-white/60 hover:bg-white/90 border border-white/80 p-3.5 rounded-xl flex items-center gap-3.5 transition-all shadow-xs cursor-pointer group hover:shadow-md"
              >
                <div className="w-10 h-10 bg-(--primary)/10 rounded-xl flex items-center justify-center shrink-0 group-hover:bg-(--primary) group-hover:text-white transition-colors">
                  <Play size={18} className="text-(--primary) group-hover:text-white" />
                </div>
                <div className="min-w-0 flex-1">
                  <h4 className="font-bold text-(--primary) truncate text-sm">
                    {(report.video_url || "").split('/').pop() || report.job_id}
                  </h4>
                  <div className="flex items-center gap-2 mt-1">
                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${report.overall_score > 50 ? 'bg-red-100 text-red-700 border border-red-200' : 'bg-emerald-100 text-emerald-700 border border-emerald-200'}`}>
                      {report.overall_score}% {report.overall_score > 50 ? 'Risk' : 'Authentic'}
                    </span>
                    <span className="text-[10px] text-(--primary)/60 font-semibold flex items-center gap-1">
                      <Calendar size={10} />
                      {new Date(report.created_at).toLocaleDateString()}
                    </span>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  <button
                    onClick={(e) => handleDelete(e, report.job_id)}
                    className="p-2 hover:bg-red-50 rounded-lg text-red-500 hover:text-red-700 transition-colors"
                    title="Delete Report"
                  >
                    <Trash2 size={16} />
                  </button>
                  <ExternalLink size={15} className="text-(--primary)/40 group-hover:text-(--primary) transition-colors" />
                </div>
              </Link>
            ))}
          </div>

          {reports.length > 5 && (
            <Link
              href="/dashboard/reports"
              className="mt-4 flex items-center justify-center gap-2 w-full py-3 rounded-xl border border-(--primary)/20 text-(--primary) font-bold text-sm hover:bg-white/50 transition-all"
            >
              View All Saved Reports
              <ArrowRight size={16} />
            </Link>
          )}
        </div>
      </div>
    </div>
  );
}
