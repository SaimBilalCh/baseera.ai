import { X } from "lucide-react";

interface Keyframe {
  frame_number: number;
  description: string;
  image_url: string;
}

interface ExplanationModalProps {
  isOpen: boolean;
  onClose: () => void;
  text: string;
  keyframes: Keyframe[];
}

export function ExplanationModal({
  isOpen,
  onClose,
  text,
  keyframes,
}: ExplanationModalProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/40 backdrop-blur-sm">
      <div className="bg-white rounded-[32px] w-full max-w-5xl max-h-[90vh] overflow-y-auto shadow-2xl relative">
        <div className="p-8 space-y-8">
          {/* Header */}
          <div className="flex items-center justify-between">
            <h2 className="text-primary font-bold text-lg">
              Detailed Explanation
            </h2>
            <button
              onClick={onClose}
              className="p-2 hover:bg-secondary rounded-full transition-colors text-primary"
            >
              <X size={24} />
            </button>
          </div>

          {/* Body Text */}
          <div className="bg-secondary/30 p-8 rounded-[24px] space-y-4">
            <h3 className="text-primary font-extrabold text-lg flex items-center gap-2">
              <div className="w-1.5 h-6 bg-red-500 rounded-full" />
              Analysis Narrative
            </h3>
            <div className="space-y-4">
              {(text || "The analysis indicates specific markers of manipulation. Visual inconsistencies were detected in the background lighting, and audio-to-lip synchronization shows subtle drifts in certain segments.")
                .split('\n\n')
                .filter(paragraph => paragraph.trim().length > 0)
                .map((paragraph, i) => {
                  const p = paragraph.trim();
                  if (p.startsWith('### ')) {
                    return <h3 key={i} className="text-primary font-black text-2xl mt-6 mb-2">{p.replace('### ', '')}</h3>;
                  }
                  if (p.startsWith('#### ')) {
                    return <h4 key={i} className="text-primary font-bold text-lg mt-4 mb-2 text-red-600">{p.replace('#### ', '')}</h4>;
                  }
                  return (
                    <p key={i} className="text-primary/80 leading-relaxed text-base font-medium">
                      {p}
                    </p>
                  );
                })}
            </div>
          </div>

          {/* Keyframes Grid */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
            {keyframes.map((kf, idx) => (
              <div key={idx} className="space-y-4 group">
                <div className="aspect-video relative rounded-2xl overflow-hidden shadow-md group-hover:scale-[1.02] transition-transform">
                  <img
                    src={`http://127.0.0.1:8000${kf.image_url}`}
                    alt={`Frame ${kf.frame_number}`}
                    className="w-full h-full object-cover"
                  />
                  <div className="absolute bottom-0 left-0 right-0 bg-black/60 backdrop-blur-sm p-2 flex justify-center">
                    <div className="flex gap-1">
                      <div className="w-1.5 h-1.5 rounded-full bg-red-500"></div>
                      <div className="w-1.5 h-1.5 rounded-full bg-blue-400"></div>
                      <div className="w-1.5 h-1.5 rounded-full bg-blue-400"></div>
                      <div className="w-1.5 h-1.5 rounded-full bg-blue-400"></div>
                    </div>
                  </div>
                </div>
                <div className="text-center">
                  <p className="font-bold text-sm text-primary">
                    Frame {kf.frame_number}
                  </p>
                  <p className="text-xs text-primary/60 font-medium">
                    ({kf.description})
                  </p>
                </div>
              </div>
            ))}
          </div>

          <div className="flex justify-center pt-4">
            <button
              onClick={onClose}
              className="text-primary font-bold hover:underline"
            >
              Close Explanation
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
