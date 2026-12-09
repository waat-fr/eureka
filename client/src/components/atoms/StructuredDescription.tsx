import { blocksOf } from "@/lib/usages/description";

/**
 * A sheet's description, laid out in the parts it was written in: the heading
 * of each part, its paragraphs, its lists. A description in one go reads as it
 * was typed.
 */
export function StructuredDescription({ text }: { text: string }) {
  return (
    <div className="flex flex-col gap-1.5 text-sm leading-relaxed text-slate-800">
      {blocksOf(text).map((block, index) =>
        block.kind === "heading" ? (
          <h4
            key={index}
            className="pt-2 text-xs font-semibold uppercase tracking-wide text-slate-500 first:pt-0"
          >
            {block.text}
          </h4>
        ) : block.kind === "list" ? (
          <ul key={index} className="flex list-disc flex-col gap-1 pl-5">
            {block.items.map((item, at) => (
              <li key={at}>{item}</li>
            ))}
          </ul>
        ) : (
          <p key={index}>{block.text}</p>
        ),
      )}
    </div>
  );
}
