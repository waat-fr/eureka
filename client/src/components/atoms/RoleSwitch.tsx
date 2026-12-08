"use client";

interface RoleSwitchProps {
  /** The champion the tool is read as, or `null` for the super champion's own view. */
  preview: number | null;
  champions: { id: number; name: string }[];
  onChange: (championId: number | null) => void;
}

/**
 * A manager reading the tool through a champion's eyes: their sheets only,
 * read in full, nothing to decide. A reading, never an identity — whatever
 * is written meanwhile is still written by the manager.
 */
export function RoleSwitch({ preview, champions, onChange }: RoleSwitchProps) {
  return (
    <label className="flex items-center gap-2 text-xs text-slate-500">
      Voir en tant que
      <select
        value={preview ?? ""}
        onChange={(event) =>
          onChange(event.target.value === "" ? null : Number(event.target.value))
        }
        className="h-8 cursor-pointer rounded-md border border-slate-300 bg-white px-2 text-sm text-slate-800 hover:border-slate-400"
      >
        <option value="">Super champion</option>
        {champions.map(({ id, name }) => (
          <option key={id} value={id}>
            {name}
          </option>
        ))}
      </select>
    </label>
  );
}
