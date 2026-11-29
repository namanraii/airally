import type { AirResponse, PlanResponse } from "../api/generated";
import type { MessageKey } from "../i18n/en";

export type WindowKey = "exercise" | "avoid" | "commute" | "ventilation";

/** The screens read the API models directly, so a renamed field fails the typecheck. */
export type AirView = AirResponse;
export type PlanView = PlanResponse;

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

type WindowSource = { windows: Record<string, { start: string; end: string; mean_pm25: number }> };

export function listedWindows(air: WindowSource | null): Array<{ key: WindowKey; start: string; end: string; mean_pm25: number }> {
  return (["exercise", "ventilation", "commute", "avoid"] as const).flatMap((key) => {
    const item = air?.windows[key];
    return item ? [{ key, ...item }] : [];
  });
}

export function isWindowKey(kind: string): kind is WindowKey {
  return kind === "exercise" || kind === "avoid" || kind === "commute" || kind === "ventilation";
}
