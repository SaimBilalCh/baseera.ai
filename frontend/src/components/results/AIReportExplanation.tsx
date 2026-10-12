import { Loader2, Sparkles } from "lucide-react";

export interface ReportExplanationContent {
  outcome: string;
  executive_summary: string;
  detailed_findings: { title: string; explanation: string }[];
  visual_analysis: string | null;
  audio_analysis: string | null;
  fact_checking: string | null;
  limitations: string[];
  final_interpretation: string;
}

interface AIReportExplanationProps {
  content?: ReportExplanationContent | null;
  status: "loading" | "ready" | "failed";
}

export function AIReportExplanation({
  content,
  status,
}: AIReportExplanationProps) {
  if (status === "loading") {
    return (
      <div className="flex items-center gap-3 rounded-xl border border-white/70 bg-white/50 p-5 text-sm font-semibold text-(--primary)/70">
        <Loader2 size={18} className="animate-spin" />
        Generating an evidence-based explanation. Detection results remain available.
      </div>
    );
  }

  if (!content || status === "failed") {
    return (
      <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-5 text-sm leading-relaxed text-amber-900">
        An AI explanation is temporarily unavailable. The original detection
        result is unchanged; please try again later.
      </div>
    );
  }

  const sections = [
    ["Visual Analysis", content.visual_analysis],
    ["Audio Analysis", content.audio_analysis],
    ["Fact-Checking and Contextual Evidence", content.fact_checking],
  ] as const;

  return (
    <section className="space-y-5 rounded-xl border border-white/70 bg-white/50 p-6 shadow-sm">
      <div>
        <h3 className="mb-2 flex items-center gap-2 text-lg font-extrabold text-(--primary)">
          <Sparkles size={18} className="text-indigo-500" />
          Executive Summary
        </h3>
        <p className="leading-relaxed text-(--primary)/80">{content.executive_summary}</p>
      </div>

      {content.detailed_findings.length > 0 && (
        <div>
          <h3 className="mb-2 text-base font-extrabold text-(--primary)">Detailed Findings</h3>
          <ul className="space-y-3">
            {content.detailed_findings.map((finding, index) => (
              <li key={`${finding.title}-${index}`}>
                <h4 className="font-bold text-(--primary)">{finding.title}</h4>
                <p className="leading-relaxed text-(--primary)/75">{finding.explanation}</p>
              </li>
            ))}
          </ul>
        </div>
      )}

      {sections.map(([title, text]) =>
        text ? (
          <div key={title}>
            <h3 className="mb-2 text-base font-extrabold text-(--primary)">{title}</h3>
            <p className="leading-relaxed text-(--primary)/75">{text}</p>
          </div>
        ) : null,
      )}

      {content.limitations.length > 0 && (
        <div>
          <h3 className="mb-2 text-base font-extrabold text-(--primary)">Limitations and Cautions</h3>
          <ul className="list-disc space-y-1 pl-5 text-(--primary)/75">
            {content.limitations.map((limitation, index) => (
              <li key={`${limitation}-${index}`}>{limitation}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="border-t border-(--primary)/10 pt-4">
        <h3 className="mb-2 text-base font-extrabold text-(--primary)">Final Interpretation</h3>
        <p className="leading-relaxed text-(--primary)/75">{content.final_interpretation}</p>
      </div>
    </section>
  );
}
