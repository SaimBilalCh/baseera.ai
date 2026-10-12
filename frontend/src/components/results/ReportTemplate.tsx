/* eslint-disable @typescript-eslint/no-explicit-any */
import React from "react";
import {
  Document,
  Page,
  Text,
  View,
  StyleSheet,
  Image,
} from "@react-pdf/renderer";
import type { ReportExplanationContent } from "./AIReportExplanation";

interface Keyframe {
  frame_number?: number;
  description?: string;
  image_url?: string;
}

interface ReportTemplateProps {
  report: {
    job_id?: string;
    final_verdict?: string;
    user_readable_verdict?: string;
    requested_analyses?: string[];
    ai_generation?: {
      prediction?: string;
    };
    visual_analysis?: {
      prediction?: string;
      representative_frames_used?: number;
      total_frames_analyzed?: number;
    };
    modules?: {
      audio_spectra?: {
        prediction?: string;
        available?: boolean;
        metadata?: {
          duration?: number;
          conflicting_windows?: boolean;
        };
      };
      deepfake?: { available?: boolean };
      ai_generated?: { available?: boolean };
    };
    explanation?: {
      text?: string;
      keyframes?: Keyframe[];
    };
    ai_explanation?: {
      content?: ReportExplanationContent;
    } | null;
    thumbnail_url?: string;
    fact_check?: {
      available?: boolean;
      state?: string;
      stage?: string;
      reason?: string;
      claims?: Array<{
        claim_id?: string;
        claim?: string;
        language?: string;
        search_query?: string;
        importance?: string;
        verdict?: string;
        explanation?: string;
        key_evidence?: Array<{
          source_title?: string;
          source_domain?: string;
          source_url?: string;
          source_quality?: string;
          relevance?: string;
        }>;
        limitations?: string;
      }>;
      overall_result?: {
        status?: string;
        explanation?: string;
        claims_checked?: number;
        supported?: number;
        refuted?: number;
        mixed?: number;
        unverifiable?: number;
      };
      notable_content?: Array<{
        content_id?: string;
        content_type?: string;
        content_subtype?: string;
        text?: string;
        attribution?: string;
        status?: string;
        explanation?: string;
        key_evidence?: Array<{
          source_title?: string;
          source_domain?: string;
          source_url?: string;
          source_quality?: string;
          relevance?: string;
        }>;
        limitations?: string;
      }>;
    };
  };
}

// â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
// Colours & palette (aligned with the app's primary indigo theme)
// â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
const C = {
  ink: "#1a1f2e",
  muted: "#6b7494",
  faint: "#9aa3bf",
  indigo: "#373266",
  indigoSoft: "#e9e8f4",
  red: "#c0392b",
  green: "#1a7a4a",
  amber: "#b7791f",
  line: "#dde1ee",
  bg: "#ffffff",
  softBg: "#f5f6fb",
};

