"use client";

import {
  ScanEye,
  Bot,
  Activity,
  Waves,
  Presentation,
  Gauge,
  BarChart3,
  ShieldCheck,
  Zap,
} from "lucide-react";

interface FeatureCardProps {
  icon: React.ElementType;
  title: string;
  description: string;
  tag?: string;
  featured?: boolean;
}

function FeatureCard({ icon: Icon, title, description, tag, featured }: FeatureCardProps) {
  return (
    <div
      className={`group relative p-6 sm:p-8 rounded-2xl flex flex-col justify-between ${
        featured
          ? "featured-card md:col-span-2"
          : "card-surface"
      }`}
    >
      <div>
        <div className="flex items-center justify-between mb-6">
          <div
            className={`w-14 h-14 rounded-2xl flex items-center justify-center transition-transform duration-300 group-hover:scale-110 ${
              featured
                ? "bg-(--primary) text-white shadow-lg shadow-(--primary)/30"
                : "bg-(--primary)/12 text-(--primary)"
            }`}
          >
            <Icon size={28} strokeWidth={1.8} />
          </div>
          {tag && (
            <span className="text-[11px] font-bold uppercase tracking-wider px-3 py-1 rounded-full bg-(--primary)/10 text-(--primary) border border-(--primary)/10">
              {tag}
            </span>
          )}
        </div>

        <h3 className="text-xl sm:text-2xl font-bold text-(--primary) tracking-tight mb-3">
          {title}
        </h3>
        <p className="text-(--primary)/75 font-medium leading-relaxed text-sm sm:text-base">
          {description}
        </p>
      </div>

      <div className="pt-6 mt-4 border-t border-(--primary)/8 flex items-center justify-between text-xs font-bold text-(--primary)/50 group-hover:text-(--primary) transition-colors">
        <span>Production Architecture</span>
        <span className="group-hover:translate-x-1 transition-transform">→</span>
      </div>
    </div>
  );
}


export function Features() {
  const detectFeatures = [
    {
      icon: ScanEye,
      title: "Visual Deepfake Analysis",
      description:
        "Detects subtle facial manipulations, synthetic texture artifacts, and frame inconsistencies using DINOv2 AI.",
      tag: "Vision AI",
    },
    {
      icon: Bot,
      title: "Audio Deepfake Forensics",
      description:
        "Analyzes acoustic speech patterns and voice synthesis features with Spectra-AASIST3 to spot synthetic voices.",
      tag: "Audio AI",
    },
    {
      icon: Activity,
      title: "Audio Claim Fact-Check",
      description:
        "Transcribes speech to verify claims against trusted web data sources and cross-reference factual accuracy.",
      tag: "Web Verification",
    },
    {
      icon: ShieldCheck,
      title: "Fact Check & Claim Verification",
      description:
        "Cross-references transcribed speech against trusted web data sources to verify claims and ensure factual accuracy.",
      tag: "Web Verification",
    },
  ];

  const explainFeatures = [
    {
      icon: Presentation,
      title: "Explainable Visual Heatmaps",
      description:
        "Highlights manipulated regions using Grad-CAM heatmaps so you see exactly why a video is flagged.",
    },
    {
      icon: Gauge,
      title: "Confidence Scoring",
      description:
        "Generates transparent probability scores and confidence metrics across visual and audio detectors.",
    },
    {
      icon: BarChart3,
      title: "Forensic PDF Reports",
      description:
        "Generates comprehensive downloadable forensic reports suitable for review, sharing, and documentation.",
    },
  ];

  return (
    <section id="features" className="relative py-20 md:py-32 px-4 sm:px-6 w-full max-w-7xl mx-auto">
      <div className="space-y-16">
        
        {/* Section Header */}
        <div className="text-center space-y-4 max-w-3xl mx-auto">
          <div className="inline-flex items-center gap-2 px-3.5 py-1 rounded-full bg-(--primary)/10 text-(--primary) text-xs font-bold uppercase tracking-widest">
            <Zap size={14} />
            <span>Detection Capabilities</span>
          </div>
          <h2 className="text-3xl sm:text-5xl font-bold text-(--primary) tracking-tight">
            Engineered for Deepfake Forensics
          </h2>
          <p className="text-base sm:text-lg text-(--primary)/70 font-medium">
            Multi-layered analysis pipelines designed to analyze social media videos and detect synthetic media with clarity.
          </p>
        </div>

        {/* Bento Grid Features */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {detectFeatures.map((feature, index) => (
            <FeatureCard key={index} {...feature} />
          ))}
        </div>

        {/* Sub-grid Explainability Features */}
        <div className="pt-8 space-y-6">
          <div className="text-center space-y-2">
            <h3 className="text-2xl font-bold text-(--primary)">Explainability & Transparency</h3>
            <p className="text-sm text-(--primary)/70 font-medium max-w-xl mx-auto">
              We go beyond binary classification to explain the reasoning behind every verdict.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {explainFeatures.map((feature, index) => (
              <FeatureCard key={index} {...feature} />
            ))}
          </div>
        </div>

      </div>
    </section>
  );
}

