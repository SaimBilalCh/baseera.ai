/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import Image from "next/image";
import { useState, useEffect, useRef, useCallback } from "react";
import { useRouter } from "next/navigation";
import {
  Link as LinkIcon,
  Upload,
  BrainCircuit,
  Zap,
  ShieldCheck,
  Loader2,
  CheckCircle2,
  FileVideo,
  FileAudio,
  X,
  Volume2,
  Video,
  FileText,
  Layers,
  Check,
} from "lucide-react";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { toast } from "sonner";
import { useAuth } from "@/components/AuthProvider";
import { fetchApi } from "@/lib/api";

type AnalysisType = "audio" | "visual" | "fact_check" | "overall";

function buildAudioExplanation(audioModule: any): string {
  const prediction = String(audioModule?.prediction ?? "Uncertain");
  const duration = audioModule?.metadata?.duration;
  const conf = Number(audioModule?.confidence ?? 0);
  const short = (audioModule?.flags ?? []).includes("short_audio_warning");
  const conflicting = Boolean(audioModule?.metadata?.conflicting_windows);
  const counts = audioModule?.metadata?.window_verdict_counts ?? {};
  const nAuthentic = Number(counts.authentic ?? 0);
  const nManipulated = Number(counts.manipulated ?? 0);
  const hasMajority = prediction !== "Uncertain";

  if (conflicting && hasMajority) {
    const total = nAuthentic + nManipulated;
    const winPhrase =
      prediction === "Likely Manipulated"
        ? `${nManipulated} of ${total} segments showed strong signs of manipulation`
        : `${nAuthentic} of ${total} segments appeared natural`;
    const losePhrase =
      prediction === "Likely Manipulated"
        ? `${nAuthentic} appeared natural`
        : `${nManipulated} showed strong signs of manipulation`;
    return (
      `We ran our second model, Spectra-AASIST3, on the audio track extracted from the video. ` +
      `${winPhrase} while ${losePhrase}. The majority signal is ${prediction === "Likely Manipulated" ? "manipulated audio" : "authentic audio"}, ` +
      `but because the segments disagreed, we reduced our confidence in the audio verdict and did not let this ` +
      `override the visual analysis.`
    );
  }

  if (conflicting) {
    return (
      `We ran our second model, Spectra-AASIST3, on the audio track extracted from the video. ` +
      `The audio model found conflicting evidence across the clip's segments — some segments appeared natural while ` +
      `others showed strong signs of manipulation — so we could not reach a confident audio verdict, and we did not ` +
      `factor audio into the final decision.`
    );
  }

  let verdictPhrase: string;
  if (prediction === "Likely Manipulated") {
    verdictPhrase = `the audio model detected strong signs that the speech/voice in this clip was artificially generated or manipulated (confidence ~${(conf * 100).toFixed(0)}%).`;
  } else if (prediction === "Likely Authentic") {
    verdictPhrase = `the audio model found no strong signs of manipulation in the speech/voice (confidence ~${(conf * 100).toFixed(0)}%).`;
  } else {
    verdictPhrase = "the audio model could not reach a confident verdict about the speech/voice in this clip.";
  }

  const lengthNote = short
    ? " Because the audio clip was short, we reduced our confidence in this audio verdict."
    : duration
    ? ` This is based on ~${duration}s of audio across windows spanning the whole clip.`
    : "";

  return (
    `We ran our second model, Spectra-AASIST3, on the audio track extracted from the video. ` +
    `It applies pre-emphasis to the waveform and analyzes the acoustic/speech characteristics to decide whether the voice is real or AI-generated. ` +
    `In this clip, ${verdictPhrase}${lengthNote}`
  );
}

interface HighlightCardProps {
  icon: React.ElementType;
  title: string;
  description: string;
}

function HighlightCard({ icon: Icon, title, description }: HighlightCardProps) {
  return (
    <div className="flex flex-col items-center p-8 rounded-sm backdrop-blur-md shadow-sm border border-white/20 text-center space-y-4 text-(--foreground)">
      <div className="text-(--foreground)/80">
        <Icon size={48} strokeWidth={1.5} />
      </div>
      <div>
        <h3 className="text-xl font-bold">{title}</h3>
        <p className="text-(--foreground)/60 font-medium text-sm">{description}</p>
      </div>
    </div>
  );
}