const styles = StyleSheet.create({
  page: {
    backgroundColor: C.bg,
    color: C.ink,
    fontFamily: "Helvetica",
    fontSize: 9,
    lineHeight: 1.5,
    paddingTop: 36,
    paddingBottom: 44,
    paddingHorizontal: 36,
  },
  // â”€â”€ Header â”€â”€
  topBar: {
    position: "absolute",
    top: 0,
    left: 0,
    right: 0,
    height: 5,
    backgroundColor: C.indigo,
  },
  footer: {
    position: "absolute",
    bottom: 0,
    left: 0,
    right: 0,
    height: 28,
    backgroundColor: C.indigo,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: 36,
  },
  footerText: {
    color: "#ffffff",
    fontSize: 7,
    letterSpacing: 0.5,
  },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "flex-start",
    marginBottom: 14,
  },
  brandLeft: {
    flexDirection: "row",
    alignItems: "center",
    gap: 9,
  },
  brandMark: {
    width: 30,
    height: 30,
    borderRadius: 5,
    backgroundColor: C.indigo,
    alignItems: "center",
    justifyContent: "center",
  },
  brandLogo: {
    width: 34,
    height: 34,
    objectFit: "contain",
  },
  brandName: {
    fontSize: 17,
    fontFamily: "Helvetica-Bold",
    letterSpacing: 0.5,
    color: C.ink,
  },
  brandTag: {
    fontSize: 6.5,
    marginTop: 8,
    letterSpacing: 1.6,
    color: C.muted,
    textTransform: "uppercase",
  },
  metaBlock: {
    alignItems: "flex-end",
  },
  metaRow: {
    flexDirection: "row",
    gap: 4,
    marginBottom: 2,
  },
  metaLabel: {
    fontSize: 7,
    color: C.muted,
    textTransform: "uppercase",
    letterSpacing: 0.4,
  },
  metaValue: {
    fontSize: 7.5,
    color: C.ink,
    fontFamily: "Helvetica-Bold",
  },
  sectionTitle: {
    fontSize: 11,
    fontFamily: "Helvetica-Bold",
    color: C.ink,
    marginBottom: 8,
  },
  sectionRule: {
    height: 1,
    backgroundColor: C.line,
    marginBottom: 12,
  },

  // â”€â”€ Verdict banner â”€â”€
  verdictBanner: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    borderRadius: 6,
    padding: 14,
    marginBottom: 16,
  },
  verdictLabel: {
    fontSize: 6.5,
    letterSpacing: 1.4,
    color: C.muted,
    textTransform: "uppercase",
    marginBottom: 4,
  },
  verdictText: {
    fontSize: 16,
    marginBottom:10,
    fontFamily: "Helvetica-Bold",
  },
  // â”€â”€ Cards / grids â”€â”€
  card: {
    borderWidth: 1,
    borderColor: C.line,
    borderRadius: 5,
    padding: 12,
    marginBottom: 12,
  },
  cardTitleRow: {
    flexDirection: "row",
    alignItems: "center",
    gap: 6,
    marginBottom: 8,
  },
  cardTitle: {
    fontSize: 10,
    fontFamily: "Helvetica-Bold",
    color: C.ink,
  },
  cardSub: {
    fontSize: 7,
    color: C.muted,
  },
  row: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    paddingVertical: 4,
    borderBottomWidth: 1,
    borderBottomColor: C.softBg,
  },
  rowLabel: {
    fontSize: 8,
    color: C.muted,
  },
  rowValue: {
    fontSize: 8.5,
    color: C.ink,
    fontFamily: "Helvetica-Bold",
  },
  pillsRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 5,
    marginTop: 6,
  },
  pill: {
    paddingHorizontal: 7,
    paddingVertical: 3,
    paddingTop:8,
    borderRadius: 9,
    fontSize: 7,
    color: "#ffffff",
  },

  // â”€â”€ Explanation â”€â”€
  explanationWrap: {
    borderRadius: 5,
    backgroundColor: C.softBg,
    padding: 12,
    marginBottom: 12,
  },
  explanationText: {
    fontSize: 8.5,
    color: "#3a4260",
    lineHeight: 1.6,
  },

  // â”€â”€ Visual keyframes â”€â”€
  frameGrid: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 8,
  },
  frameTile: {
    width: "48%",
    borderWidth: 1,
    borderColor: C.line,
    borderRadius: 4,
    overflow: "hidden",
    marginBottom: 4,
  },
  frameImg: {
    width: "100%",
    height: 90,
    objectFit: "cover",
    backgroundColor: C.softBg,
  },
  frameCaption: {
    padding: 5,
    alignItems: "center",
  },
  frameCaptionTitle: {
    fontSize: 7.5,
    fontFamily: "Helvetica-Bold",
    color: C.ink,
  },
  frameCaptionSub: {
    fontSize: 6.5,
    color: C.muted,
    marginTop: 1,
  },

  // â”€â”€ Column layout for module + summary â”€â”€
  twoCol: {
    flexDirection: "row",
    gap: 10,
  },
  flex1: {
    flex: 1,
  },
  thumb: {
    width: "100%",
    height: 96,
    objectFit: "cover",
    borderRadius: 4,
    backgroundColor: C.softBg,
  },

  // â”€â”€ Fact-check â”€â”€
  fcCard: {
    borderWidth: 1,
    borderColor: C.line,
    borderRadius: 5,
    padding: 10,
    marginBottom: 10,
  },
  fcClaimTitle: {
    fontSize: 8.5,
    fontFamily: "Helvetica-Bold",
    color: C.ink,
  },
  fcClaimText: {
    fontSize: 8,
    color: C.ink,
    fontStyle: "italic",
    marginTop: 4,
    lineHeight: 1.5,
  },
  fcMeta: {
    fontSize: 6.5,
    color: C.muted,
    marginTop: 3,
  },
  fcPill: {
    paddingHorizontal: 6,
    paddingVertical: 2,
    borderRadius: 8,
    fontSize: 6.5,
    color: "#ffffff",
    fontFamily: "Helvetica-Bold",
  },
  fcRows: {
    marginTop: 6,
  },
  fcStatsRow: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: 6,
    marginBottom: 6,
  },
  fcStat: {
    flex: 1,
    minWidth: 74,
    borderWidth: 1,
    borderColor: C.line,
    borderRadius: 4,
    padding: 6,
    alignItems: "center",
  },
  fcStatValue: {
    fontSize: 11,
    fontFamily: "Helvetica-Bold",
    color: C.ink,
  },
  fcStatLabel: {
    fontSize: 6,
    color: C.muted,
    marginTop: 2,
    textTransform: "uppercase",
    letterSpacing: 0.3,
  },
  fcEvTitle: {
    fontSize: 6,
    color: C.muted,
    textTransform: "uppercase",
    letterSpacing: 0.4,
    marginTop: 6,
    marginBottom: 2,
  },
  fcEvItem: {
    fontSize: 6.5,
    color: C.muted,
    marginBottom: 1,
    lineHeight: 1.4,
  },
  fcNote: {
    fontSize: 8,
    color: C.muted,
    lineHeight: 1.5,
  },
});

