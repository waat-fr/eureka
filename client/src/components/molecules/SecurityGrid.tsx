"use client";

import { SecurityCategoryMark } from "@/components/atoms/SecurityCategoryMark";
import { gridCategory, securityCategory } from "@/lib/usages/category";
import { CHOICE, READING } from "@/lib/usages/field";
import { CATEGORIES, type SecurityAnswers } from "@/lib/usages/model";
import { GRID } from "@/lib/usages/security-grid";

interface SecurityGridProps {
  answers: SecurityAnswers;
  editable: boolean;
  onChange: (answers: Partial<SecurityAnswers>) => void;
}

/**
 * The securing grid (S1.1 v1) as one block: the six questions, then the
 * category they give and why. A closed gate reads D at once.
 */
export function SecurityGrid({ answers, editable, onChange }: SecurityGridProps) {
  const reading = gridCategory(answers) ? securityCategory(answers) : null;

  return (
    <div className="flex flex-col gap-2.5">
      {GRID.map((question, index) => {
        const id = `security-${question.key}`;
        return (
          <div key={question.key} className="flex flex-col gap-1">
            <label htmlFor={id} className="text-sm text-slate-700">
              {index + 1}. {question.label}
              {question.gate && <span className="text-slate-400"> (porte)</span>}
            </label>
            <select
              id={id}
              className={`${CHOICE} w-full`}
              disabled={!editable}
              value={answers[question.key] ?? ""}
              onChange={(event) =>
                onChange({ [question.key]: event.target.value || undefined })
              }
            >
              <option value="">Choisir</option>
              {question.options.map(([value, label]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </div>
        );
      })}
      <div className={READING}>
        {reading ? (
          <>
            <p className="flex items-center gap-2 font-medium text-slate-900">
              <SecurityCategoryMark category={reading.category} />
              Catégorie {reading.category}
              <span className="font-normal text-slate-500">
                · {CATEGORIES[reading.category]}
              </span>
            </p>
            {reading.because.map((reason) => (
              <p key={reason} className="text-xs text-slate-600">
                {reason}
              </p>
            ))}
          </>
        ) : (
          <p className="text-sm text-slate-500">
            À lire une fois les 6 questions répondues
          </p>
        )}
      </div>
    </div>
  );
}
