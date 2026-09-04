export type Totals = {
  billed_usd: string;
  rated_usd: string;
  spend_usd: string;
  labor_value_usd: string;
  seconds_saved: number;
  baseline_seconds: number;
  observed_seconds: number;
  timed_workflows: number;
  input_tokens: number;
  output_tokens: number;
  requests: number;
  roi_percent: string | null;
};

export type Rate = {
  model: string;
  effective_on: string;
  input_per_million: string;
  output_per_million: string;
};

export type Catalog = {
  labor_rates: Record<string, string>;
  rates: Rate[];
  currency: "USD";
};

export type DailyTotals = { day: string; totals: Totals };
export type DepartmentTotals = { department: string; totals: Totals };
export type Report = {
  start: string | null;
  end: string | null;
  totals: Totals;
  days: DailyTotals[];
  departments: DepartmentTotals[];
};

export type Filters = { start: string; end: string; department: string };

export async function fetchJson<T>(url: string, signal?: AbortSignal): Promise<T> {
  const response = await fetch(url, { signal });
  if (!response.ok) {
    const problem = (await response.json().catch(() => null)) as { detail?: unknown } | null;
    const message = typeof problem?.detail === "string" ? problem.detail : "The ledger could not be loaded.";
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

const usd = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const dollars = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  maximumFractionDigits: 0
});
const count = new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 });
const shortDate = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", timeZone: "UTC" });

export const money = (amount: string | number) => usd.format(Number(amount));
export const wholeDollars = (amount: number) => dollars.format(amount);
export const compact = (amount: number) => count.format(amount);
export const formatDay = (day: string) => shortDate.format(new Date(day));
export const hours = (seconds: number) => `${(seconds / 3600).toFixed(1)} h`;
export const percent = (amount: string | null) => amount === null ? "N/A" : `${Number(amount).toFixed(1)}%`;
