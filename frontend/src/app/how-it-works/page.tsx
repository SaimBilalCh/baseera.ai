"use client";

import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import {
  AlertTriangle,
  EyeOff,
  Globe2,
  HelpCircle,
  Smartphone,
  RefreshCcw,
  FileQuestion,
  MonitorX,
  Layers,
  Cpu,
  MessageSquare,
  Layout,
  Shield,
  BarChart,
} from "lucide-react";

export default function HowItWorks() {
  const limitations = [
    {
      icon: EyeOff,
      title: "Unimodal Detection",
      description:
        "Most prior systems focus only on visual or audio features, ignoring the correlation between the two.",
    },
    {
      icon: Globe2,
      title: "Poor Generalization",
      description:
        "Models trained on specific datasets vary and often fail on unseen data, real-world noise, or compressed videos.",
    },
    {
      icon: HelpCircle,
      title: "Lack of Explainability",
      description:
        "Earlier works do not explain why a video was classified as fake, making results difficult to interpret or trust.",
    },
    {
      icon: Smartphone,
      title: "Weak Real-World Performance",
      description:
        "Many academic models are not optimized for short, low-quality social media clips where most fake content circulates.",
    },
    {
      icon: RefreshCcw,
      title: "No Synchronization Check",
      description:
        "Lip-sync mismatches between audio and video, a strong deepfake indicator, are often ignored.",
    },
    {
      icon: FileQuestion,
      title: "No Metadata Analysis",
      description:
        "Older systems rarely verify file origins or metadata consistency to detect manipulation traces.",
    },
    {
      icon: MonitorX,
      title: "Limited Deployment",
      description:
        "Existing methods lack a complete, user-friendly web interface for real-world usage.",
    },
  ];

  const objectives = [
    {
      icon: Layers,
      title: "Multimodal Detection",
      description:
        "Combines visual and audio analysis pipelines to detect deepfakes with higher accuracy and robustness.",
    },
    {
      icon: Cpu,
      title: "Robust Preprocessing",
      description:
        "Applies advanced preprocessing techniques to handle compression, noise, and low-quality videos for reliable detection.",
    },
    {
      icon: Layers,
      title: "Hybrid Strategy",
      description:
        "Integrates multiple detection methods, including visual, audio, and synchronization checks, to improve overall performance.",
    },
    {
      icon: MessageSquare,
      title: "Explainable AI",
      description:
        "Provides visual heatmaps and confidence scores to explain why a video is flagged, enhancing trust and interpretability.",
    },
    {
      icon: Layout,
      title: "User-Friendly Interface",
      description:
        "Offers a web-based platform for easy upload, analysis, and report generation, making deepfake detection accessible to non-experts.",
    },
    {
      icon: Shield,
      title: "Ethical & Secure",
      description:
        "Ensures user data privacy and adheres to ethical guidelines in AI deployment, fostering responsible use of deepfake detection technology.",
    },
    {
      icon: BarChart,
      title: "Rigorous Evaluation",
      description:
        "Conducts extensive testing on diverse datasets and real-world scenarios to validate the system's effectiveness and reliability.",
    },
  ];

  return (
    <div className="relative min-h-screen font-sans selection:bg-(--primary)/30 selection:text-white">
      <Navbar />

      <main className="relative z-10 flex flex-col items-center pt-28 pb-20 px-4 sm:px-6 max-w-7xl mx-auto w-full">
        {/* Hero Section */}
        <section className="max-w-4xl mx-auto text-center space-y-6 animate-in fade-in slide-in-from-bottom-6 duration-700 mb-20">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/60 backdrop-blur-md border border-white/80 text-(--primary) text-xs font-bold tracking-wide shadow-xs">
            <AlertTriangle size={15} className="text-amber-600" />
            <span>The Deepfake Threat</span>
          </div>
          <h1 className="text-4xl sm:text-6xl font-bold tracking-tight text-(--primary) leading-tight">
            How Baseera AI Works
          </h1>
          <p className="text-base sm:text-lg text-(--primary)/80 leading-relaxed max-w-2xl mx-auto font-medium">
            Bridging the critical gap between deepfake detection and explainability with multi-layered artificial intelligence.
          </p>
        </section>

        {/* Problem Statement */}
        <section className="w-full grid grid-cols-1 lg:grid-cols-2 gap-12 items-start mb-24">
          <div className="space-y-6 glass-panel p-8 sm:p-10 rounded-3xl border border-white/80 shadow-xl">
            <h2 className="text-2xl sm:text-4xl font-extrabold text-(--primary) tracking-tight">
              The Forensic Challenge
            </h2>
            <div className="space-y-4 text-(--primary)/80 text-base leading-relaxed font-medium">
              <p>
                Existing detection systems focus primarily on either visual or audio clues alone. They often fail under real-world conditions like compression, noise, or unseen manipulation techniques common on social platforms.
              </p>
              <p>
                Moreover, standard detectors offer only binary outputs without explaining <span className="font-bold text-(--primary) underline">why</span> a decision was reached, limiting confidence and legal/journalistic utility.
              </p>
            </div>
            <div className="pt-2">
              <div className="p-4 bg-amber-500/10 border border-amber-500/20 rounded-2xl">
                <h4 className="flex items-center gap-2 text-amber-800 font-bold mb-1.5 text-sm">
                  <AlertTriangle size={18} />
                  Research Gap & Solution
                </h4>
                <p className="text-amber-900/80 text-xs sm:text-sm font-medium leading-relaxed">
                  Baseera addresses this with a multimodal system analyzing visual geometry, audio speech features, and live fact-checking claims to provide verifiable forensic evidence.
                </p>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {limitations.map((item, idx) => (
              <div
                key={idx}
                className="p-5 rounded-2xl glass-panel glass-panel-hover flex flex-col justify-between"
              >
                <div className="w-10 h-10 rounded-xl bg-(--primary)/10 flex items-center justify-center text-(--primary) mb-3 shrink-0">
                  <item.icon size={20} />
                </div>
                <div>
                  <h3 className="font-bold text-(--primary) text-base mb-1">{item.title}</h3>
                  <p className="text-xs text-(--primary)/70 font-medium leading-relaxed">
                    {item.description}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Objectives Section */}
        <section className="w-full space-y-12">
          <div className="text-center space-y-3 max-w-2xl mx-auto">
            <h2 className="text-3xl sm:text-4xl font-bold text-(--primary) tracking-tight">
              Our Architecture & Core Objectives
            </h2>
            <p className="text-sm sm:text-base text-(--primary)/75 font-medium">
              Comprehensive detection pipeline built for production-grade forensic analysis.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {objectives.map((obj, idx) => (
              <div
                key={idx}
                className="glass-panel glass-panel-hover p-6 sm:p-8 rounded-2xl flex flex-col justify-between relative overflow-hidden group"
              >
                <div className="absolute top-0 right-0 p-4 opacity-5 text-(--primary) group-hover:scale-110 transition-transform">
                  <obj.icon size={100} />
                </div>
                <div className="relative z-10 space-y-4">
                  <div className="w-12 h-12 rounded-xl bg-(--primary) text-white flex items-center justify-center shadow-md shadow-(--primary)/20">
                    <obj.icon size={22} />
                  </div>
                  <h3 className="text-xl font-bold text-(--primary)">
                    {obj.title}
                  </h3>
                  <p className="text-(--primary)/75 font-medium leading-relaxed text-sm">
                    {obj.description}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}