export default function AnalyzePage() {
  const [selectedAnalyses, setSelectedAnalyses] = useState<AnalysisType[]>(["overall"]);
  const [inputMode, setInputMode] = useState<"url" | "upload">("url");
  const [url, setUrl] = useState("");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [phase, setPhase] = useState<"idle" | "analyzing">("idle");
  const [progress, setProgress] = useState(0);
  const [displayProgress, setDisplayProgress] = useState(0);
  const [report, setReport] = useState<any>(null);
  const [currentStep, setCurrentStep] = useState("Preparing analysis");
  const [elapsedSeconds, setElapsedSeconds] = useState(0);
  const [thumbnailUrl, setThumbnailUrl] = useState<string | null>(null);
  const [progressKey, setProgressKey] = useState<string>("");
  const [analysisStatus, setAnalysisStatus] = useState({
    video_fetch_preprocess: false,
    visual_detection: false,
    fact_check: false,
    report_generation: false,
  });
  const [audioModule, setAudioModule] = useState<any>(null);

  const router = useRouter();
  const { user, loading: authLoading } = useAuth();

  // Redirect unauthenticated users to the login page. The service requires
  // being logged in to run an analysis.
  useEffect(() => {
    if (!authLoading && !user) {
      router.replace("/login");
    }
  }, [authLoading, user, router]);

  // Helper logic for card selection
  const handleCardToggle = (type: AnalysisType) => {
    if (type === "overall") {
      setSelectedAnalyses(["overall"]);
      return;
    }

    let updated = selectedAnalyses.filter((t) => t !== "overall");
    if (updated.includes(type)) {
      updated = updated.filter((t) => t !== type);
    } else {
      updated.push(type);
    }

    if (updated.length === 0) {
      // Don't leave empty, default to overall if deselected all
      setSelectedAnalyses(["overall"]);
    } else {
      setSelectedAnalyses(updated);
    }
  };

  const isAudioSelected = selectedAnalyses.includes("audio") || selectedAnalyses.includes("overall");
  const isVisualSelected = selectedAnalyses.includes("visual") || selectedAnalyses.includes("overall");
  const isFactCheckSelected = selectedAnalyses.includes("fact_check") || selectedAnalyses.includes("overall");
  // Fact verification transcribes speech, so audio files are acceptable when
  // fact check (or audio/overall) is selected.
  const isTranscriptionSelected = isAudioSelected || isFactCheckSelected;

  // Actual analysis progress via native WebSocket streaming
  useEffect(() => {
    if (phase !== "analyzing" || !progressKey) return;

    let ws: WebSocket | null = null;
    let closed = false;
    let retries = 0;
    const MAX_RETRIES = 5;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;

    const connect = () => {
      if (closed) return;
      try {
        // Use 127.0.0.1, not localhost: the backend listens on IPv4 only, and the
        // browser resolves localhost to ::1 (IPv6) first, which has no listener
        // and makes the progress WebSocket fail to connect.
        ws = new WebSocket(`ws://127.0.0.1:8000/ws/progress?progress_key=${encodeURIComponent(progressKey)}`);
      } catch {
        return;
      }

      ws.onopen = () => {
        retries = 0;
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          if (data.type === "progress") {
            setProgress(data.progress || 0);
            if (data.currentStep) setCurrentStep(data.currentStep);
            if (typeof data.elapsed_seconds === "number") setElapsedSeconds(data.elapsed_seconds);
            if (data.status) setAnalysisStatus(data.status);
            if (data.thumbnail_url) setThumbnailUrl(data.thumbnail_url);
          } else if (data.type === "audio_result") {
            // `module` carries the audio result; on error/no-audio the module
            // is omitted, so fall back to a sentinel to let the flow complete.
            setAudioModule(data.module ?? { available: false });
          }
        } catch (e) {
          console.error("WebSocket message parse error", e);
        }
      };

      ws.onclose = () => {
        // Auto-reconnect on a transient failure (e.g. backend restarting) until
        // the analysis completes or the retry budget is exhausted.
        if (!closed && retries < MAX_RETRIES) {
          retries += 1;
          reconnectTimer = setTimeout(connect, 500 * retries);
        }
      };

      ws.onerror = () => {
        if (!closed) {
          // onerror is followed by onclose; close now so onclose runs the
          // reconnect logic instead of leaving a dangling socket.
          ws?.close();
        }
      };
    };

    connect();

    return () => {
      closed = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, [phase, progressKey]);

  useEffect(() => {
    if (report) {
      setProgress(100);
    }
  }, [report]);

  useEffect(() => {
    const timer = setInterval(() => {
      setDisplayProgress((current) => {
        if (current >= progress) {
          return current;
        }
        const delta = progress - current;
        const step = delta > 10 ? 4 : delta > 4 ? 2 : 1;
        return Math.min(current + step, progress);
      });
    }, 90);

    return () => clearInterval(timer);
  }, [progress]);

  // Handle Redirection when complete
  useEffect(() => {
    const audioRequested =
      selectedAnalyses.includes("audio") || selectedAnalyses.includes("overall");
    const reportReady = Boolean(report);
    const audioReady = !audioRequested || audioModule !== null;

    if (progress === 100 && reportReady && audioReady) {
      const redirect = async () => {
        // Merge the streamed audio module into the report so the results page
        // receives a complete (visual + audio) payload.
        let finalReport = report;
        if (audioModule && report?.modules) {
          const audioDesc = buildAudioExplanation(audioModule);
          finalReport = {
            ...report,
            modules: { ...report.modules, audio_spectra: audioModule },
            explanation: {
              ...(report.explanation ?? {}),
              text: `${report.explanation?.text ?? ""}\n\n#### Audio Forensics\n${audioDesc}`,
            },
          };
        }
        await new Promise((resolve) => setTimeout(resolve, 800));
        localStorage.setItem("latest_report", JSON.stringify(finalReport));
        router.push(`/results?jobId=${finalReport?.job_id}`);
      };
      redirect();
    }
  }, [progress, report, audioModule, selectedAnalyses, router]);

  const handleAnalyze = async () => {
    if (!url) return;
    if (selectedAnalyses.length === 0) {
      toast.error("Please select at least one analysis type.");
      return;
    }

    setPhase("analyzing");
    setProgress(0);
    setDisplayProgress(0);
    setElapsedSeconds(0);
    setReport(null);
    setAudioModule(null);
    setCurrentStep("Preparing analysis");
    setProgressKey(url);
    setAnalysisStatus({
      video_fetch_preprocess: false,
      visual_detection: false,
      fact_check: false,
      report_generation: false,
    });

    try {
      const response = await fetchApi("/analyze", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ 
          url,
          user_id: user?.uid,
          analyses: selectedAnalyses
        }),
      });

      if (!response.ok) {
        let detail = `Request failed (${response.status})`;
        try {
          const errorBody = await response.json();
          if (Array.isArray(errorBody?.detail)) {
            detail = errorBody.detail
              .map((e: any) => (typeof e === "string" ? e : e.msg || JSON.stringify(e)))
              .join("; ");
          } else if (typeof errorBody?.detail === "string") {
            detail = errorBody.detail;
          } else if (errorBody?.detail) {
            detail = JSON.stringify(errorBody.detail);
          } else if (typeof errorBody?.message === "string") {
            detail = errorBody.message;
          } else {
            detail = JSON.stringify(errorBody);
          }
        } catch {
          // Fallback to generic detail if response body is not JSON.
        }
        throw new Error(detail);
      }

      const data = await response.json();
      setReport(data);
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : "Error analyzing video. Please check the backend connection.";
      toast.error(message);
      setPhase("idle");
    }
  };

  const handleUpload = async () => {
    if (!selectedFile) return;
    if (selectedAnalyses.length === 0) {
      toast.error("Please select at least one analysis type.");
      return;
    }

    const key = `upload_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;
    setProgressKey(key);
    setPhase("analyzing");
    setProgress(0);
    setDisplayProgress(0);
    setElapsedSeconds(0);
    setReport(null);
    setAudioModule(null);
    setCurrentStep("Preparing analysis");
    setAnalysisStatus({
      video_fetch_preprocess: false,
      visual_detection: false,
      fact_check: false,
      report_generation: false,
    });

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      formData.append("upload_key", key);
      formData.append("analyses", JSON.stringify(selectedAnalyses));
      if (user?.uid) formData.append("user_id", user.uid);

      const response = await fetchApi("/analyze-upload", {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        let detail = `Request failed (${response.status})`;
        try {
          const errorBody = await response.json();
          if (Array.isArray(errorBody?.detail)) {
            detail = errorBody.detail
              .map((e: any) => (typeof e === "string" ? e : e.msg || JSON.stringify(e)))
              .join("; ");
          } else if (typeof errorBody?.detail === "string") {
            detail = errorBody.detail;
          } else if (errorBody?.detail) {
            detail = JSON.stringify(errorBody.detail);
          } else {
            detail = JSON.stringify(errorBody);
          }
        } catch {}
        throw new Error(detail);
      }

      const data = await response.json();
      setReport(data);
    } catch (error) {
      const message =
        error instanceof Error
          ? error.message
          : "Error analyzing file. Please check the backend connection.";
      toast.error(message);
      setPhase("idle");
    }
  };

  const onFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      const isAudio = file.type.startsWith("audio/");
      const isVideo = file.type.startsWith("video/");

      if (!isAudio && !isVideo) {
        toast.error("Please select an audio or video file.");
        return;
      }

      if (isAudio && !isTranscriptionSelected && isVisualSelected) {
        toast.error("Audio-only files cannot be analyzed with Visual Deepfake selection alone.");
        return;
      }

      setSelectedFile(file);
    }
  };

  const onDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) {
      const isAudio = file.type.startsWith("audio/");
      const isVideo = file.type.startsWith("video/");

      if (!isAudio && !isVideo) {
        toast.error("Please select an audio or video file.");
        return;
      }

      if (isAudio && !isTranscriptionSelected && isVisualSelected) {
        toast.error("Audio-only files cannot be analyzed with Visual Deepfake selection alone.");
        return;
      }

      setSelectedFile(file);
    }
  }, [isTranscriptionSelected, isVisualSelected]);

  if (phase === "analyzing") {
    const stageItems = [
      { id: "video_fetch_preprocess", label: "Media fetching & pre-processing" },
      { id: "visual_detection", label: "Detector execution (Spectra-AASIST3 / DINOv2)" },
      ...(isFactCheckSelected
        ? [{ id: "fact_check", label: "Fact verification (transcribe → search → verify)" }]
        : []),
      { id: "report_generation", label: "Forensic report generation" },
    ] as const;

    const completedStages = stageItems.filter(
      (item) => analysisStatus[item.id as keyof typeof analysisStatus],
    ).length;
    const totalStages = stageItems.length;
    const estimatedTotalSeconds =
      displayProgress > 0 ? Math.round((elapsedSeconds * 100) / displayProgress) : 0;
    const etaSeconds = Math.max(estimatedTotalSeconds - elapsedSeconds, 0);
    const formatMMSS = (total: number) => {
      const mm = Math.floor(total / 60);
      const ss = total % 60;
      return `${String(mm).padStart(2, "0")}:${String(ss).padStart(2, "0")}`;
    };

    return (
      <div className="mt-15 min-h-screen font-sans flex flex-col">
        <main className="flex-1 max-w-5xl mx-auto w-full px-6 py-8 flex flex-col items-center space-y-12">
          <div className="text-center space-y-2">
            <h1 className="text-5xl font-bold text-(--foreground) tracking-tight">
              Analyzing Media...
            </h1>
          </div>

          {/* Video Preview Aspect */}
          <div className="w-full max-w-lg aspect-video relative rounded-sm overflow-hidden shadow-sm border-4 border-white/50 bg-slate-800">
            <Image
                      src={thumbnailUrl ? `http://127.0.0.1:8000${thumbnailUrl}` : "/video-placeholder.png"}
              alt="Analyzing Media"
              fill
              className="object-cover opacity-90"
              unoptimized
            />
          </div>

          {/* Progress Bar */}
          <div className="w-full space-y-4">
            <div className="flex items-center gap-6">
              <div className="flex-1 h-3 bg-white/40 rounded-full overflow-hidden shadow-inner border border-white/20">
                <div
                  className="h-full bg-(--primary) transition-all duration-500 ease-out shadow-[0_0_15px_rgba(55,50,116,0.3)]"
                  style={{ width: `${displayProgress}%` }}
                />
              </div>
              <span className="text-(--foreground) font-black text-3xl tabular-nums">
                {displayProgress}%
              </span>
            </div>
            <div className="rounded-2xl border border-white/25 bg-white/35 px-5 py-4 shadow-sm">
              <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
                <div>
                  <p className="text-xs font-bold uppercase tracking-[0.24em] text-(--foreground)/45">
                    Current Step
                  </p>
                  <p className="mt-1 text-lg font-bold text-(--foreground)">
                    {currentStep}
                  </p>
                </div>
                <div className="text-sm font-bold text-(--foreground)/65">
                  {completedStages} of {totalStages} stages completed
                </div>
              </div>
              <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-sm font-bold text-(--foreground)/70">
                <span>Elapsed: {formatMMSS(elapsedSeconds)}</span>
                <span>Estimated time remaining: {displayProgress >= 100 ? "00:00" : formatMMSS(etaSeconds)}</span>
              </div>
            </div>
          </div>

          {/* Status & Checklist */}
          <div className="w-full space-y-8 text-center">
            <div className="space-y-3">
              <h2 className="text-3xl font-bold text-(--foreground)">
                Running selected detection modules...
              </h2>
              <p className="text-(--foreground)/60 font-medium">
                Our AI is performing multi-layered forensic analysis.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-x-32 gap-y-6 max-w-4xl mx-auto text-left">
              {stageItems.map((item) => (
                <div key={item.id} className="flex items-center gap-4 group">
                  <div
                    className={`w-7 h-7 rounded-sm border-2 flex items-center justify-center transition-all duration-300 ${analysisStatus[item.id as keyof typeof analysisStatus]
                      ? "bg-(--primary) border-(--primary) shadow-sm shadow-(--primary)/20 scale-110"
                      : "border-(--primary)/20 bg-white/30 group-hover:border-(--primary)/40"
                      }`}
                  >
                    {analysisStatus[item.id as keyof typeof analysisStatus] && (
                      <CheckCircle2 className="text-white w-5 h-5 animate-in zoom-in-50 duration-300" />
                    )}
                  </div>
                  <span
                    className={`font-bold transition-colors duration-300 ${analysisStatus[item.id as keyof typeof analysisStatus]
                      ? "text-(--foreground)"
                      : "text-(--foreground)/30"
                      }`}
                  >
                    {item.label}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <button
            onClick={() => setPhase("idle")}
            className="cursor-pointer mt-8 px-12 py-5 bg-white/50 backdrop-blur-md text-(--foreground) font-black rounded-sm border-2 border-(--primary)/10 hover:bg-white/80 hover:border-(--primary)/20 transition-all text-sm uppercase tracking-widest shadow-sm active:scale-95"
          >
            Cancel Analysis
          </button>
        </main>
      </div>
    );
  }

  // While auth is still resolving, block the page content to avoid a flash
  // before redirecting unauthenticated users to the login page.
  if (authLoading) {
    return (
      <div className="min-h-screen font-sans flex items-center justify-center">
        <div className="flex flex-col items-center gap-3 text-(--foreground)/70">
          <Loader2 className="w-8 h-8 animate-spin" />
          <p className="text-sm font-semibold">Loading...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen font-sans flex flex-col">
      <Navbar />

      <main className="flex-1 flex flex-col items-center justify-center px-6 py-16 space-y-12 max-w-6xl mx-auto w-full">
        <div className="text-center space-y-4 max-w-3xl">
          <h1 className="text-3xl md:text-5xl font-bold text-(--foreground) leading-tight mt-15">
            Unmask the Truth in Media
          </h1>
          <p className="text-sm md:text-base text-(--foreground)/70 font-medium">
            Select your analysis preference and analyze social media URLs or uploaded media files.
          </p>
        </div>

        {/* 1. Selection Section: What do you want to analyze? */}
        <div className="w-full space-y-4">
          <h2 className="text-xl md:text-2xl font-bold text-(--foreground) text-left">
            What do you want to analyze?
          </h2>
          <p className="text-sm text-(--foreground)/60 text-left font-medium">
            Select at least one analysis type before starting.
          </p>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {/* Card 1: Overall Analysis */}
            <div
              onClick={() => handleCardToggle("overall")}
              className={`relative cursor-pointer p-6 rounded-2xl border-2 transition-all duration-300 flex flex-col justify-between space-y-4 ${
                selectedAnalyses.includes("overall")
                  ? "bg-white/40 border-(--primary) shadow-xl shadow-(--primary)/10 -translate-y-1"
                  : "glass-panel glass-panel-hover"
              }`}
            >
              <div className="flex items-center justify-between">
                <div className={`p-3 rounded-xl ${selectedAnalyses.includes("overall") ? "bg-(--primary) text-white" : "bg-(--primary)/10 text-(--primary)"}`}>
                  <Layers size={24} />
                </div>
                {selectedAnalyses.includes("overall") && (
                  <div className="w-6 h-6 rounded-full bg-(--primary) text-white flex items-center justify-center shadow-md">
                    <Check size={14} strokeWidth={3} />
                  </div>
                )}
              </div>
              <div>
                <h3 className="font-bold text-lg text-(--primary)">Overall Analysis</h3>
                <p className="text-xs text-(--primary)/70 mt-1 font-medium leading-relaxed">
                  Run all currently available visual, audio, and fact check modules automatically.
                </p>
              </div>
            </div>

            {/* Visual Deepfake */}
            <div
              onClick={() => handleCardToggle("visual")}
              className={`relative cursor-pointer p-6 rounded-2xl border-2 transition-all duration-300 flex flex-col justify-between space-y-4 ${
                selectedAnalyses.includes("visual")
                  ? "bg-white/40 border-(--primary) shadow-xl shadow-(--primary)/10 -translate-y-1"
                  : "glass-panel glass-panel-hover"
              }`}
            >
              <div className="flex items-center justify-between">
                <div className={`p-3 rounded-xl ${selectedAnalyses.includes("visual") ? "bg-(--primary) text-white" : "bg-(--primary)/10 text-(--primary)"}`}>
                  <Video size={24} />
                </div>
                {selectedAnalyses.includes("visual") && (
                  <div className="w-6 h-6 rounded-full bg-(--primary) text-white flex items-center justify-center shadow-md">
                    <Check size={14} strokeWidth={3} />
                  </div>
                )}
              </div>
              <div>
                <h3 className="font-bold text-lg text-(--primary)">Visual Deepfake</h3>
                <p className="text-xs text-(--primary)/70 mt-1 font-medium leading-relaxed">
                  Analyze video frames for AI scene generation and facial manipulation.
                </p>
              </div>
            </div>

            {/* Audio Deepfake */}
            <div
              onClick={() => handleCardToggle("audio")}
              className={`relative cursor-pointer p-6 rounded-2xl border-2 transition-all duration-300 flex flex-col justify-between space-y-4 ${
                selectedAnalyses.includes("audio")
                  ? "bg-white/40 border-(--primary) shadow-xl shadow-(--primary)/10 -translate-y-1"
                  : "glass-panel glass-panel-hover"
              }`}
            >
              <div className="flex items-center justify-between">
                <div className={`p-3 rounded-xl ${selectedAnalyses.includes("audio") ? "bg-(--primary) text-white" : "bg-(--primary)/10 text-(--primary)"}`}>
                  <Volume2 size={24} />
                </div>
                {selectedAnalyses.includes("audio") && (
                  <div className="w-6 h-6 rounded-full bg-(--primary) text-white flex items-center justify-center shadow-md">
                    <Check size={14} strokeWidth={3} />
                  </div>
                )}
              </div>
              <div>
                <h3 className="font-bold text-lg text-(--primary)">Audio Deepfake</h3>
                <p className="text-xs text-(--primary)/70 mt-1 font-medium leading-relaxed">
                  Detect AI-generated or synthetic voice patterns using Spectra-AASIST3.
                </p>
              </div>
            </div>

            {/* Fact Check */}
            <div
              onClick={() => handleCardToggle("fact_check")}
              className={`relative cursor-pointer p-6 rounded-2xl border-2 transition-all duration-300 flex flex-col justify-between space-y-4 ${
                selectedAnalyses.includes("fact_check")
                  ? "bg-white/40 border-(--primary) shadow-xl shadow-(--primary)/10 -translate-y-1"
                  : "glass-panel glass-panel-hover"
              }`}
            >
              <div className="flex items-center justify-between">
                <div className={`p-3 rounded-xl ${selectedAnalyses.includes("fact_check") ? "bg-(--primary) text-white" : "bg-(--primary)/10 text-(--primary)"}`}>
                  <FileText size={24} />
                </div>
                {selectedAnalyses.includes("fact_check") && (
                  <div className="w-6 h-6 rounded-full bg-(--primary) text-white flex items-center justify-center shadow-md">
                    <Check size={14} strokeWidth={3} />
                  </div>
                )}
              </div>
              <div>
                <h3 className="font-bold text-lg text-(--primary)">Fact Check</h3>
                <p className="text-xs text-(--primary)/70 mt-1 font-medium leading-relaxed">
                  Transcribe speech and verify factual claims against live web sources.
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* 2. Input Section */}
        <div className="w-full max-w-4xl space-y-4">
          {/* Tab Toggle */}
          <div className="flex border border-white/60 rounded-2xl overflow-hidden bg-white/40 p-1.5 backdrop-blur-md shadow-sm">
            <button
              onClick={() => setInputMode("url")}
              className={`flex-1 flex items-center justify-center gap-2 py-3 rounded-xl text-sm font-bold transition-all cursor-pointer ${
                inputMode === "url"
                  ? "bg-(--primary) text-white shadow-md shadow-(--primary)/20"
                  : "text-(--primary)/70 hover:text-(--primary) hover:bg-white/50"
              }`}
            >
              <LinkIcon size={18} />
              Paste Video URL
            </button>
            <button
              onClick={() => setInputMode("upload")}
              className={`flex-1 flex items-center justify-center gap-2 py-3 rounded-xl text-sm font-bold transition-all cursor-pointer ${
                inputMode === "upload"
                  ? "bg-(--primary) text-white shadow-md shadow-(--primary)/20"
                  : "text-(--primary)/70 hover:text-(--primary) hover:bg-white/50"
              }`}
            >
              <Upload size={18} />
              Upload File ({isTranscriptionSelected ? "Audio or Video" : "Video Only"})
            </button>
          </div>

          {inputMode === "url" ? (
            <div className="flex items-center w-full p-2 bg-white/70 backdrop-blur-xl rounded-2xl border border-white/80 shadow-lg transition-all">
              <div className="pl-4 text-(--primary)/50">
                <LinkIcon size={22} />
              </div>
              <input
                key="url-input"
                type="text"
                placeholder="Paste video URL (YouTube, Twitter/X, TikTok, Instagram)"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                className="flex-1 px-4 py-3.5 text-(--primary) font-semibold placeholder:text-(--primary)/40 text-base"
                disabled={phase !== "idle"}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && url) handleAnalyze();
                }}
              />
              <button
                onClick={handleAnalyze}
                disabled={phase !== "idle" || !url}
                className="cursor-pointer px-8 py-3.5 bg-(--primary) text-white font-bold rounded-xl shadow-lg shadow-(--primary)/25 hover:bg-(--primary)/90 active:scale-[0.98] transition-all disabled:opacity-50 disabled:scale-100 disabled:cursor-not-allowed flex items-center gap-2 text-sm"
              >
                {phase !== "idle" && <Loader2 className="animate-spin w-4 h-4" />}
                {phase !== "idle" ? "Analyzing..." : "Analyze Media"}
              </button>
            </div>
          ) : (
            <div className="w-full glass-panel rounded-2xl p-6 shadow-lg">
              {selectedFile ? (
                <div className="flex items-center gap-4 p-4 bg-white/80 rounded-xl border border-white/90 shadow-sm">
                  {selectedFile.type.startsWith("audio/") ? (
                    <FileAudio size={36} className="text-(--primary) shrink-0" />
                  ) : (
                    <FileVideo size={36} className="text-(--primary) shrink-0" />
                  )}
                  <div className="flex-1 min-w-0">
                    <p className="font-bold text-(--primary) truncate">{selectedFile.name}</p>
                    <p className="text-xs font-semibold text-(--primary)/60">
                      {(selectedFile.size / (1024 * 1024)).toFixed(2)} MB • {selectedFile.type || "Media file"}
                    </p>
                  </div>
                  <button
                    onClick={() => setSelectedFile(null)}
                    className="cursor-pointer p-2 rounded-lg text-(--primary)/40 hover:text-red-600 hover:bg-red-50 transition-all"
                    title="Remove file"
                  >
                    <X size={20} />
                  </button>
                </div>
              ) : (
                <div
                  onDragOver={(e) => {
                    e.preventDefault();
                    setDragOver(true);
                  }}
                  onDragLeave={() => setDragOver(false)}
                  onDrop={onDrop}
                  onClick={() => fileInputRef.current?.click()}
                  className={`cursor-pointer flex flex-col items-center justify-center p-10 border-2 border-dashed rounded-2xl transition-all ${
                    dragOver
                      ? "border-(--primary) bg-(--primary)/10 scale-[1.01]"
                      : "border-(--primary)/20 hover:border-(--primary)/50 bg-white/40 hover:bg-white/60"
                  }`}
                >
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept={isTranscriptionSelected ? "video/*,audio/*" : "video/*"}
                    className="hidden"
                    onChange={onFileChange}
                  />
                  <div className="w-16 h-16 rounded-2xl bg-(--primary)/10 text-(--primary) flex items-center justify-center mb-4">
                    <Upload size={32} />
                  </div>
                  <p className="text-base font-bold text-(--primary) text-center">
                    Drag and drop your media file here, or <span className="underline">browse</span>
                  </p>
                  <p className="text-xs font-medium text-(--primary)/60 mt-1">
                    Supports MP4, MOV, AVI, MP3, WAV up to 100MB
                  </p>
                </div>
              )}

              {selectedFile && (
                <div className="mt-4 flex justify-end">
                  <button
                    onClick={handleUpload}
                    disabled={phase !== "idle"}
                    className="cursor-pointer px-8 py-3.5 bg-(--primary) text-white font-bold rounded-xl shadow-lg shadow-(--primary)/25 hover:bg-(--primary)/90 active:scale-[0.98] transition-all disabled:opacity-50 flex items-center gap-2 text-sm"
                  >
                    {phase !== "idle" && <Loader2 className="animate-spin w-4 h-4" />}
                    {phase !== "idle" ? "Analyzing File..." : "Analyze Uploaded File"}
                  </button>
                </div>
              )}
            </div>
          )}
        </div>

        {/* Highlights section */}

        {/* Highlights section */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-8 w-full max-w-6xl">
          <HighlightCard
            icon={BrainCircuit}
            title="Modular AI Architecture"
            description="Select and execute precise forensic models."
          />
          <HighlightCard
            icon={Zap}
            title="Fast Result"
            description="Get qualitative verdicts in seconds."
          />
          <HighlightCard
            icon={ShieldCheck}
            title="Privacy Focused"
            description="Your media data remains safe & confidential."
          />
        </div>
      </main>
      <Footer />
    </div>
  );
}
