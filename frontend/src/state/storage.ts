import type { Profile } from "./types";

const KEY = "airally.profile.v1";

export function loadProfile(): Profile | null {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as { v?: number; profile?: Profile };
    if (parsed.v !== 1 || !parsed.profile) return null;
    return parsed.profile;
  } catch {
    return null;
  }
}

export function saveProfile(profile: Profile): void {
  try {
    localStorage.setItem(KEY, JSON.stringify({ v: 1, profile }));
  } catch {
    /* private mode can reject storage; the plan still runs */
  }
}
