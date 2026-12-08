/**
 * How an automation reports its runs: the address it calls, and the call
 * itself, ready to paste. Written once here so that the sheet, the tests and
 * the documentation cannot drift apart.
 */

/**
 * The API's address as a script outside the browser reaches it. The browser
 * itself only ever talks to the BFF, so this is configuration, not a guess:
 * `NEXT_PUBLIC_USAGES_API_URL`, the local API by default.
 */
export const API_PUBLIC_URL = (
  process.env.NEXT_PUBLIC_USAGES_API_URL ?? "http://localhost:8010"
).replace(/\/$/, "");

/** The measure sources a run log is read from — the ones a branchement is for. */
export const API_SOURCE = "Journal d'exécution (API)";
export const isApiSource = (source: string) => source.startsWith("Journal d'exécution");

export const executionsUrl = (code: string, base = API_PUBLIC_URL) =>
  `${base}/api/v1/usages/${code}/executions`;

/** The body a call sends; a key bound to a target needs no target name. */
function body(targetName: string | null) {
  return targetName ? { count: 1, target_name: targetName } : { count: 1 };
}

export function powershellCall(code: string, targetName: string | null = null) {
  const json = JSON.stringify(body(targetName));
  return [
    `$key = "usg_…"  # la clé de cette automatisation`,
    `Invoke-RestMethod -Method Post -Uri "${executionsUrl(code)}" \``,
    `  -Headers @{ Authorization = "Bearer $key" } \``,
    `  -ContentType "application/json" -Body '${json}'`,
  ].join("\n");
}

export function pythonCall(code: string, targetName: string | null = null) {
  const payload = targetName
    ? `{"count": 1, "target_name": ${JSON.stringify(targetName)}}`
    : `{"count": 1}`;
  return [
    "import requests",
    "",
    'KEY = "usg_…"  # la clé de cette automatisation',
    "requests.post(",
    `    "${executionsUrl(code)}",`,
    '    headers={"Authorization": f"Bearer {KEY}"},',
    `    json=${payload},`,
    "    timeout=10,",
    ").raise_for_status()",
  ].join("\n");
}
