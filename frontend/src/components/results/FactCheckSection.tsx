/* eslint-disable @typescript-eslint/no-explicit-any */
"use client";

import {
  FileText,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  HelpCircle,
  MinusCircle,
  ExternalLink,
  ShieldCheck,
  Newspaper,
  Quote,
  BookOpen,
  ScrollText,
  Landmark,
  Scale,
  Feather,
} from "lucide-react";

const notableTypeMeta: Record<string, { icon: any; label: string; color: string }> = {
  religious_scripture: { icon: BookOpen, label: "Religious Scripture", color: "bg-purple-500/10 text-purple-700 border-purple-500/30" },
  attributed_quote: { icon: Quote, label: "Attributed Quote", color: "bg-blue-500/10 text-blue-700 border-blue-500/30" },
  poetry_literature: { icon: Feather, label: "Poetry / Literature", color: "bg-pink-500/10 text-pink-700 border-pink-500/30" },
  historical_reference: { icon: Landmark, label: "Historical Reference", color: "bg-amber-500/10 text-amber-700 border-amber-500/30" },
  legal_regulatory: { icon: Scale, label: "Legal / Regulatory", color: "bg-teal-500/10 text-teal-700 border-teal-500/30" },
  cultural_proverb: { icon: ScrollText, label: "Cultural Proverb", color: "bg-indigo-500/10 text-indigo-700 border-indigo-500/30" },
  other: { icon: FileText, label: "Other Notable Content", color: "bg-gray-500/10 text-gray-700 border-gray-500/30" },
};

const notableStatusStyles: Record<string, { text: string; badge: string; icon: any; label: string }> = {
  ACCURATE: {
    text: "text-green-700",
    badge: "bg-green-500/10 border-green-500/30 text-green-700",
    icon: CheckCircle2,
    label: "Accurate",
  },
  INACCURATE: {
    text: "text-red-700",
    badge: "bg-red-500/10 border-red-500/30 text-red-700",
    icon: XCircle,
    label: "Inaccurate",
  },
  NEEDS_CONTEXT: {
    text: "text-amber-700",
    badge: "bg-amber-500/10 border-amber-500/30 text-amber-700",
    icon: MinusCircle,
    label: "Needs Context",
  },
  UNVERIFIABLE: {
    text: "text-gray-600",
    badge: "bg-gray-500/10 border-gray-500/30 text-gray-600",
    icon: HelpCircle,
    label: "Unverifiable",
  },
};

const verdictStyles: Record<string, { text: string; badge: string; icon: any; label: string }> = {
  SUPPORTED: {
    text: "text-green-700",
    badge: "bg-green-500/10 border-green-500/30 text-green-700",
    icon: CheckCircle2,
    label: "Supported",
  },
  REFUTED: {
    text: "text-red-700",
    badge: "bg-red-500/10 border-red-500/30 text-red-700",
    icon: XCircle,
    label: "Refuted",
  },
  MIXED: {
    text: "text-amber-700",
    badge: "bg-amber-500/10 border-amber-500/30 text-amber-700",
    icon: MinusCircle,
    label: "Mixed / Partially True",
  },
  UNVERIFIABLE: {
    text: "text-gray-600",
    badge: "bg-gray-500/10 border-gray-500/30 text-gray-600",
    icon: HelpCircle,
    label: "Unverifiable",
  },
};

const overallStyles: Record<string, { text: string; badge: string; icon: any }> = {
  "MOSTLY SUPPORTED": {
    text: "text-green-700",
    badge: "bg-green-500/10 border-green-500/30 text-green-700",
    icon: CheckCircle2,
  },
  "MOSTLY REFUTED": {
    text: "text-red-700",
    badge: "bg-red-500/10 border-red-500/30 text-red-700",
    icon: XCircle,
  },
  "MIXED / PARTIALLY MISLEADING": {
    text: "text-amber-700",
    badge: "bg-amber-500/10 border-amber-500/30 text-amber-700",
    icon: AlertTriangle,
  },
  "INSUFFICIENT EVIDENCE": {
    text: "text-gray-600",
    badge: "bg-gray-500/10 border-gray-500/30 text-gray-600",
    icon: HelpCircle,
  },
  "NO FACT-CHECKABLE CLAIMS": {
    text: "text-gray-600",
    badge: "bg-gray-500/10 border-gray-500/30 text-gray-600",
    icon: MinusCircle,
  },
};

