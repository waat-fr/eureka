"use client";

import { Check, Copy } from "lucide-react";

import { useCopy } from "@/lib/use-copy";

interface CopyableCodeProps {
  /** What the block is, read before the code: « PowerShell », « Python ». */
  label: string;
  code: string;
}

/** A few lines meant to be pasted somewhere else, whole, with a copy button. */
export function CopyableCode({ label, code }: CopyableCodeProps) {
  const { copied, copy } = useCopy(code);

  return (
    <figure className="min-w-0 rounded-md border border-slate-300 bg-slate-50">
      <figcaption className="flex items-center justify-between border-b border-slate-200 px-3 py-1.5 text-xs text-slate-500">
        {label}
        <button
          type="button"
          onClick={copy}
          className="flex cursor-pointer items-center gap-1 rounded px-1.5 py-0.5 text-slate-600 hover:bg-white hover:text-slate-900"
        >
          {copied ? (
            <>
              <Check className="size-3.5" aria-hidden />
              Copié
            </>
          ) : (
            <>
              <Copy className="size-3.5" aria-hidden />
              Copier
            </>
          )}
        </button>
      </figcaption>
      <pre className="overflow-x-auto px-3 py-2 font-mono text-xs leading-relaxed text-slate-800">
        {code}
      </pre>
    </figure>
  );
}
