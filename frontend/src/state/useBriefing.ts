import { useEffect, useState } from "react";
import { apiGet, apiPost, ApiError, readChat } from "../api/client";
import { translate, type Copy, type Language } from "../i18n";
import type { AirView, PlanView } from "../model/view";
import { loadProfile, saveProfile } from "./storage";
import { delhi, quickProfile, type Place, type Profile } from "./types";

export function useBriefing() {
  const [language, setLanguage] = useState<Language>("en");
  const [theme, setTheme] = useState("system");
  const [profile, setProfile] = useState<Profile>(loadProfile() ?? quickProfile());
  const [place, setPlace] = useState<Place>(delhi);
  const [query, setQuery] = useState("");
  const [places, setPlaces] = useState<Place[]>([]);
  const [air, setAir] = useState<AirView | null>(null);
  const [plan, setPlan] = useState<PlanView | null>(null);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [chat, setChat] = useState<string[]>([]);
  const [draft, setDraft] = useState("");
  const [brief, setBrief] = useState("");
  const [cadr, setCadr] = useState(200);
  const [indoor, setIndoor] = useState("");
  const t: Copy = (key) => translate(language, key);

  useEffect(() => {
    document.documentElement.lang = language;
    document.documentElement.dataset.theme = theme;
  }, [language, theme]);

  async function loadAir(next = place) {
    setStatus(t("loading"));
    setError("");
    try {
      setAir(await apiGet<AirView>(`/api/v1/air?lat=${next.lat}&lon=${next.lon}&country=${next.country}`));
      setStatus("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("error"));
    }
  }

  async function loadPlan(nextPlace = place, nextProfile = profile) {
    setStatus(t("planLoading"));
    saveProfile(nextProfile);
    try {
      setPlan(await apiPost<PlanView>("/api/v1/plan", { location: nextPlace, profile: nextProfile, language }));
      setStatus("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("error"));
    }
  }

  function patch(partial: Partial<Profile>) {
    setProfile({ ...profile, ...partial });
  }

  function search(value: string) {
    setQuery(value);
    if (value.trim().length < 2) {
      setPlaces([]);
      return;
    }
    void apiGet<{ results: Place[] }>(`/api/v1/locations/search?q=${encodeURIComponent(value)}`)
      .then((data) => setPlaces(data.results))
      .catch(() => setPlaces([]));
  }

  function quickStart() {
    const home = quickProfile();
    setPlace(delhi);
    setProfile(home);
    void loadAir(delhi);
    void loadPlan(delhi, home);
  }

  function pickPlace(item: Place) {
    setPlace(item);
    setQuery(item.label);
    setPlaces([]);
    void loadAir(item);
  }

  function slideCadr(next: number) {
    setCadr(next);
    setIndoor(t("update"));
    void apiPost<{ estimate: number; low: number; high: number; reduction_pct: number }>("/api/v1/simulate/indoor", {
      c_out: plan?.facts.pm25_now ?? air?.series_pm25[0] ?? 100,
      room_area_m2: profile.main_room_area_m2,
      leakiness: profile.leakiness,
      cadr_m3h: next,
    })
      .then((data) => setIndoor(`${data.estimate.toFixed(0)} (${data.low.toFixed(0)}–${data.high.toFixed(0)}), ${data.reduction_pct.toFixed(0)}%`))
      .catch(() => setIndoor(t("error")));
  }

  function generateBrief() {
    void apiPost<{ notice_en: string; notice_hi: string; caveat: string }>("/api/v1/community-brief", {
      location: place,
      community_type: "school",
      size_band: "medium",
      language,
    }).then((data) => setBrief(`${language === "hi" ? data.notice_hi : data.notice_en} ${data.caveat}`));
  }

  function sendChat(message: string) {
    setDraft("");
    setChat((lines) => [...lines, message]);
    void fetch("/api/v1/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message,
        language,
        pm25_now: plan?.facts.pm25_now ?? 100,
        room_area_m2: profile.main_room_area_m2,
        series_pm25: air?.series_pm25 ?? [],
        commute_mode: profile.commute_mode,
        commute_km: profile.commute_km_one_way,
        commute_days: profile.commute_days_per_week,
      }),
    }).then(async (response) => {
      const text = await readChat(response, () => undefined);
      setChat((lines) => [...lines, text]);
    });
  }

  return {
    t, language, setLanguage, theme, setTheme, profile, place, query, places, air, plan, error, status, chat, draft, setDraft, brief, cadr, indoor,
    loadAir, loadPlan, patch, search, quickStart, pickPlace, slideCadr, generateBrief, sendChat,
  };
}
