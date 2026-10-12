/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import { useSearchParams, useRouter } from "next/navigation";
import { useEffect, useRef, useState, Suspense, createElement } from "react";
import {
  Save,
  Download,
  Home,
  RefreshCcw,
  AlertTriangle,
  Loader2,
  CheckCircle2,
  Volume2,
  Video,
  FileText,
} from "lucide-react";
import { Navbar } from "@/components/Navbar";

import { Footer } from "@/components/Footer";
import { StatusGrid } from "@/components/results/StatusGrid";
import { ConfirmationModal } from "@/components/ui/ConfirmationModal";
import FactCheckSection from "@/components/results/FactCheckSection";
import Image from "next/image";
import { toast } from "sonner";
import { fetchApi } from "@/lib/api";
import { useAuth } from "@/components/AuthProvider";
import {
  AIReportExplanation,
  type ReportExplanationContent,
} from "@/components/results/AIReportExplanation";

function ResultsContent() {

  const searchParams = useSearchParams();
  const router = useRouter();
  const [report, setReport] = useState<any>(null);
  const [isSaved, setIsSaved] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [isGeneratingPdf, setIsGeneratingPdf] = useState(false);
  const [showExitModal, setShowExitModal] = useState(false);
  const [pendingNavigation, setPendingNavigation] = useState<string | null>(null);
  const [explanationStatus, setExplanationStatus] = useState<"loading" | "ready" | "failed">("loading");
  const hasCachedExplanation = useRef(false);

  useEffect(() => {
    const stored = localStorage.getItem("latest_report");
    if (stored) {
      try {
        const parsedReport = JSON.parse(stored);
        hasCachedExplanation.current = Boolean(parsedReport.ai_explanation?.content);
        setReport(parsedReport);
      } catch (e) {
        console.error("Failed to parse stored report", e);
      }
    }
  }, [searchParams]);

  useEffect(() => {
    const jobId = report?.job_id;
    if (!jobId) return;

    let cancelled = false;
    setExplanationStatus("loading");
    fetchApi(`/reports/${encodeURIComponent(jobId)}/explanation`, { method: "POST" })
      .then(async (response) => {
        if (!response.ok) throw new Error(`Explanation request failed (${response.status})`);
        const result = await response.json();
        if (cancelled || !result.ai_explanation) return;
        hasCachedExplanation.current = true;
        setReport((current: any) => {
          const updated = {
            ...current,
            ai_explanation: result.ai_explanation,
            status_checks: {
              ...current.status_checks,
              explanation_generated: true,
            },
          };
          localStorage.setItem("latest_report", JSON.stringify(updated));
          return updated;
        });
        setExplanationStatus("ready");
      })
      .catch((error) => {
        if (cancelled) return;
        console.error("AI report explanation unavailable:", error);
        setExplanationStatus(hasCachedExplanation.current ? "ready" : "failed");
      });

    return () => {
      cancelled = true;
    };
  }, [report?.job_id]);

  useEffect(() => {
    const handleBeforeUnload = (e: BeforeUnloadEvent) => {
      if (!isSaved) {
        e.preventDefault();
        e.returnValue = "";
      }
    };
    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, [isSaved]);

  const handleNavigationAttempt = (path: string) => {
    if (isSaved) {
      router.push(path);
    } else {
      setPendingNavigation(path);
      setShowExitModal(true);
    }
  };

  const confirmExit = () => {
    if (pendingNavigation) {
      router.push(pendingNavigation);
    }
  };

  const { user } = useAuth();

  const handleSaveReport = async () => {
    if (!report) return;
    setIsSaving(true);
    try {
      const res = await fetchApi("/save-report", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ 
          job_id: report.job_id,
          user_id: user?.uid 
        }),
      });

      if (res.ok) {
        setIsSaved(true);
        toast.success("Report saved successfully! Storage has been cleaned.");
        setTimeout(() => {
          router.push("/dashboard");
        }, 2000);
      } else {
        toast.error("Failed to save report.");
      }
    } catch (e) {
      console.error("Save failed", e);
      toast.error("Error saving report.");
    } finally {
      setIsSaving(false);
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

      const docEl = createElement(ReportTemplate, { report });
      // eslint-disable-next-line @typescript-eslint/no-explicit-any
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

  if (!report) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="animate-spin w-12 h-12 text-(--primary)" />
      </div>
    );
  }

  const modules = report.modules ?? {};
  const audioModule = modules.audio_spectra;
  const visualModule = modules.deepfake;
  const aiModule = modules.ai_generated;

  // Determine which analysis tab was selected
  const requestedAnalyses = Array.isArray(report.requested_analyses)
    ? report.requested_analyses
    : ["overall"];
  const isOverall = requestedAnalyses.includes("overall");
  const isAudioSelected = requestedAnalyses.includes("audio") || isOverall;
  const isVisualSelected = requestedAnalyses.includes("visual") || isOverall;

  const isDeepfake = report.overall_score > 50;
  const visual = report.visual_analysis ?? {};
  const ai = report.ai_generation ?? {};
  const inputQuality = visual.input_quality ?? {};
  const visualPrediction = visual.prediction ?? "Unknown";
  const framesAnalyzed = visual.total_frames_analyzed ?? 0;
  const candidateFaceFrames = visual.candidate_face_frames ?? framesAnalyzed;
  const representativeFramesUsed = visual.representative_frames_used ?? framesAnalyzed;
  const noVisualEvidence = Boolean(visual.no_visual_evidence) || representativeFramesUsed === 0;
  const aiScore = Number(ai.ai_score ?? 0);
  const aiThreshold = Number(ai.ai_threshold ?? 0.70);
  const aiPrediction = String(ai.prediction ?? "Unknown");
  const aiGenerated = Boolean(
    aiPrediction === "AI-Generated" && aiScore >= aiThreshold,
  );
  const aiOnlyFallback = Boolean(
    ai.face_gate === "bypassed_no_faces" || visual.ai_only_fallback === true,
  );
  const audioPrediction = audioModule?.prediction;
  const audioVerdictIsManipulated = audioPrediction === "Likely Manipulated";
  const audioVerdictIsAuthentic = audioPrediction === "Likely Authentic";

  const lowEvidenceVisualResult =
    noVisualEvidence ||
    visualPrediction === "Uncertain" ||
    visual.confidence_level === "Low" ||
    framesAnalyzed < 10;
  const showHighRiskBanner = isDeepfake && !lowEvidenceVisualResult && !noVisualEvidence;
  const showReviewBanner = lowEvidenceVisualResult && !noVisualEvidence;

  // Build the overall verdict from the selected analysis tab(s).
  // Prioritise a confident/manipulated signal from whichever module(s) ran.
  let userReadableVerdict = "Uncertain";
  if (isOverall) {
    // Overall: audio + visual combined
    if (visualPrediction === "Fake" || audioVerdictIsManipulated) {
      userReadableVerdict = "Likely Manipulated";
    } else if (visualPrediction === "Real" && audioVerdictIsAuthentic) {
      userReadableVerdict = "Likely Authentic";
    } else if (visualPrediction === "Real" || audioVerdictIsAuthentic) {
      userReadableVerdict = "Review Needed";
    } else if (visualPrediction === "AI-Generated") {
      userReadableVerdict = "AI-Generated Content";
    } else if (inputQuality.is_inconclusive) {
      userReadableVerdict = "Low Quality / Inconclusive";
    } else if (lowEvidenceVisualResult) {
      userReadableVerdict = "Review Needed";
    } else {
      userReadableVerdict = "Uncertain";
    }
  } else if (isVisualSelected) {
    // Visual-only tab
    if (visualPrediction === "Fake") {
      userReadableVerdict = "Likely Manipulated";
    } else if (visualPrediction === "Real") {
      userReadableVerdict = "Likely Authentic";
    } else if (visualPrediction === "AI-Generated") {
      userReadableVerdict = "AI-Generated Content";
    } else if (inputQuality.is_inconclusive) {
      userReadableVerdict = "Low Quality / Inconclusive";
    } else if (lowEvidenceVisualResult) {
      userReadableVerdict = "Review Needed";
    } else {
      userReadableVerdict = "Uncertain";
    }
  } else if (isAudioSelected) {
    // Audio-only tab
    if (audioVerdictIsManipulated) {
      userReadableVerdict = "Likely Manipulated";
    } else if (audioVerdictIsAuthentic) {
      userReadableVerdict = "Likely Authentic";
    } else {
      userReadableVerdict = "Review Needed";
    }
  }

  // The frontend derives the verdict from the actual module results, which
  // reflect the tab(s) the user selected (audio / visual / overall).
  // The backend's user_readable_verdict is ignored here because it is
  // visual-centric and would override the audio/overall tab outcome.

  return (
    <div className="min-h-screen font-sans flex flex-col bg-background relative">
      <Navbar />

      {/* AI Generated Banner */}
      {aiGenerated && (
        <div
          className="sticky top-0 z-50 w-full overflow-hidden"
          data-html2canvas-ignore
        >
          <div
            style={{
              background: "red",
              backgroundSize: "300% 100%",
              animation: "ai-banner-slide 4s linear infinite",
            }}
            className="mt-17 relative py-3 px-6 flex items-center justify-center gap-3 text-white shadow-2xl"
          >
            <div className="absolute inset-0 opacity-20 bg-white blur-2xl animate-pulse pointer-events-none" />
            <div className="flex flex-col items-center">
              <p className="text-xs font-bold uppercase tracking-[0.35em] opacity-80">
                AI Detection Alert
              </p>
              <p className="text-base font-black tracking-wide">
                This Media Contains AI-Generated Content
              </p>
            </div>
          </div>

          <style>{`
            @keyframes ai-banner-slide {
              0%   { background-position: 0% 50%; }
              100% { background-position: 300% 50%; }
            }
          `}</style>
        </div>
      )}

      <main className="mt-10 flex-1 max-w-6xl mx-auto w-full px-6 py-12 space-y-10 bg-background text-(--primary)">
        {/* Header Section */}
        <div className="flex flex-col items-center text-center space-y-4">
          <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-white/60 backdrop-blur-md border border-white/80 text-(--primary) text-xs font-bold uppercase tracking-widest shadow-xs">
            <span>Official Forensic Inspection Report</span>
          </div>
          <h1 className="text-4xl md:text-5xl font-extrabold text-(--primary) tracking-tight">
            Detection Results
          </h1>
          <p className="text-(--primary)/70 font-semibold text-sm max-w-md">
            Job ID: <span className="font-mono text-xs bg-white/50 px-2 py-1 rounded-md border border-white/60">{report.job_id}</span>
          </p>

          <div className="flex flex-wrap justify-center gap-4 pt-2" data-html2canvas-ignore>
            <button
              onClick={handleSaveReport}
              disabled={isSaved || isSaving}
              className={`flex items-center gap-2 px-6 py-3 rounded-xl border shadow-sm transition-all font-bold text-sm cursor-pointer active:scale-95 ${
                isSaved
                  ? "bg-emerald-500/15 text-emerald-700 border-emerald-500/30 cursor-default"
                  : "bg-white/80 backdrop-blur-md border-white hover:bg-white text-(--primary) shadow-md"
              }`}
            >
              {isSaved ? (
                <CheckCircle2 size={18} className="text-emerald-600" />
              ) : (
                <Save size={18} className="text-emerald-600" />
              )}
              {isSaved ? "Analysis Saved" : isSaving ? "Saving..." : "Save Analysis"}
            </button>
            <button
              onClick={handleDownloadPDF}
              disabled={isGeneratingPdf || explanationStatus === "loading"}
              className="flex items-center gap-2 px-6 py-3 bg-white/80 backdrop-blur-md rounded-xl border border-white shadow-md hover:bg-white transition-all font-bold text-(--primary) text-sm cursor-pointer active:scale-95 disabled:opacity-60 disabled:cursor-not-allowed"
            >
              {isGeneratingPdf ? (
                <Loader2 size={18} className="text-blue-600 animate-spin" />
              ) : (
                <Download size={18} className="text-blue-600" />
              )}
              {isGeneratingPdf
                ? "Generating PDF..."
                : explanationStatus === "loading"
                  ? "Preparing Explanation..."
                  : "Download Report"}
            </button>
          </div>
        </div>

        {/* Hero Section: Thumbnail & Overall Risk */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-center">
          <div className="lg:col-span-7 flex justify-center">
            <div className="w-full max-w-lg aspect-video relative rounded-3xl overflow-hidden shadow-2xl border-4 border-white bg-slate-900">
              {report.thumbnail_url ? (
                <Image
                  src={`http://127.0.0.1:8000${report.thumbnail_url}`}
                  alt="Media Thumbnail"
                  className="w-full h-full object-cover"
                  fill
                  unoptimized
                />
              ) : report?.explanation?.keyframes?.[0]?.image_url ? (
                <Image
                  src={`http://127.0.0.1:8000${report.explanation.keyframes[0].image_url}`}
                  alt="Analyzed Frame"
                  className="w-full h-full object-cover"
                  fill
                  unoptimized
                />
              ) : (
                <div className="w-full h-full flex items-center justify-center text-white/40">
                  <p className="font-bold text-sm uppercase tracking-widest">Media Analyzed</p>
                </div>
              )}
            </div>
          </div>

          <div className="lg:col-span-5">
            <div className="glass-panel rounded-3xl p-8 border border-white/80 shadow-2xl flex flex-col items-center text-center space-y-4">
              <div className="flex flex-col items-center">
                <p className="text-(--primary)/60 font-bold text-xs uppercase tracking-[0.25em] mb-1">
                  Overall Assessment
                </p>
                <div className="relative">
                  <h2 className="text-3xl sm:text-4xl font-extrabold text-(--primary) drop-shadow-xs mt-1">
                    {userReadableVerdict}
                  </h2>
                </div>
              </div>
              
              <div className="w-full h-px bg-linear-to-r from-transparent via-(--primary)/15 to-transparent my-2" />
              
              <p className="text-sm font-medium text-(--primary)/85 leading-relaxed">
                A full evidence-based explanation of this outcome is provided below.
              </p>
            </div>
          </div>
        </div>

        {/* Modular Analysis Breakdown Cards */}
        <div className="w-full space-y-6">
          <h2 className="text-2xl font-bold text-(--primary)">Module Breakdown</h2>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {/* Visual Deepfake Result Card */}
            <div className="glass-panel rounded-2xl p-6 shadow-md flex flex-col justify-between space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-(--primary)/10 text-(--primary)">
                    <Video size={22} />
                  </div>
                  <div>
                    <h3 className="font-bold text-base text-(--primary)">Visual Deepfake</h3>
                    <p className="text-xs text-(--primary)/60 font-medium">DINOv2 AI & Deepfake models</p>
                  </div>
                </div>
              </div>

              {(visualModule && visualModule.available !== false) ||
              (aiModule && aiModule.available !== false) ? (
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
                    <span className={`text-sm font-black ${
                      aiGenerated ? "text-red-600" : "text-emerald-700"
                    }`}>
                      {aiGenerated ? "AI-Generated" : "Likely Authentic"}
                    </span>
                  </div>
                </div>
              ) : (
                <div className="p-4 bg-white/40 rounded-xl text-center border border-white/60">
                  <p className="text-xs font-bold text-(--primary)/50">Not Requested / Not Applicable</p>
                </div>
              )}
            </div>

            {/* Audio Deepfake Result Card */}
            <div className="glass-panel rounded-2xl p-6 shadow-md flex flex-col justify-between space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-(--primary)/10 text-(--primary)">
                    <Volume2 size={22} />
                  </div>
                  <div>
                    <h3 className="font-bold text-base text-(--primary)">Audio Deepfake</h3>
                    <p className="text-xs text-(--primary)/60 font-medium">Spectra-AASIST3 Model</p>
                  </div>
                </div>
              </div>

              {audioModule && audioModule.available !== false ? (
                <div className="space-y-3">
                  <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                    <span className="text-xs font-semibold text-(--primary)/70">Prediction:</span>
                    <span className={`text-sm font-black ${
                      audioModule.prediction === "Likely Manipulated" ? "text-red-600" : audioModule.prediction === "Likely Authentic" ? "text-emerald-700" : "text-amber-600"
                    }`}>
                      {audioModule.prediction}
                    </span>
                  </div>
                  <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                    <span className="text-xs font-semibold text-(--primary)/70">Audio Duration:</span>
                    <span className="text-sm font-bold text-(--primary)">
                      {audioModule.metadata?.duration ?? "N/A"} sec
                    </span>
                  </div>
                </div>
              ) : (
                <div className="p-4 bg-white/40 rounded-xl text-center border border-white/60">
                  <p className="text-xs font-bold text-(--primary)/50">Not Requested / Not Applicable</p>
                </div>
              )}
            </div>

            {/* Fact Check Card */}
            <div className="glass-panel rounded-2xl p-6 shadow-md flex flex-col justify-between space-y-4">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2.5 rounded-xl bg-(--primary)/10 text-(--primary)">
                    <FileText size={22} />
                  </div>
                  <div>
                    <h3 className="font-bold text-base text-(--primary)">Fact Check</h3>
                    <p className="text-xs text-(--primary)/60 font-medium">Deepgram · Groq LLM · SerpApi</p>
                  </div>
                </div>
              </div>

              {report.fact_check?.available ? (
                <div className="space-y-3">
                  <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                    <span className="text-xs font-semibold text-(--primary)/70">Overall Result:</span>
                    <span className={`text-sm font-black ${
                      report.fact_check.overall_result?.status?.startsWith("MOSTLY SUPPORTED")
                        ? "text-emerald-700"
                        : report.fact_check.overall_result?.status?.startsWith("MOSTLY REFUTED")
                        ? "text-red-600"
                        : "text-amber-600"
                    }`}>
                      {report.fact_check.overall_result?.status ?? "Unknown"}
                    </span>
                  </div>
                  <div className="flex justify-between items-center py-2 border-b border-(--primary)/5">
                    <span className="text-xs font-semibold text-(--primary)/70">Claims Checked:</span>
                    <span className="text-sm font-bold text-(--primary)">
                      {report.fact_check.overall_result?.claims_checked ?? 0}
                    </span>
                  </div>
                </div>
              ) : (
                <div className="p-4 bg-white/40 rounded-xl text-center border border-white/60">
                  <p className="text-xs font-bold text-(--primary)/50">Not Requested / Not Available</p>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Status Grid */}
        <StatusGrid checks={report.status_checks} />

        {/* Forensic Explanation (inline below module predictions) */}
        <div className="w-full space-y-6">
          <h2 className="text-2xl font-bold text-(--primary)">Forensic Explanation</h2>
          <AIReportExplanation
            content={report.ai_explanation?.content as ReportExplanationContent | undefined}
            status={explanationStatus}
          />

          {report?.explanation?.keyframes?.length > 0 && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
              {report.explanation.keyframes.map((kf: any, idx: number) => (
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

        {/* Fact Verification Details */}
        {report.fact_check && (
          <FactCheckSection factCheck={report.fact_check} />
        )}

        {/* Navigation Buttons (Ignored in PDF) */}
        <div
          className="flex flex-col sm:flex-row justify-center gap-4 pt-6"
          data-html2canvas-ignore
        >
          <button
            onClick={() => handleNavigationAttempt("/")}
            className="cursor-pointer flex items-center justify-center gap-2 px-8 py-4 bg-white/80 backdrop-blur-md text-(--primary) font-bold rounded-sm shadow-lg border border-primary/10 hover:bg-white transition-all"
          >
            <Home size={20} className="text-red-500" />
            Back to Home
          </button>
          <button
            onClick={() => handleNavigationAttempt("/analyze")}
            className="cursor-pointer flex items-center justify-center gap-2 px-8 py-4 bg-white/80 backdrop-blur-md text-(--primary) font-bold rounded-sm shadow-lg border border-primary/10 hover:bg-white transition-all"
          >
            <RefreshCcw size={20} className="text-(--primary)" />
            Analyze Another
          </button>
        </div>
      </main>

      <Footer />

      <ConfirmationModal
        isOpen={showExitModal}
        onClose={() => setShowExitModal(false)}
        onConfirm={confirmExit}
        title="Unsaved Changes"
        message="Are you sure you want to exit without saving results? Your analyzation will be lost."
        confirmText="Exit Without Saving"
        cancelText="Stay & Save"
      />
    </div>
  );
}

export default function ResultsPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen flex items-center justify-center bg-background">
        <Loader2 className="animate-spin w-12 h-12 text-(--primary)" />
      </div>
    }>
      <ResultsContent />
    </Suspense>
  );
}
