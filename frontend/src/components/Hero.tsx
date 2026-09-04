import React from "react";
import Link from "next/link";
import { ArrowRight, ShieldCheck, Play, Sparkles } from "lucide-react";

export default function Hero() {
  return (
    <section className="relative flex flex-col items-center justify-center min-h-[90dvh] px-6 pt-32 pb-16 overflow-hidden">
      <div className="max-w-5xl mx-auto text-center space-y-8 animate-in fade-in slide-in-from-bottom-6 duration-700">
        
        {/* Status / Badge Pill */}
        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/50 backdrop-blur-md border border-white/80 shadow-xs text-(--primary) text-xs font-bold tracking-wide">
          <Sparkles size={14} className="text-(--primary)" />
          <span>Multimodal Deepfake Forensic Engine</span>
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
        </div>

        {/* Hero Title */}
        <h1 className="text-4xl sm:text-5xl md:text-7xl font-bold tracking-tight text-(--foreground) leading-[1.08] max-w-4xl mx-auto">
          Restoring Trust in <br className="hidden sm:inline" />
          <span className="bg-linear-to-r from-(--primary) via-(--primary)/90 to-purple-800 bg-clip-text text-transparent">
            Digital Media
          </span>
        </h1>

        {/* Subtitle / Value Prop (Concise, <20 words per guidelines) */}
        <p className="max-w-2xl mx-auto text-base sm:text-lg text-(--foreground)/80 font-medium leading-relaxed">
          Baseera AI detects and explains visual and audio deepfakes in social media clips, helping you verify truth and preserve digital integrity.
        </p>

        {/* Action Buttons */}
        <div className="pt-4 flex flex-col sm:flex-row items-center justify-center gap-4">
          <Link
            href="/analyze"
            className="group cursor-pointer w-full sm:w-auto inline-flex items-center justify-center gap-2.5 px-8 py-4 font-bold text-white bg-(--primary) rounded-xl active:scale-[0.98] transition-all duration-200 text-base shadow-xl shadow-(--primary)/25 hover:bg-(--primary)/90 hover:shadow-2xl hover:shadow-(--primary)/30"
          >
            <span>Analyze Media Now</span>
            <ArrowRight size={18} className="group-hover:translate-x-1 transition-transform" />
          </Link>

          <Link
            href="/#features"
            className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-7 py-4 font-bold text-(--primary) bg-white/60 backdrop-blur-md border border-white/80 rounded-xl active:scale-[0.98] transition-all duration-200 text-base hover:bg-white/90 hover:border-white shadow-xs"
          >
            <Play size={16} className="fill-current" />
            <span>Explore Platform</span>
          </Link>
        </div>

        {/* Key Features Strip */}
        <div className="pt-12 grid grid-cols-2 md:grid-cols-4 gap-4 max-w-4xl mx-auto border-t border-(--primary)/10 text-left">
          <div className="p-4 rounded-xl bg-white/30 backdrop-blur-sm border border-white/40">
            <p className="text-xs font-bold uppercase text-(--primary)/60 tracking-wider">Visual AI</p>
            <p className="text-sm font-bold text-(--primary) mt-1">DINOv2 & Face Detection</p>
          </div>
          <div className="p-4 rounded-xl bg-white/30 backdrop-blur-sm border border-white/40">
            <p className="text-xs font-bold uppercase text-(--primary)/60 tracking-wider">Audio AI</p>
            <p className="text-sm font-bold text-(--primary) mt-1">Spectra-AASIST3 Model</p>
          </div>
          <div className="p-4 rounded-xl bg-white/30 backdrop-blur-sm border border-white/40">
            <p className="text-xs font-bold uppercase text-(--primary)/60 tracking-wider">Verification</p>
            <p className="text-sm font-bold text-(--primary) mt-1">Automated Fact Check</p>
          </div>
          <div className="p-4 rounded-xl bg-white/30 backdrop-blur-sm border border-white/40">
            <p className="text-xs font-bold uppercase text-(--primary)/60 tracking-wider">Explainability</p>
            <p className="text-sm font-bold text-(--primary) mt-1">Grad-CAM & PDF Reports</p>
          </div>
        </div>
      </div>
    </section>
  );
}