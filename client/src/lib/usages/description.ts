/**
 * How a description written in parts is read.
 *
 * A sheet's description is plain text: a champion types it in one go, and a
 * longer one is laid out by convention — a line closed by a colon heads a part,
 * a line opened by a dash is an item. Nothing else is parsed: a description
 * that follows no convention reads as the paragraphs it was written in.
 */
export type DescriptionBlock =
  | { kind: "heading"; text: string }
  | { kind: "text"; text: string }
  | { kind: "list"; items: string[] };

const HEADING = /^(.+?)\s*:$/;
const ITEM = /^[–—•-]\s+(.*)$/;

export function blocksOf(description: string): DescriptionBlock[] {
  const blocks: DescriptionBlock[] = [];
  for (const raw of description.split("\n")) {
    const line = raw.trim();
    if (!line) continue;
    const item = ITEM.exec(line);
    const heading = HEADING.exec(line);
    const last = blocks.at(-1);
    if (item && last?.kind === "list") last.items.push(item[1]);
    else if (item) blocks.push({ kind: "list", items: [item[1]] });
    else if (heading) blocks.push({ kind: "heading", text: heading[1] });
    else blocks.push({ kind: "text", text: line });
  }
  return blocks;
}
