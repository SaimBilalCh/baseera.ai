"use client";

import { AlertTriangle, X } from "lucide-react";

interface ConfirmationModalProps {
  isOpen: boolean;
  onClose: () => void;
  onConfirm: () => void;
  title: string;
  message: string;
  confirmText?: string;
  cancelText?: string;
}

export function ConfirmationModal({
  isOpen,
  onClose,
  onConfirm,
  title,
  message,
  confirmText = "Confirm",
  cancelText = "Cancel",
}: ConfirmationModalProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/60 backdrop-blur-sm animate-in fade-in duration-200">
      <div
        className="relative bg-(--background) border border-primary/20 rounded-sm shadow-2xl max-w-md w-full p-8 space-y-6 animate-in zoom-in-95 duration-200"
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={onClose}
          className="absolute top-6 right-6 p-2 rounded-full hover:bg-secondary/50 text-(--primary)/60 hover:text-(--primary) transition-colors"
        >
          <X size={20} />
        </button>

        <div className="flex flex-col items-center text-center space-y-4">
          <div className="w-16 h-16 bg-red-500/10 rounded-2xl flex items-center justify-center">
            <AlertTriangle className="w-8 h-8 text-red-500" />
          </div>

          <h3 className="text-2xl font-bold text-(--primary)">{title}</h3>
          <p className="text-(--primary)/70 font-medium">{message}</p>
        </div>

        <div className="flex gap-4 pt-2">
          <button
            onClick={onClose}
            className="cursor-pointer flex-1 px-6 py-4 bg-(--secondary)/50 hover:bg-(--secondary) rounded-sm text-(--primary) font-bold transition-colors"
          >
            {cancelText}
          </button>
          <button
            onClick={() => {
              onConfirm();
              onClose();
            }}
            className="w-auto cursor-pointer flex-1 px-6 py-4 bg-red-600 hover:bg-red-700 text-white rounded-sm font-bold shadow-lg shadow-red-500/20 transition-all active:scale-95"
          >
            {confirmText}
          </button>
        </div>
      </div>
    </div>
  );
}
