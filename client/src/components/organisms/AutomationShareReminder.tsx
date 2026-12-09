"use client";

import { AutomationSharePicker } from "@/components/atoms/AutomationSharePicker";
import { STRONG_RULE } from "@/lib/table-frame";
import { useAutomationShare } from "@/lib/use-automation-share";
import { longMonth } from "@/lib/usages/dates";

/**
 * The monthly question, put to a champion who has not answered it yet.
 *
 * It comes to them wherever they are, in a corner, as Ganesh asks for the
 * mood: a screen of its own would be one nobody opens. « Plus tard » puts it
 * off until the next month in this browser; it never answers for them.
 */
export function AutomationShareReminder() {
  const question = useAutomationShare();

  if (!question.show || !question.month) return null;

  return (
    <section
      role="status"
      aria-label="Temps passé sur l'automatisation"
      className={`fixed right-4 bottom-4 z-30 w-80 max-w-[calc(100vw-2rem)] rounded-xl border bg-white p-3 shadow-lg ${STRONG_RULE}`}
    >
      <header className="mb-2">
        <h2 className="text-sm font-medium text-slate-800">
          Combien de votre temps est allé à l&apos;IA et à l&apos;automatisation en{" "}
          {longMonth(question.month)}&nbsp;?
        </h2>
        <p className="text-xs text-slate-500">
          Une réponse par mois. Le super champion lit les réponses, champion par
          champion.
        </p>
      </header>

      <AutomationSharePicker
        value={null}
        disabled={question.saving}
        onPick={(share) => void question.answer(share)}
      />

      <button
        type="button"
        onClick={question.later}
        className="mt-2 cursor-pointer text-xs text-slate-400 underline-offset-2 hover:text-slate-600 hover:underline"
      >
        Plus tard
      </button>
    </section>
  );
}