function qualityColor(quality: string) {
  if (quality === "high") return "bg-green-500/15 text-green-700 border-green-500/30";
  if (quality === "low") return "bg-red-500/15 text-red-700 border-red-500/30";
  return "bg-amber-500/15 text-amber-700 border-amber-500/30";
}

function ConfidenceBar({ confidence }: { confidence: number }) {
  const c = Math.max(0, Math.min(100, Number(confidence) || 0));
  const color = c >= 70 ? "bg-green-500" : c >= 40 ? "bg-amber-500" : "bg-gray-400";
  return (
    <div className="flex items-center gap-3">
      <div className="flex-1 h-2 rounded-full bg-white/50 overflow-hidden shadow-inner border border-white/30">
        <div
          className={`h-full ${color} transition-all duration-500`}
          style={{ width: `${c}%` }}
        />
      </div>
      <span className="text-xs font-black tabular-nums text-(--primary)/70">{c}%</span>
    </div>
  );
}

function EvidenceList({ evidence }: { evidence: any[] }) {
  if (!evidence || evidence.length === 0) return null;
  return (
    <div className="space-y-2">
      <p className="text-xs font-black uppercase tracking-[0.2em] text-(--primary)/45">Evidence</p>
      {evidence.map((src, i) => (
        <div key={`${src.source_url ?? ""}-${i}`} className="flex items-start gap-2 text-sm">
          <Newspaper size={15} className="mt-0.5 shrink-0 text-(--primary)/50" />
          <div className="min-w-0 flex-1">
            <a
              href={src.source_url}
              target="_blank"
              rel="noopener noreferrer"
              className="font-bold text-(--primary) hover:underline break-words inline-flex items-center gap-1"
            >
              {src.source_title || src.source_domain}
              <ExternalLink size={12} className="shrink-0" />
            </a>
            <div className="flex flex-wrap items-center gap-2 mt-0.5">
              <span className="text-xs text-(--primary)/50 break-all">{src.source_domain}</span>
              <span
                className={`text-[10px] font-black uppercase tracking-wide px-1.5 py-0.5 rounded border ${qualityColor(src.source_quality)}`}
              >
                {src.source_quality}
              </span>
            </div>
            {src.relevance ? (
              <p className="text-xs text-(--primary)/60 mt-1 leading-relaxed">{src.relevance}</p>
            ) : null}
          </div>
        </div>
      ))}
    </div>
  );
}