const statusColor = (s: any) => {
  if (s === "Likely Manipulated") return { bg: "#fdf0ef", border: "#e8b4b2", text: C.red };
  if (s === "Likely Authentic") return { bg: "#f1faf5", border: "#a8d8bc", text: C.green };
  if (s === "AI-Generated Content") return { bg: "#faf0fb", border: "#e3b8e8", text: "#8e3aa0" };
  return { bg: "#fff8ef", border: "#f0dcb0", text: C.amber };
};

// Fact-check verdict colour map (claim verdicts + notable content statuses)
const fcVerdictColor = (s: string): { bg: string; text: string; label: string } => {
  const v = String(s ?? "").toUpperCase();
  if (v === "SUPPORTED" || v === "ACCURATE") return { bg: C.green, text: C.green, label: "Supported" };
  if (v === "REFUTED" || v === "INACCURATE") return { bg: C.red, text: C.red, label: "Refuted" };
  if (v === "MIXED" || v === "NEEDS_CONTEXT") return { bg: C.amber, text: C.amber, label: "Needs Context" };
  return { bg: "#8a93ad", text: "#8a93ad", label: "Unverifiable" };
};

const fcOverallColor = (s?: string): { bg: string; text: string } => {
  const v = String(s ?? "").toUpperCase();
  if (v.startsWith("MOSTLY SUPPORTED")) return { bg: C.green, text: C.green };
  if (v.startsWith("MOSTLY REFUTED")) return { bg: C.red, text: C.red };
  if (v.startsWith("MIXED")) return { bg: C.amber, text: C.amber };
  return { bg: "#8a93ad", text: "#8a93ad" };
};

const Section = ({ title, children }: { title: string; children: React.ReactNode }) => (
  <View style={{ marginBottom: 14 }}>
    <Text style={styles.sectionTitle}>{title}</Text>
    <View style={styles.sectionRule} />
    {children}
  </View>
);

const isVideoKeyframe = (d: string) => /original|grad-cam/i.test(String(d ?? ""));

