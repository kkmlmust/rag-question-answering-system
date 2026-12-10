import { ChevronIcon, FileIcon } from "../icons";
import type { Source } from "../types";

export function SourceCard({ source, index }: { source: Source; index: number }) {
  return (
    <details className="group rounded-lg border border-stone-200 bg-stone-50/70 transition open:bg-white">
      <summary className="flex cursor-pointer list-none items-center gap-2 rounded-lg px-3 py-2 text-[11.5px] text-stone-600 hover:bg-stone-100/70 [&::-webkit-details-marker]:hidden">
        <span className="flex size-4 shrink-0 items-center justify-center rounded bg-stone-200 font-mono text-[9px] font-semibold text-stone-600">
          {index}
        </span>
        <FileIcon className="size-3.5 shrink-0 text-stone-400" />
        <span className="min-w-0 truncate font-medium text-stone-700">
          {source.filename}
        </span>
        {source.page !== null && (
          <span className="shrink-0 rounded bg-stone-200/80 px-1.5 py-0.5 text-[10px] font-medium text-stone-600">
            p. {source.page}
          </span>
        )}
        <span
          className="ml-auto shrink-0 font-mono text-[10px] text-stone-400"
          title="Cosine similarity score"
        >
          {source.score.toFixed(3)}
        </span>
        <ChevronIcon className="size-3 shrink-0 text-stone-400 transition group-open:rotate-90" />
      </summary>
      <div className="border-t border-stone-200 px-3 py-2.5">
        {source.headings.length > 0 && (
          <p className="mb-1.5 text-[10px] tracking-wide text-stone-400 uppercase">
            {source.headings.join(" › ")}
          </p>
        )}
        <p className="max-h-56 overflow-y-auto text-[12px] leading-relaxed whitespace-pre-wrap text-stone-600">
          {source.text}
        </p>
      </div>
    </details>
  );
}
