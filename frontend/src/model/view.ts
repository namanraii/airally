import type { MessageKey } from "../i18n/en";

export type WindowKey = "exercise" | "avoid" | "commute" | "ventilation";

export type AirView = {
  aqi: {
    value: number | null;
    valid: boolean;
    category: { label: string; severity: number; icon: string } | null;
    dominant_pollutant: string | null;
  };
  smog: { level: string; index: number | null };
  series_pm25: number[];
  series_time: string[];
  windows: Record<string, { start: string; end: string; mean_pm25: number }>;
  confidence_label: string;
};

export type PlanAction = {
  id: string;
  title: string;
  steps: string[];
  impact: {
    value: number | null;
    low: number | null;
    high: number | null;
    unit: string;
    assumptions: string[];
    confidence: string;
  };
};

export type PlanView = {
  facts: {
    actions: PlanAction[];
    routine_today: Array<{ start: string; end: string; kind: string; action_ids: string[] }>;
    household: Array<{ group: string; sensitivity: string; outdoor_limit_severity: number }>;
    pm25_now: number;
  };
  narrative: { headline: string; summary: string; household_notes: Array<{ group: string; text: string }> };
  meta: { narrative_source: "gemini" | "rules"; facts_ref: string; disclaimer: string };
};

export const windowCopy: Record<WindowKey, "bestExercise" | "avoidWindow" | "commuteWindow" | "ventWindow"> = {
  exercise: "bestExercise",
  avoid: "avoidWindow",
  commute: "commuteWindow",
  ventilation: "ventWindow",
};

export function roundish(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return "—";
  return String(Math.round(value));
}

export function pollutantName(key: string | null | undefined): string {
  if (!key) return "—";
  if (key === "pm2_5") return "PM2.5";
  if (key === "pm10") return "PM10";
  if (key === "no2") return "NO₂";
  if (key === "o3") return "O₃";
  return key;
}

export function memberKey(group: string): MessageKey {
  if (group === "older_adult") return "older";
  if (group === "infant") return "infant";
  if (group === "child") return "child";
  return "adult";
}

export function listedWindows(air: AirView | null): Array<{ key: WindowKey; start: string; end: string; mean_pm25: number }> {
  return (["exercise", "ventilation", "commute", "avoid"] as const).flatMap((key) => {
    const item = air?.windows[key];
    return item ? [{ key, ...item }] : [];
  });
}

export function isWindowKey(kind: string): kind is WindowKey {
  return kind === "exercise" || kind === "avoid" || kind === "commute" || kind === "ventilation";
}