function ReportTemplate({ report }: ReportTemplateProps) {
  const visual = report.visual_analysis ?? {};
  const ai = report.ai_generation ?? {};
  const modules = report.modules ?? {};
  const audioModule = modules.audio_spectra;
  const aiExplanation = report.ai_explanation?.content;

  // Fact-check presence rules the same way the results page does
  const fc = report.fact_check ?? {};
  const fcRequested = Array.isArray(fc.claims) && fc.claims.length > 0;
  const fcAvailable = fc.available !== false;
  const hasFactCheck = fcRequested && fcAvailable;

  const keyframes: Keyframe[] = Array.isArray(report.explanation?.keyframes)
    ? report.explanation.keyframes
    : [];

  // Dear, only show the captured original + gradcam pairs, no placeholders.
  const videoKeyframes = keyframes.filter((k) => isVideoKeyframe(String(k.description ?? "")));
  const hasFrames = videoKeyframes.length > 0;

  // Sort pairs: keep original/grad-cam order as provided.
  const framePairs = videoKeyframes;

  // Which tabs were selected
  const requested = Array.isArray(report.requested_analyses)
    ? report.requested_analyses
    : ["overall"];
  const isOverall = requested.includes("overall");
  const hasAudio = Boolean(audioModule && audioModule.available !== false) &&
    (requested.includes("audio") || isOverall);
  const hasVisual =
    ((modules.deepfake && modules.deepfake.available !== false) ||
      (modules.ai_generated && modules.ai_generated.available !== false)) &&
    (requested.includes("visual") || isOverall);

  // Verdict (reuse backend label, else fall back)
  const verdict = statusColor(report.user_readable_verdict || "Uncertain");

  const visualPrediction = visual.prediction ?? "Unknown";
  const aiGenerated = ai.prediction === "AI-Generated";

  const audioPrediction = audioModule?.prediction;
  const audioManipulated = audioPrediction === "Likely Manipulated";
  const audioAuthentic = audioPrediction === "Likely Authentic";
  const audioConflicting = Boolean(audioModule?.metadata?.conflicting_windows);
  const summary = aiExplanation?.executive_summary
    ?? "AI-generated explanation is unavailable. The categorical detection result above remains unchanged.";

  const analysedOn = new Date().toLocaleDateString("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });

  return (
    <Document
      title={`Baseera Report â€” ${report.job_id ?? "Analysis"}`}
      author="Baseera AI"
      subject="Deepfake & AI Media Analysis"
      creator="Baseera AI"
      producer="Baseera AI"
    >
      <Page size="A4" style={styles.page}>
        <View style={styles.topBar} fixed />
        <View style={styles.footer} fixed>
          <Text style={styles.footerText}>BASEERA AI FORENSIC MEDIA ANALYSIS REPORT</Text>
          <Text style={styles.footerText}>Internal Screening Output Â· Not for Public Distribution</Text>
        </View>

        {/* â”€â”€ Header â”€â”€ */}
        <View style={styles.headerRow}>
          <View style={styles.brandLeft}>
            <Image style={styles.brandLogo} src="/logo.png" />
            <View>
              <Text style={styles.brandName}>BASEERA</Text>
              <Text style={styles.brandTag}>Media Authenticity Analysis</Text>
            </View>
          </View>
          <View style={styles.metaBlock}>
            <View style={styles.metaRow}>
              <Text style={styles.metaLabel}>Report ID</Text>
              <Text style={styles.metaValue}>{report.job_id ?? "N/A"}</Text>
            </View>
            <View style={styles.metaRow}>
              <Text style={styles.metaLabel}>Generated</Text>
              <Text style={styles.metaValue}>{analysedOn}</Text>
            </View>
            <View style={styles.metaRow}>
              <Text style={styles.metaLabel}>Modules</Text>
              <Text style={styles.metaValue}>
                {[hasVisual && "Visual", hasAudio && "Audio", hasFactCheck && "Fact-Check"].filter(Boolean).join(" + ") || "â€”"}
              </Text>
            </View>
          </View>
        </View>

        {/* â”€â”€ Verdict banner â”€â”€ */}
        <View style={[styles.verdictBanner, { backgroundColor: verdict.bg, borderWidth: 1, borderColor: verdict.border }]}>
          <View style={{ flex: 1, paddingRight: 12 }}>
            <Text style={styles.verdictLabel}>Overall Assessment</Text>
            <Text style={[styles.verdictText, { color: verdict.text }]}>
              {report.user_readable_verdict || "Uncertain"}
            </Text>
          </View>
        </View>

        {/* â”€â”€ Executive Summary â”€â”€ */}
        <Section title="Executive Summary">
          <View style={styles.explanationWrap}>
            <Text style={styles.explanationText}>{summary}</Text>
          </View>
        </Section>

        {aiExplanation?.detailed_findings.length ? (
          <Section title="Detailed Findings">
            {aiExplanation.detailed_findings.map((finding, index) => (
              <View key={`${finding.title}-${index}`} wrap style={styles.explanationWrap}>
                <Text style={styles.cardTitle}>{finding.title}</Text>
                <Text style={[styles.explanationText, { marginTop: 4 }]}>{finding.explanation}</Text>
              </View>
            ))}
          </Section>
        ) : null}

        {aiExplanation?.visual_analysis ? (
          <Section title="Visual Analysis">
            <Text style={styles.explanationText}>{aiExplanation.visual_analysis}</Text>
          </Section>
        ) : null}

        {aiExplanation?.audio_analysis ? (
          <Section title="Audio Analysis">
            <Text style={styles.explanationText}>{aiExplanation.audio_analysis}</Text>
          </Section>
        ) : null}

        {aiExplanation?.fact_checking ? (
          <Section title="Fact-Checking and Contextual Evidence">
            <Text style={styles.explanationText}>{aiExplanation.fact_checking}</Text>
          </Section>
        ) : null}

        {aiExplanation?.limitations.length ? (
          <Section title="Limitations and Cautions">
            {aiExplanation.limitations.map((limitation, index) => (
              <View key={`${limitation}-${index}`} wrap style={{ marginBottom: 4 }}>
                <Text style={styles.explanationText}>• {limitation}</Text>
              </View>
            ))}
          </Section>
        ) : null}

        {/* â”€â”€ Module Breakdown â”€â”€ */}
        <Section title="Detection Results">
          <View style={styles.twoCol}>
            {hasVisual && (
              <View style={[styles.card, styles.flex1, { marginBottom: 0 }]}>
                <View style={styles.cardTitleRow}>
                  <Text style={styles.cardTitle}>Visual Deepfake</Text>
                  <Text style={styles.cardSub}>DINOv2 + EfficientNet</Text>
                </View>
                <View style={styles.row}>
                  <Text style={styles.rowLabel}>Face Prediction</Text>
                  <Text style={[styles.rowValue, { color: visualPrediction === "Fake" ? C.red : visualPrediction === "Real" ? C.green : C.amber }]}>
                    {visualPrediction === "Fake" ? "Likely Manipulated" : visualPrediction === "Real" ? "Likely Authentic" : "Uncertain"}
                  </Text>
                </View>
                <View style={styles.row}>
                  <Text style={styles.rowLabel}>AI Video Detector</Text>
                  <Text style={[styles.rowValue, { color: aiGenerated ? C.red : C.green }]}>
                    {aiGenerated ? "AI-Generated" : "Likely Authentic"}
                  </Text>
                </View>
                <View style={styles.row}>
                  <Text style={styles.rowLabel}>Frames Analysed</Text>
                  <Text style={styles.rowValue}>{visual.total_frames_analyzed ?? 0}</Text>
                </View>
                <View style={styles.pillsRow}>
                  {aiGenerated ? (
                    <View style={[styles.pill, { backgroundColor: C.red }]}>
                      <Text>AI-GENERATED</Text>
                    </View>
                  ) : (
                    <View style={[styles.pill, { backgroundColor: C.green }]}>
                      <Text>NO AI SIGNAL</Text>
                    </View>
                  )}
                </View>
              </View>
            )}

            {hasAudio && (
              <View style={[styles.card, styles.flex1, { marginBottom: 0 }]}>
                <View style={styles.cardTitleRow}>
                  <Text style={styles.cardTitle}>Audio Deepfake</Text>
                  <Text style={styles.cardSub}>Spectra-AASIST3 Model</Text>
                </View>
                <View style={styles.row}>
                  <Text style={styles.rowLabel}>Spectra-AASIST3 Prediction</Text>
                  <Text style={[styles.rowValue, { color: audioManipulated ? C.red : audioAuthentic ? C.green : C.amber }]}>
                    {audioPrediction || "Uncertain"}
                  </Text>
                </View>
                <View style={styles.row}>
                  <Text style={styles.rowLabel}>Duration</Text>
                  <Text style={styles.rowValue}>{audioModule?.metadata?.duration ?? "â€”"} sec</Text>
                </View>
                {audioConflicting && (
                  <View style={{ marginTop: 4 }}>
                    <Text style={[styles.rowValue, { color: C.amber, fontSize: 8 }]}>
                      Conflicting signals were reported across audio segments; interpret this audio result cautiously.
                    </Text>
                  </View>
                )}
                <View style={styles.pillsRow}>
                  <View style={[styles.pill, { backgroundColor: audioManipulated ? C.red : audioAuthentic ? C.green : C.amber }]}>
                    <Text>{audioManipulated ? "MANIPULATED" : audioAuthentic ? "AUTHENTIC" : "INCONCLUSIVE"}</Text>
                  </View>
                </View>
              </View>
            )}
          </View>
        </Section>

        {/* â”€â”€ Fact-Check Results (only when fact verification was requested & produced claims) â”€â”€ */}
        {hasFactCheck && (
          <Section title="Fact-Verification Results">
            {fc.overall_result ? (
              <View style={[styles.fcCard, { backgroundColor: fcOverallColor(fc.overall_result.status).bg, borderColor: "#ffffff", marginTop: 0 }]}>
                <View style={styles.cardTitleRow}>
                  <Text style={styles.cardTitle}>Overall Fact-Verification Result</Text>
                </View>
                <View style={styles.pillsRow}>
                  <View style={[styles.fcPill, { backgroundColor: fcOverallColor(fc.overall_result.status).text }]}>
                    <Text>{fc.overall_result.status}</Text>
                  </View>
                </View>
                {fc.overall_result.explanation ? (
                  <Text style={{ fontSize: 8, color: "#3a4260", lineHeight: 1.5, marginTop: 6 }}>
                    {fc.overall_result.explanation}
                  </Text>
                ) : null}
                <View style={[styles.fcStatsRow, { marginTop: 8 }]}>
                  <View style={styles.fcStat}>
                    <Text style={styles.fcStatValue}>{fc.overall_result.claims_checked ?? 0}</Text>
                    <Text style={styles.fcStatLabel}>Checked</Text>
                  </View>
                  <View style={styles.fcStat}>
                    <Text style={[styles.fcStatValue, { color: C.green }]}>{fc.overall_result.supported ?? 0}</Text>
                    <Text style={styles.fcStatLabel}>Supported</Text>
                  </View>
                  <View style={styles.fcStat}>
                    <Text style={[styles.fcStatValue, { color: C.red }]}>{fc.overall_result.refuted ?? 0}</Text>
                    <Text style={styles.fcStatLabel}>Refuted</Text>
                  </View>
                  <View style={styles.fcStat}>
                    <Text style={[styles.fcStatValue, { color: C.amber }]}>{fc.overall_result.mixed ?? 0}</Text>
                    <Text style={styles.fcStatLabel}>Mixed</Text>
                  </View>
                  <View style={styles.fcStat}>
                    <Text style={[styles.fcStatValue, { color: "#8a93ad" }]}>{fc.overall_result.unverifiable ?? 0}</Text>
                    <Text style={styles.fcStatLabel}>Unverifiable</Text>
                  </View>
                </View>
              </View>
            ) : null}

            {(fc.claims || []).map((claim: any, idx: number) => {
              const cv = fcVerdictColor(claim.verdict);
              return (
                <View key={claim.claim_id ?? idx} style={styles.fcCard}>
                  <View style={styles.cardTitleRow}>
                    <Text style={styles.fcClaimTitle}>{claim.claim_id ?? `Claim ${idx + 1}`}</Text>
                    <View style={[styles.fcPill, { backgroundColor: cv.bg }]}>
                      <Text>{cv.label.toUpperCase()}</Text>
                    </View>
                    {claim.importance ? (
                      <Text style={styles.fcMeta}>({claim.importance})</Text>
                    ) : null}
                  </View>
                  <Text style={styles.fcClaimText}>“{claim.claim}”</Text>
                  {claim.language ? (
                    <Text style={styles.fcMeta}>Language: {claim.language}</Text>
                  ) : null}
                  {claim.explanation ? (
                    <Text style={{ fontSize: 7.5, color: "#3a4260", lineHeight: 1.5, marginTop: 4 }}>
                      {claim.explanation}
                    </Text>
                  ) : null}
                  {Array.isArray(claim.key_evidence) && claim.key_evidence.length > 0 ? (
                    <View>
                      <Text style={styles.fcEvTitle}>Key Evidence</Text>
                      {claim.key_evidence.map((ev: any, j: number) => (
                        <Text key={j} style={styles.fcEvItem}>
                          • {ev.source_title || ev.source_domain || ev.source_url} ({ev.source_quality || "medium"})
                        </Text>
                      ))}
                    </View>
                  ) : null}
                  {claim.limitations ? (
                    <Text style={[styles.fcEvItem, { marginTop: 6 }]}>
                      Limitations: {claim.limitations}
                    </Text>
                  ) : null}
                </View>
              );
            })}

            {Array.isArray(fc.notable_content) && fc.notable_content.length > 0 ? (
              <View>
                <Text style={[styles.cardTitle, { marginBottom: 6 }]}>Notable Content</Text>
                {(fc.notable_content as any[]).map((item: any, idx: number) => {
                  const nv = fcVerdictColor(item.status);
                  return (
                    <View key={item.content_id ?? idx} style={styles.fcCard}>
                      <View style={styles.cardTitleRow}>
                        <Text style={styles.fcClaimTitle}>{item.content_type?.replace(/_/g, " ")}</Text>
                        <View style={[styles.fcPill, { backgroundColor: nv.bg }]}>
                          <Text>{String(item.status ?? "").replace(/_/g, " ").toUpperCase()}</Text>
                        </View>
                      </View>
                      <Text style={styles.fcClaimText}>“{item.text}”</Text>
                      {item.attribution ? (
                        <Text style={styles.fcMeta}>Attribution: {item.attribution}</Text>
                      ) : null}
                      {item.explanation ? (
                        <Text style={{ fontSize: 7.5, color: "#3a4260", lineHeight: 1.5, marginTop: 4 }}>
                          {item.explanation}
                        </Text>
                      ) : null}
                      {Array.isArray(item.key_evidence) && item.key_evidence.length > 0 ? (
                        <View>
                          <Text style={styles.fcEvTitle}>Key Evidence</Text>
                          {item.key_evidence.map((ev: any, j: number) => (
                            <Text key={j} style={styles.fcEvItem}>
                              • {ev.source_title || ev.source_domain || ev.source_url} ({ev.source_quality || "medium"})
                            </Text>
                          ))}
                        </View>
                      ) : null}
                    </View>
                  );
                })}
              </View>
            ) : null}
          </Section>
        )}

        {aiExplanation?.final_interpretation ? (
          <Section title="Final Interpretation">
            <Text style={styles.explanationText}>{aiExplanation.final_interpretation}</Text>
          </Section>
        ) : null}

        {/* â”€â”€ Media / Evidence â”€â”€ */}
        <Section title="Evidence">
          <View style={styles.twoCol}>
            <View style={[styles.flex1, { borderWidth: 1, borderColor: C.line, borderRadius: 5, overflow: "hidden" }]}>
              {report.thumbnail_url ? (
                <Image style={styles.thumb} src={`http://127.0.0.1:8000${report.thumbnail_url}`} />
              ) : (
                <View style={[styles.thumb, { alignItems: "center", justifyContent: "center" }]}>
                  <Text style={{ fontSize: 8, color: C.muted }}>No thumbnail available</Text>
                </View>
              )}
            </View>
            <View style={[styles.card, styles.flex1, { marginBottom: 0 }]}>
              <Text style={[styles.cardTitle, { marginBottom: 8 }]}>Analysis Snapshot</Text>
              <View style={styles.row}>
                <Text style={styles.rowLabel}>Representative Frames</Text>
                <Text style={styles.rowValue}>{visual.representative_frames_used ?? 0}</Text>
              </View>
            </View>
          </View>
        </Section>

        {/* â”€â”€ Visual Keyframes (original + gradcam only, no placeholders) â”€â”€ */}
        {hasFrames && (
          <Section title="Visual Forensic Frames">
            <View style={[styles.frameGrid, { marginTop:60 }]}>
              {framePairs.map((kf, idx) => (
                <View key={idx} style={styles.frameTile}>
                  {kf.image_url ? (
                    <Image style={styles.frameImg} src={`http://127.0.0.1:8000${kf.image_url}`} />
                  ) : null}
                  <View style={styles.frameCaption}>
                    <Text style={styles.frameCaptionTitle}>
                      {/original/i.test(String(kf.description ?? "")) ? "Original Frame" : "Grad-CAM Analysis"}
                    </Text>
                    <Text style={styles.frameCaptionSub}>Frame {kf.frame_number}</Text>
                  </View>
                </View>
              ))}
            </View>
          </Section>
        )}

        {/* â”€â”€ Footer note â”€â”€ */}
        <Text style={{ fontSize: 6.5, color: C.faint, marginTop: 4 }}>
          This report reflects the automated forensic analysis performed by Baseera AI. It is intended as a screening tool and should not be treated as definitive proof of authenticity or manipulation.
        </Text>
      </Page>
    </Document>
  );
}

export default ReportTemplate;
