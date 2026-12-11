"use client";

import { ClearFilters } from "@/components/atoms/ClearFilters";
import { FilterSelect } from "@/components/atoms/FilterSelect";
import { FilteredCount } from "@/components/atoms/FilteredCount";
import type { UsageFilters as Filters } from "@/lib/use-usages";
import {
  CATEGORIES,
  LEVELS,
  LEVEL_NAMES,
  POLES,
  type Level,
  type Pole,
  type SecurityCategory,
} from "@/lib/usages/model";

interface UsageFiltersProps {
  filters: Filters;
  owners: string[];
  showOwners: boolean;
  hasFilter: boolean;
  visible: number;
  total: number;
  onChange: (filters: Partial<Filters>) => void;
  onClear: () => void;
}

/** The criteria of the board and of the list: one row, the count at the far end. */
export function UsageFilters({
  filters,
  owners,
  showOwners,
  hasFilter,
  visible,
  total,
  onChange,
  onClear,
}: UsageFiltersProps) {
  return (
    <div className="mb-4 flex flex-wrap items-center gap-2">
      <div role="search" aria-label="Filtrer les cas" className="contents">
        <FilterSelect
          label="Pôle"
          options={POLES.map(({ value, label, bullet }) => ({
            value,
            label,
            thumbnail: (
              <span
                className={`size-2.5 shrink-0 rounded-[3px] ${bullet}`}
                aria-hidden
              />
            ),
          }))}
          values={filters.poles}
          onChange={(values) => onChange({ poles: values as Pole[] })}
        />
        <FilterSelect
          label="Type de réponse"
          options={LEVELS.map((level) => ({ value: level, label: LEVEL_NAMES[level] }))}
          values={filters.levels}
          onChange={(values) => onChange({ levels: values as Level[] })}
        />
        <FilterSelect
          label="Catégorie"
          options={(Object.keys(CATEGORIES) as SecurityCategory[]).map((category) => ({
            value: category,
            label: `${category} · ${CATEGORIES[category]}`,
          }))}
          values={filters.categories}
          onChange={(values) => onChange({ categories: values as SecurityCategory[] })}
        />
        {showOwners && (
          <FilterSelect
            label="Propriétaire"
            options={owners.map((owner) => ({ value: owner, label: owner }))}
            values={filters.owners}
            onChange={(values) => onChange({ owners: values })}
          />
        )}
        {hasFilter && <ClearFilters onClear={onClear} />}
      </div>

      <div className="ml-auto flex items-center gap-2">
        {hasFilter && (
          <FilteredCount visible={visible} total={total} one="cas" many="cas" />
        )}
      </div>
    </div>
  );
}