function ClaimCard({ claim }: { claim: any }) {
  const style = verdictStyles[claim.verdict] ?? verdictStyles.UNVERIFIABLE;
  const Icon = style.icon;
  const importanceColor =
    claim.importance === "high"
      ? "bg-red-500/10 text-red-700 border-red-500/30"
      : claim.importance === "low"
      ? "bg-gray-500/10 text-gray-600 border-gray-500/30"
      : "bg-amber-500/10 text-amber-700 border-amber-500/30";

  return (
    <div className="bg-white/35 backdrop-blur-md rounded-lg p-5 border border-white/60 shadow-sm space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <span className="text-xs font-black tracking-wide text-(--primary)/40">
            {claim.claim_id}
          </span>
          <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded border text-xs font-black ${style.badge}`}>
            <Icon size={13} />
            {style.label.toUpperCase()}
          </span>
          <span className={`text-[10px] font-black uppercase px-1.5 py-0.5 rounded border ${importanceColor}`}>
            {claim.importance}
          </span>
          {claim.language ? (
            <span className="text-[10px] font-bold uppercase tracking-wide text-(--primary)/45">
              {claim.language}
            </span>
          ) : null}
        </div>
        <div className="w-40">
          <ConfidenceBar confidence={claim.confidence} />
        </div>
      </div>

      <p className="font-bold text-(--primary) leading-relaxed">“{claim.claim}”</p>

      {claim.explanation ? (
        <p className="text-sm text-(--primary)/75 leading-relaxed">{claim.explanation}</p>
      ) : null}

      <EvidenceList evidence={claim.key_evidence} />

      {claim.limitations ? (
        <div className="px-3 py-2 rounded bg-gray-100/60 border border-gray-200">
          <p className="text-xs text-gray-600 leading-relaxed">
            <span className="font-black uppercase tracking-wide">Limitations:</span>{" "}
            {claim.limitations}
          </p>
        </div>
      ) : null}
    </div>
  );
}

function NotableContentCard({ item }: { item: any }) {
  const typeMeta = notableTypeMeta[item.content_type] ?? notableTypeMeta.other;
  const TypeIcon = typeMeta.icon;
  const style = notableStatusStyles[item.status] ?? notableStatusStyles.UNVERIFIABLE;
  const StatusIcon = style.icon;
  const importanceColor =
    item.importance === "high"
      ? "bg-red-500/10 text-red-700 border-red-500/30"
      : item.importance === "low"
      ? "bg-gray-500/10 text-gray-600 border-gray-500/30"
      : "bg-amber-500/10 text-amber-700 border-amber-500/30";

  return (
    <div className="bg-white/35 backdrop-blur-md rounded-lg p-5 border border-white/60 shadow-sm space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2 min-w-0">
          <span className="text-xs font-black tracking-wide text-(--primary)/40">
            {item.content_id}
          </span>
          <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded border text-xs font-black ${typeMeta.color}`}>
            <TypeIcon size={13} />
            {typeMeta.label.toUpperCase()}
          </span>
          {item.content_subtype ? (
            <span className="text-[10px] font-bold uppercase tracking-wide text-(--primary)/45">
              {item.content_subtype}
            </span>
          ) : null}
          <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded border text-xs font-black ${style.badge}`}>
            <StatusIcon size={13} />
            {style.label.toUpperCase()}
          </span>
          <span className={`text-[10px] font-black uppercase px-1.5 py-0.5 rounded border ${importanceColor}`}>
            {item.importance}
          </span>
          {item.language ? (
            <span className="text-[10px] font-bold uppercase tracking-wide text-(--primary)/45">
              {item.language}
            </span>
          ) : null}
        </div>
        <div className="w-40">
          <ConfidenceBar confidence={item.confidence} />
        </div>
      </div>

      <p className="font-bold text-(--primary) leading-relaxed">“{item.text}”</p>

      {item.attribution ? (
        <p className="text-sm text-(--primary)/60 italic">
          — {item.attribution}
        </p>
      ) : null}

      {item.explanation ? (
        <p className="text-sm text-(--primary)/75 leading-relaxed">{item.explanation}</p>
      ) : null}

      {item.context ? (
        <p className="text-xs text-(--primary)/55 leading-relaxed">
          <span className="font-black uppercase tracking-wide">Context:</span> {item.context}
        </p>
      ) : null}

      <EvidenceList evidence={item.key_evidence} />

      {item.limitations ? (
        <div className="px-3 py-2 rounded bg-gray-100/60 border border-gray-200">
          <p className="text-xs text-gray-600 leading-relaxed">
            <span className="font-black uppercase tracking-wide">Limitations:</span>{" "}
            {item.limitations}
          </p>
        </div>
      ) : null}
    </div>
  );
}

export default function FactCheckSection({ factCheck }: { factCheck: any }) {
  if (!factCheck) return null;

  const overall = factCheck.overall_result ?? null;
  const claims = Array.isArray(factCheck.claims) ? factCheck.claims : [];
  const notableContent = Array.isArray(factCheck.notable_content) ? factCheck.notable_content : [];
  const available = factCheck.available !== false;

  const overallStyle = overall ? (overallStyles[overall.status] ?? overallStyles["INSUFFICIENT EVIDENCE"]) : null;
  const OverallIcon = overallStyle?.icon ?? MinusCircle;

  return (
    <div className="w-full space-y-6">
      {/* Overall assessment banner */}
      <div className="bg-white/40 backdrop-blur-md rounded-lg p-6 border border-white/60 shadow-sm">
        <div className="flex items-center gap-3 mb-4">
          <div className="p-2 rounded bg-(--primary)/10 text-(--primary)">
            <ShieldCheck size={20} />
          </div>
          <div>
            <h3 className="font-bold text-base text-(--primary)">Overall Fact-Verification Result</h3>
            <p className="text-xs text-(--primary)/50">Deepgram transcription · Groq LLM extraction · SerpApi evidence · Groq LLM verification</p>
          </div>
        </div>

        {!available ? (
          <div className="p-4 rounded bg-amber-50 border border-amber-200 flex items-start gap-3">
            <AlertTriangle size={18} className="text-amber-600 shrink-0 mt-0.5" />
            <div>
              <p className="text-sm font-bold text-amber-800">Fact verification could not be completed</p>
              <p className="text-xs text-amber-700 mt-1">
                Stage: {factCheck.stage || "pipeline"} — {factCheck.reason || "An external service failed."}
              </p>
              <p className="text-xs text-amber-700/70 mt-1">
                No verdicts were fabricated. The visual/audio analysis above is unaffected.
              </p>
            </div>
          </div>
        ) : overall && overallStyle ? (
          <>
            <div className={`inline-flex items-center gap-2 px-3 py-1.5 rounded border text-sm font-black ${overallStyle.badge}`}>
              <OverallIcon size={16} />
              {overall.status}
            </div>
            <p className="mt-3 text-sm text-(--primary)/80 leading-relaxed">{overall.explanation}</p>

            <div className="mt-4 grid grid-cols-2 sm:grid-cols-5 gap-3">
              <Stat label="Claims Checked" value={overall.claims_checked} color="text-(--primary)" />
              <Stat label="Supported" value={overall.supported} color="text-green-600" />
              <Stat label="Refuted" value={overall.refuted} color="text-red-600" />
              <Stat label="Mixed" value={overall.mixed} color="text-amber-600" />
              <Stat label="Unverifiable" value={overall.unverifiable} color="text-gray-500" />
            </div>
          </>
        ) : (
          <p className="text-sm text-(--primary)/60">No overall result available.</p>
        )}
      </div>

      {/* Transcript */}
      {factCheck.transcript ? (
        <div className="bg-white/40 backdrop-blur-md rounded-lg p-6 border border-white/60 shadow-sm">
          <div className="flex items-center gap-3 mb-3">
            <div className="p-2 rounded bg-(--primary)/10 text-(--primary)">
              <FileText size={20} />
            </div>
            <div>
              <h3 className="font-bold text-base text-(--primary)">Transcript</h3>
              <p className="text-xs text-(--primary)/50">
                {factCheck.language || "Language detected"}
                {factCheck.duration_seconds != null ? ` · ${Math.round(factCheck.duration_seconds)}s` : ""}
              </p>
            </div>
          </div>
          <details>
            <summary className="cursor-pointer text-sm font-bold text-(--primary) hover:text-(--primary)/70">
              Show transcript
            </summary>
            <p className="mt-3 text-sm text-(--primary)/80 leading-relaxed whitespace-pre-wrap">
              {factCheck.transcript}
            </p>
          </details>
        </div>
      ) : !available && !overall ? (
        <div className="bg-white/40 backdrop-blur-md rounded-lg p-6 border border-white/60 shadow-sm">
          <p className="text-sm font-medium text-(--primary)/60">
            No transcript available — fact verification failed before transcription completed.
          </p>
        </div>
      ) : null}

      {/* Claims */}
      {claims.length > 0 ? (
        <div className="w-full space-y-4">
          <h3 className="text-xl font-bold text-(--primary)">Claims &amp; Verdicts</h3>
          {claims.map((c: any) => (
            <ClaimCard key={c.claim_id} claim={c} />
          ))}
        </div>
      ) : (
        <div className="bg-white/30 backdrop-blur-md rounded-lg p-6 border border-white/60 shadow-sm">
          <div className="flex items-center gap-3">
            <HelpCircle size={18} className="text-(--primary)/40" />
            <p className="text-sm font-medium text-(--primary)/60">
              {factCheck.state === "empty_transcript"
                ? "No speech was detected in this media, so no claims could be extracted."
                : "No fact-checkable claims were identified in this speech."}
            </p>
          </div>
        </div>
      )}

      {/* Notable Content */}
      {notableContent.length > 0 && (
        <div className="w-full space-y-4">
          <div>
            <h3 className="text-xl font-bold text-(--primary)">Notable Content</h3>
            <p className="text-xs text-(--primary)/50">
              Non-claim content (scripture, quotes, poetry, references) checked for accuracy and attribution.
            </p>
          </div>
          {notableContent.map((n: any) => (
            <NotableContentCard key={n.content_id} item={n} />
          ))}
        </div>
      )}
    </div>
  );
}

function Stat({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div className="bg-white/40 rounded-md border border-white/50 px-3 py-2 text-center">
      <div className={`text-2xl font-black tabular-nums ${color}`}>{value}</div>
      <div className="text-[10px] font-bold uppercase tracking-wide text-(--primary)/50">{label}</div>
    </div>
  );
}