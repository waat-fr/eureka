import { longDate } from "@/lib/usages/dates";
import { STATUSES, type UsageCase } from "@/lib/usages/model";

/** Every change of status, newest first, with who and why. */
export function UsageHistoryTab({ usage }: { usage: UsageCase }) {
  return (
    <ol className="flex flex-col">
      {[...usage.history].reverse().map((line, index, all) => (
        <li key={index} className="relative grid grid-cols-[16px_1fr] gap-3 pb-4">
          {index < all.length - 1 && (
            <span
              aria-hidden
              className="absolute top-4 bottom-0 left-[4.5px] w-px bg-slate-200"
            />
          )}
          <span
            aria-hidden
            className={`mt-1.5 size-2.5 rounded-full ${STATUSES[line.status].dot}`}
          />
          <div>
            <p className="text-sm">
              <span className="font-medium text-slate-900">
                {STATUSES[line.status].label}
              </span>
              <span className="text-slate-500">
                {" "}
                · {longDate(line.date)} · {line.by}
              </span>
            </p>
            {line.reason && <p className="text-sm text-slate-600">{line.reason}</p>}
          </div>
        </li>
      ))}
    </ol>
  );
}
