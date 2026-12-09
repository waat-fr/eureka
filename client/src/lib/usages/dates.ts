/**
 * The day the demonstration is read on. Fixed, so that the alerts and the
 * progress bars say the same thing to whoever opens the mock-up.
 */
export const DEMO_TODAY = "2027-05-17";

const at = (day: string) =>
  Date.UTC(+day.slice(0, 4), +day.slice(5, 7) - 1, +day.slice(8, 10));

export const daysBetween = (from: string, to: string) =>
  Math.round((at(to) - at(from)) / 86_400_000);

export function addDays(day: string, count: number): string {
  return new Date(at(day) + count * 86_400_000).toISOString().slice(0, 10);
}

/** « 17/05/2027 » */
export const longDate = (day: string) => day.split("-").reverse().join("/");

/** « 17/05 », on a card where the year goes without saying. */
export const shortDate = (day: string) => `${day.slice(8, 10)}/${day.slice(5, 7)}`;

/** « 2027-05 », the month a day falls in. */
export const monthOf = (day: string) => day.slice(0, 7);

/** The month before, « 2027-01 » → « 2026-12 ». */
export function previousMonth(month: string): string {
  const [year, number] = month.split("-").map(Number);
  return number === 1
    ? `${year - 1}-12`
    : `${year}-${String(number - 1).padStart(2, "0")}`;
}

/** The `count` months ending with the one `today` falls in, oldest first. */
export function lastMonths(today: string, count: number): string[] {
  const months = [monthOf(today)];
  while (months.length < count) months.unshift(previousMonth(months[0]));
  return months;
}

/** The last day of a month, « 2027-02 » → « 2027-02-28 ». */
export function endOfMonth(month: string): string {
  const [year, number] = month.split("-").map(Number);
  return new Date(Date.UTC(year, number, 0)).toISOString().slice(0, 10);
}

const MONTH_NAMES = [
  "Janv.",
  "Févr.",
  "Mars",
  "Avr.",
  "Mai",
  "Juin",
  "Juil.",
  "Août",
  "Sept.",
  "Oct.",
  "Nov.",
  "Déc.",
];

/** « Mai », the short name a chart axis carries. */
export const shortMonth = (month: string) => MONTH_NAMES[Number(month.slice(5, 7)) - 1];

/** Today on the Paris clock, « 2026-12-02 »: the day the team reads its cases on. */
export const parisToday = () =>
  new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Paris" }).format(new Date());

/** « décembre », the month said in full inside a sentence. */
export const longMonth = (month: string) =>
  new Intl.DateTimeFormat("fr-FR", { month: "long", timeZone: "UTC" }).format(
    new Date(`${month}-01T00:00:00Z`),
  );
