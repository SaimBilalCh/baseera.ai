import { CheckCircle2, XCircle } from "lucide-react";

interface StatusItemProps {
  label: string;
  status: boolean;
}

function StatusItem({ label, status }: StatusItemProps) {
  return (
    <div className="flex items-center justify-between p-4 bg-white/40 backdrop-blur-sm rounded-2xl border border-white/20 shadow-sm">
      <span className="text-primary font-semibold text-sm">{label}</span>
      {status ? (
        <CheckCircle2 className="text-green-500 w-6 h-6" />
      ) : (
        <XCircle className="text-red-500 w-6 h-6" />
      )}
    </div>
  );
}

interface StatusGridProps {
  checks: {
    video_found: boolean;
    detection_complete: boolean;
    explanation_generated: boolean;
  };
}

export function StatusGrid({ checks }: StatusGridProps) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 w-full">
      <StatusItem label="Video Assets Found?" status={checks.video_found} />
      <StatusItem
        label="Detection Analysis Complete?"
        status={checks.detection_complete}
      />
      <StatusItem
        label="Forensic Report Generated?"
        status={checks.explanation_generated}
      />
    </div>
  );
}
