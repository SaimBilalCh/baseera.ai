/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import React, { useEffect, useState, createElement } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  Download,
  ArrowLeft,
  Shield,
  AlertTriangle,
  Loader2,
  ExternalLink,
  Info,
  History,
  Database,
  Trash2,
  Video,
  Volume2,
  FileText,
} from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { toast } from "sonner";
import { useAuth } from "@/components/AuthProvider";
import FactCheckSection from "@/components/results/FactCheckSection";
import { fetchApi } from "@/lib/api";

interface SavedReport {
  job_id: string;
  video_url: string;
  overall_score: number;
  verdict: string;
  confidence_level: string;
  thumbnail_url?: string;
  module_scores: Record<string, number>;
  module_explanations: Record<string, any>;
  fusion_flags: string[];
  audio_analysis?: {
    prediction: string;
    confidence: number;
    score: number;
    available: boolean;
    flags: string[];
    metadata: {
      spoof_score?: number;
      bonafide_score?: number;
      duration?: number;
      conflicting_windows?: boolean;
      window_verdict_counts?: { authentic: number; manipulated: number };
      agreement_ratio?: number;
    };
  };
  created_at: string;
}

export default function SavedReportPage() {
  const { jobId } = useParams();
  const router = useRouter();
  const [report, setReport] = useState<SavedReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [isGeneratingPdf, setIsGeneratingPdf] = useState(false);
  const { user } = useAuth();

  useEffect(() => {
    async function fetchReport() {
      if (!user) return;
      try {
        const res = await fetchApi(`/saved/${jobId}?user_id=${user.uid}`);
        if (res.ok) {
          setReport(await res.json());
        } else {
          toast.error("Saved report not found");
          router.push("/dashboard");
        }
      } catch (error) {
        console.error("Error fetching saved report:", error);
        toast.error("Failed to load report");
      } finally {
        setLoading(false);
      }
    }
    if (jobId) fetchReport();
  }, [jobId, router, user]);

  const handleDelete = async () => {
    if (!confirm("Are you sure you want to permanently delete this report?")) return;
    if (!user) return;

    try {
      const res = await fetchApi(`/saved/${jobId}?user_id=${user.uid}`, {
        method: "DELETE",
      });
      if (res.ok) {
        toast.success("Report deleted successfully");
        router.push("/dashboard");
      } else {
        toast.error("Failed to delete report");
      }
    } catch (error) {
      console.error("Delete error:", error);
      toast.error("Error deleting report");
    }
  };

  const handleDownloadPDF = async () => {
    if (!report) return;

    try {
      setIsGeneratingPdf(true);

      const [{ pdf }, { default: ReportTemplate }] = await Promise.all([
        import("@react-pdf/renderer"),
        import("@/components/results/ReportTemplate"),
      ]);

      const mappedReportForTemplate = {
        job_id: report.job_id,
        overall_score: report.overall_score,
        final_verdict: report.verdict,
        visual_analysis: {
          prediction: report.verdict.includes("FAKE") ? "Fake" : report.verdict.includes("REAL") ? "Real" : "Uncertain",
          confidence_level: report.confidence_level,
          visual_deepfake_score: report.module_scores.deepfake,
          temporal_inconsistency_score: report.module_scores.temporal,
          flags: report.fusion_flags,
        },
        ai_generation: {
          prediction: report.module_scores.ai_gen > 0.5 ? "AI-Generated" : "Human",
          ai_score: report.module_scores.ai_gen,
          ai_threshold: 0.70,
        },
        explanation: {
          text: report.module_explanations.overall,
          keyframes: report.module_explanations.keyframes,
        },
        thumbnail_url: report.thumbnail_url,
        status_checks: {
          video_found: true,
          detection_complete: true,
          explanation_generated: true,
        },
      };

      const docEl = createElement(ReportTemplate, { report: mappedReportForTemplate });
      const blob = await (pdf as any)(docEl).toBlob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `Baseera_Report_${report.job_id ?? "analysis"}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);

      toast.success("PDF generated successfully!");
    } catch (err) {
      console.error("PDF generation failed:", err);
      toast.error("Failed to generate PDF. Please try again.");
    } finally {
      setIsGeneratingPdf(false);
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="animate-spin text-(--primary) size-12" />
      </div>
    );
  }

  if (!report) return null;

  const isDeepfake = report.overall_score > 50;
  const dateStr = new Date(report.created_at).toLocaleString();
  const factCheck = report.module_explanations?.fact_check;
  const audio = report.audio_analysis;
  const deepfakeScore = report.module_scores.deepfake ?? 0;
  const aiGenScore = report.module_scores.ai_gen ?? 0;
  const temporalScore = report.module_scores.temporal ?? 0;
  const aiGenerated = aiGenScore > 0.5;

  const visualPrediction =
    report.verdict === "FAKE" ? "Fake" : report.verdict === "REAL" ? "Real" : "Uncertain";

  return (
    <div className="min-h-screen bg-background flex flex-col font-sans">
      <Navbar />

      <main className="flex-1 max-w-5xl mx-auto w-full px-6 py-12 mt-16">
        {/* Back Button & Actions */}
        <div className="flex justify-between items-center mb-8">
          <button
            onClick={() => router.push("/dashboard")}
            className="flex items-center gap-2 text-(--primary)/60 hover:text-(--primary) font-bold transition-colors group"
          >
            <ArrowLeft size={18} className="group-hover:-translate-x-1 transition-transform" />
            Back to Dashboard
          </button>

          <div className="flex gap-4">
            <button
              onClick={handleDownloadPDF}
              disabled={isGeneratingPdf}
              className="flex items-center gap-2 px-5 py-2.5 bg-white/60 backdrop-blur-md border border-primary/10 rounded-sm hover:bg-white transition-all text-sm font-bold shadow-sm disabled:opacity-50"
            >
              {isGeneratingPdf ? (
                <Loader2 size={16} className="text-blue-600 animate-spin" />
              ) : (
                <Download size={16} className="text-blue-600" />
              )}
              {isGeneratingPdf ? "Generating..." : "Download Report"}
            </button>
            <button
              onClick={handleDelete}
              className="flex items-center gap-2 px-5 py-2.5 bg-red-50 backdrop-blur-md border border-red-100 rounded-sm hover:bg-red-100 transition-all text-sm font-bold text-red-600 shadow-sm"
            >
              <Trash2 size={16} />
              Delete Report
            </button>
          </div>
        </div>

        {/* Report Header */}
        <div className="bg-white/40 backdrop-blur-xl border border-white rounded-[32px] p-8 md:p-12 shadow-2xl mb-10 overflow-hidden relative">
          <div className="absolute top-0 right-0 p-8 opacity-5">
            <Shield size={150} />
          </div>

          <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-8 relative z-10">
            <div className="space-y-4">
              <div className="flex items-center gap-3">
                <span className="px-3 py-1 bg-slate-100 text-slate-600 rounded-full text-[10px] font-black uppercase tracking-widest border border-slate-200">
                  Archived Report
                </span>
                <span className="text-xs font-medium text-(--primary)/40 flex items-center gap-1">
                  <History size={12} />
                  Saved on {dateStr}
                </span>
              </div>

              <h1 className="text-4xl font-black text-(--primary) tracking-tight">
                Forensic Analysis Detail
              </h1>

              <div className="flex items-center gap-3 text-sm font-medium">
                <Database size={16} className="text-(--primary)/40" />
                <span className="text-(--primary)/60">Job ID:</span>
                <code className="bg-white/50 px-2 py-0.5 rounded border border-white/50 text-(--primary) font-bold">
                  {report.job_id}
                </code>
              </div>
            </div>

            <div className="flex flex-col items-center bg-white/60 p-6 rounded-[24px] border border-white shadow-xl min-w-[180px]">
              <span className="text-[10px] font-black text-(--primary)/40 uppercase tracking-[0.2em] mb-2">
                Overall Risk
              </span>
              <div className="text-6xl font-black text-(--primary)">
                {report.overall_score}<span className="text-2xl opacity-40">%</span>
              </div>
              <div className={`mt-3 px-4 py-1.5 rounded-full text-[10px] font-black uppercase tracking-wider ${isDeepfake ? 'bg-red-500 text-white shadow-lg shadow-red-500/20' : 'bg-green-500 text-white shadow-lg shadow-green-500/20'}`}>
                {report.verdict}
              </div>
            </div>
          </div>
        </div>

        {/* Thumbnail + Executive Summary */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8 mb-10">
          <div className="lg:col-span-2 space-y-8">
            {/* Executive Summary */}
            <section className="bg-white/40 backdrop-blur-md border border-white rounded-[24px] p-8 shadow-lg">
              <h3 className="text-xl font-black text-(--primary) mb-6 flex items-center gap-2">
                <Info size={20} className="text-blue-500" />
                Executive Summary
              </h3>
              <p className="text-(--primary)/80 leading-relaxed font-medium">
                {report.module_explanations.overall}
              </p>

              <div className="mt-8 pt-8 border-t border-(--primary)/5 flex flex-wrap gap-4">
                <div className="flex flex-col">
                  <span className="text-[10px] font-black text-(--primary)/30 uppercase tracking-widest">Confidence</span>
                  <span className="font-bold text-(--primary)/70">{report.confidence_level}</span>
                </div>
                <div className="flex flex-col">
                  <span className="text-[10px] font-black text-(--primary)/30 uppercase tracking-widest">Storage Status</span>
                  <span className="font-bold text-green-600">Archived (Media Deleted)</span>
                </div>
              </div>
            </section>

            {/* Technical Anomalies */}
            <section className="bg-white/40 backdrop-blur-md border border-white rounded-[24px] p-8 shadow-lg">
              <h3 className="text-xl font-black text-(--primary) mb-6 flex items-center gap-2">
                <AlertTriangle size={20} className="text-red-500" />
                Technical Anomalies
              </h3>
              <div className="flex flex-wrap gap-3">
                {report.fusion_flags.length > 0 ? (
                  report.fusion_flags.map((flag) => (
                    <span key={flag} className="px-4 py-2 bg-red-50 text-red-700 border border-red-100 rounded-lg text-xs font-bold uppercase tracking-wider">
                      {flag.replace(/_/g, " ")}
                    </span>
                  ))
                ) : (
                  <p className="text-(--primary)/40 italic font-medium">No technical anomalies were flagged.</p>
                )}
              </div>
            </section>
          </div>

          {/* Right Column: Thumbnail Preview */}
          <div className="space-y-8">
            <section className="bg-white/60 backdrop-blur-md border border-white rounded-[24px] p-8 shadow-lg h-full flex flex-col">
              <h3 className="text-xl font-black text-(--primary) mb-8">Video Evidence</h3>

              <div className="w-full aspect-video relative rounded-2xl overflow-hidden shadow-inner bg-slate-100 border border-(--primary)/5">
                {report.thumbnail_url ? (
                  <img
                    src={`http://127.0.0.1:8000${report.thumbnail_url}`}
                    alt="Video Thumbnail"
                    className="w-full h-full object-cover"
                  />
                ) : report.module_explanations.keyframes?.[0]?.image_url ? (
                  <img
                    src={`http://127.0.0.1:8000${report.module_explanations.keyframes[0].image_url}`}
                    alt="Analyzed Frame"
                    className="w-full h-full object-cover"
                  />
                ) : (
                  <div className="w-full h-full flex items-center justify-center text-(--primary)/20 italic text-sm">
                    No preview available
                  </div>
                )}
              </div>

              <div className="mt-8 flex-1">
                <p className="text-sm text-(--primary)/60 leading-relaxed italic">
                  Large video assets were purged after saving to optimize storage. This thumbnail acts as the permanent forensic record for Job {report.job_id}.
                </p>
              </div>

              {report.video_url && (
                <div className="mt-8 p-5 rounded-2xl bg-white/40 border border-white/60">
                  <h4 className="text-xs font-black text-(--primary)/40 uppercase tracking-widest mb-3">Original Link</h4>
                  <a
                    href={report.video_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="flex items-center justify-between group"
                  >
                    <span className="text-sm font-bold text-blue-600 truncate max-w-[150px]">
                      {(report.video_url || "").split('/').pop()}
                    </span>
                    <ExternalLink size={14} className="text-blue-600 group-hover:translate-x-1 transition-transform" />
                  </a>
                </div>
              )}
            </section>
          </div>
        </div>

        {/* Module Breakdown Cards */}
        <div className="w-full space-y-6 mb-10">
          <h2 className="text-2xl font-bold text-(--primary)">Module Breakdown</h2>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {/* Visual Deepfake Card */}
            <div className="bg-white/40 backdrop-blur-md border border-white rounded-[24px] p-6 shadow-lg flex flex-col justify-between space-y-4">
              <div className="flex items-center gap-3">
                <div className="p-2.5 rounded-xl bg-(--primary)/10 text-(--primary)">
                  <Video size={22} />
                </div>
                <div>
                  <h3 className="font-bold text-base text-(--primary)">Visual Deepfake</h3>
                  <p className="text-xs text-(--primary)/60 font-medium">DINOv2 AI & Deepfake models</p>
                </div>
              </div>

              <div className="space-y-3">
                <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                  <span className="text-xs font-semibold text-(--primary)/70">Visual Model:</span>
                  <span className={`text-sm font-black ${
                    visualPrediction === "Fake" ? "text-red-600" : visualPrediction === "Real" ? "text-emerald-700" : "text-amber-600"
                  }`}>
                    {visualPrediction === "Fake" ? "Likely Manipulated" : visualPrediction === "Real" ? "Likely Authentic" : "Uncertain"}
                  </span>
                </div>
                <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                  <span className="text-xs font-semibold text-(--primary)/70">AI Video Detector:</span>
                  <span className={`text-sm font-black ${aiGenerated ? "text-red-600" : "text-emerald-700"}`}>
                    {aiGenerated ? "AI-Generated" : "Likely Authentic"}
                  </span>
                </div>
                <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                  <span className="text-xs font-semibold text-(--primary)/70">Deepfake Score:</span>
                  <span className="text-sm font-bold text-(--primary)">{(deepfakeScore * 100).toFixed(1)}%</span>
                </div>
                <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                  <span className="text-xs font-semibold text-(--primary)/70">AI Generation Score:</span>
                  <span className="text-sm font-bold text-(--primary)">{(aiGenScore * 100).toFixed(1)}%</span>
                </div>
                {temporalScore > 0 && (
                  <div className="flex justify-between items-center py-2">
                    <span className="text-xs font-semibold text-(--primary)/70">Temporal Inconsistency:</span>
                    <span className="text-sm font-bold text-(--primary)">{(temporalScore * 100).toFixed(1)}%</span>
                  </div>
                )}
              </div>
            </div>

            {/* Audio Deepfake Card */}
            <div className="bg-white/40 backdrop-blur-md border border-white rounded-[24px] p-6 shadow-lg flex flex-col justify-between space-y-4">
              <div className="flex items-center gap-3">
                <div className="p-2.5 rounded-xl bg-(--primary)/10 text-(--primary)">
                  <Volume2 size={22} />
                </div>
                <div>
                  <h3 className="font-bold text-base text-(--primary)">Audio Deepfake</h3>
                  <p className="text-xs text-(--primary)/60 font-medium">Spectra-AASIST3 Model</p>
                </div>
              </div>

              {audio && audio.available ? (
                <div className="space-y-3">
                  <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                    <span className="text-xs font-semibold text-(--primary)/70">Prediction:</span>
                    <span className={`text-sm font-black ${
                      audio.prediction === "Likely Manipulated" ? "text-red-600" : audio.prediction === "Likely Authentic" ? "text-emerald-700" : "text-amber-600"
                    }`}>
                      {audio.prediction}
                    </span>
                  </div>
                  <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                    <span className="text-xs font-semibold text-(--primary)/70">Audio Duration:</span>
                    <span className="text-sm font-bold text-(--primary)">
                      {audio.metadata?.duration ?? "N/A"} sec
                    </span>
                  </div>
                  {audio.metadata?.spoof_score != null && (
                    <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                      <span className="text-xs font-semibold text-(--primary)/70">Spoof Score:</span>
                      <span className="text-sm font-bold text-(--primary)">
                        {(audio.metadata.spoof_score * 100).toFixed(1)}%
                      </span>
                    </div>
                  )}
                  {audio.flags && audio.flags.length > 0 && (
                    <div className="pt-2">
                      <div className="flex flex-wrap gap-2">
                        {audio.flags.map((flag: string) => (
                          <span key={flag} className="px-2 py-0.5 bg-amber-50 text-amber-700 border border-amber-100 rounded text-[10px] font-bold uppercase">
                            {flag.replace(/_/g, " ")}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="p-4 bg-white/40 rounded-xl text-center border border-white/60">
                  <p className="text-xs font-bold text-(--primary)/50">Not Available</p>
                </div>
              )}
            </div>

            {/* Fact Check Card */}
            <div className="bg-white/40 backdrop-blur-md border border-white rounded-[24px] p-6 shadow-lg flex flex-col justify-between space-y-4">
              <div className="flex items-center gap-3">
                <div className="p-2.5 rounded-xl bg-(--primary)/10 text-(--primary)">
                  <FileText size={22} />
                </div>
                <div>
                  <h3 className="font-bold text-base text-(--primary)">Fact Check</h3>
                  <p className="text-xs text-(--primary)/60 font-medium">Deepgram &middot; Groq LLM &middot; SerpApi</p>
                </div>
              </div>

              {factCheck?.available ? (
                <div className="space-y-3">
                  <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                    <span className="text-xs font-semibold text-(--primary)/70">Overall Result:</span>
                    <span className={`text-sm font-black ${
                      factCheck.overall_result?.status?.startsWith("MOSTLY SUPPORTED")
                        ? "text-emerald-700"
                        : factCheck.overall_result?.status?.startsWith("MOSTLY REFUTED")
                        ? "text-red-600"
                        : "text-amber-600"
                    }`}>
                      {factCheck.overall_result?.status ?? "Unknown"}
                    </span>
                  </div>
                  <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                    <span className="text-xs font-semibold text-(--primary)/70">Claims Checked:</span>
                    <span className="text-sm font-bold text-(--primary)">
                      {factCheck.overall_result?.claims_checked ?? 0}
                    </span>
                  </div>
                </div>
              ) : factCheck?.available === false ? (
                <div className="p-4 bg-amber-50 rounded-xl text-center border border-amber-100">
                  <p className="text-xs font-bold text-amber-700">Fact check could not be completed</p>
                  {factCheck.reason && (
                    <p className="text-[10px] text-amber-600 mt-1">{factCheck.reason}</p>
                  )}
                </div>
              ) : (
                <div className="p-4 bg-white/40 rounded-xl text-center border border-white/60">
                  <p className="text-xs font-bold text-(--primary)/50">Not Requested</p>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Forensic Explanation */}
        <div className="w-full space-y-6 mb-10">
          <h2 className="text-2xl font-bold text-(--primary)">Forensic Explanation</h2>
          <div className="bg-white/30 backdrop-blur-md rounded-lg p-6 border border-white/60 shadow-sm">
            <p className="text-(--primary)/80 leading-relaxed text-base font-medium">
              {report.module_explanations.overall}
            </p>

            {report.module_explanations.keyframes?.length > 0 && (
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 mt-6">
                {report.module_explanations.keyframes.map((kf: any, idx: number) => (
                  <div key={idx} className="space-y-4 group">
                    <div className="aspect-video relative rounded-2xl overflow-hidden shadow-md group-hover:scale-[1.02] transition-transform">
                      <img
                        src={`http://127.0.0.1:8000${kf.image_url}`}
                        alt={`Frame ${kf.frame_number}`}
                        className="w-full h-full object-cover"
                      />
                    </div>
                    <div className="text-center">
                      <p className="font-bold text-sm text-(--primary)">
                        Frame {kf.frame_number}
                      </p>
                      <p className="text-xs text-(--primary)/60 font-medium">
                        ({kf.description})
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Fact Verification Details */}
        {factCheck && (
          <div className="mb-10">
            <FactCheckSection factCheck={factCheck} />
          </div>
        )}
      </main>

      <Footer />
    </div>
  );
}
