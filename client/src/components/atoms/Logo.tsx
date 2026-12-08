interface LogoProps {
  /** Sizing and colour come from the caller: the mark is drawn in `currentColor`. */
  className?: string;
}

/** The field the letter is drawn on: seven columns of a grid. */
const COLUMNS = 7;

const STEP = 64 / COLUMNS;
const CELL = STEP * 0.78;

/**
 * The cells the letter lights up, as `[column, row]`, grouped by row: the
 * literal draws on the page the E it draws on the screen.
 */
// prettier-ignore
const CELLS: ReadonlyArray<readonly [number, number]> = [
  [1, 1], [2, 1], [3, 1], [4, 1], [5, 1],
  [1, 2],
  [1, 3], [2, 3], [3, 3], [4, 3],
  [1, 4],
  [1, 5], [2, 5], [3, 5], [4, 5], [5, 5],
];

/**
 * The application's mark: the capital E of Eureka, drawn in the cells of a
 * grid — the same construction as Ganesh's G, so the two tools read as
 * siblings, and a different letter, so neither is taken for the other.
 *
 * One cut only, the coarse one. The mark is never drawn larger than the
 * sidebar and the favicon ask for, and under 24 pixels the empty cells of a
 * finer grid stop reading as a grid and start reading as dirt.
 *
 * It is decorative: what names the application is the text beside it, and the
 * page title. Nothing here is announced twice.
 */
export function Logo({ className }: LogoProps) {
  return (
    <svg viewBox="0 0 64 64" className={className} fill="currentColor" aria-hidden>
      {CELLS.map(([column, row]) => (
        <rect
          key={`${column}-${row}`}
          x={(column + 0.5) * STEP - CELL / 2}
          y={(row + 0.5) * STEP - CELL / 2}
          width={CELL}
          height={CELL}
          rx={CELL * 0.16}
        />
      ))}
    </svg>
  );
}
