import { useEffect, useState, type Dispatch, type SetStateAction } from "react";
import { apiGet, apiPost, ApiError, readChat } from "../api/client";
import { translate, type Copy, type Language } from "../i18n";
import type { AirView, PlanView } from "../model/view";
import { loadProfile, saveProfile } from "./storage";
import { delhi, quickProfile, type Place, type Profile } from "./types";

type Bag = {
  language: Language;
  setLanguage: Dispatch<SetStateAction<Language>>;
  theme: string;
  setTheme: Dispatch<SetStateAction<string>>;
  profile: Profile;
  setProfile: Dispatch<SetStateAction<Profile>>;
  place: Place;
  setPlace: Dispatch<SetStateAction<Place>>;
  query: string;
  setQuery: Dispatch<SetStateAction<string>>;
  places: Place[];
  setPlaces: Dispatch<SetStateAction<Place[]>>;
  air: AirView | null;
  setAir: Dispatch<SetStateAction<AirView | null>>;
  plan: PlanView | null;
  setPlan: Dispatch<SetStateAction<PlanView | null>>;
  error: string;
  setError: Dispatch<SetStateAction<string>>;
  status: string;
  setStatus: Dispatch<SetStateAction<string>>;
  chat: string[];
  setChat: Dispatch<SetStateAction<string[]>>;
  draft: string;
  setDraft: Dispatch<SetStateAction<string>>;
  brief: string;
  setBrief: Dispatch<SetStateAction<string>>;
  cadr: number;
  setCadr: Dispatch<SetStateAction<number>>;
  indoor: string;
  setIndoor: Dispatch<SetStateAction<string>>;
  t: Copy;
};

function useBag(): Bag {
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
  return {
    language, setLanguage, theme, setTheme, profile, setProfile, place, setPlace, query, setQuery, places, setPlaces,
    air, setAir, plan, setPlan, error, setError, status, setStatus, chat, setChat, draft, setDraft, brief, setBrief,
    cadr, setCadr, indoor, setIndoor, t,
  };
}

async function fetchAir(bag: Bag, next = bag.place) {
  bag.setStatus(bag.t("loading"));
  bag.setError("");
  try {
    bag.setAir(await apiGet<AirView>(`/api/v1/air?lat=${next.lat}&lon=${next.lon}&country=${next.country}`));
    bag.setStatus("");
  } catch (err) {
    bag.setError(err instanceof ApiError ? err.message : bag.t("error"));
  }
}

async function fetchPlan(bag: Bag, nextPlace = bag.place, nextProfile = bag.profile) {
  bag.setStatus(bag.t("planLoading"));
  saveProfile(nextProfile);
  try {
    bag.setPlan(await apiPost<PlanView>("/api/v1/plan", { location: nextPlace, profile: nextProfile, language: bag.language }));
    bag.setStatus("");
  } catch (err) {
    bag.setError(err instanceof ApiError ? err.message : bag.t("error"));
  }
}

function searchCities(bag: Bag, value: string) {
  bag.setQuery(value);
  if (value.trim().length < 2) {
    bag.setPlaces([]);
    return;
  }
  void apiGet<{ results: Place[] }>(`/api/v1/locations/search?q=${encodeURIComponent(value)}`)
    .then((data) => bag.setPlaces(data.results))
    .catch(() => bag.setPlaces([]));
}

function quickStart(bag: Bag) {
  const home = quickProfile();
  bag.setPlace(delhi);
  bag.setProfile(home);
  void fetchAir(bag, delhi);
  void fetchPlan(bag, delhi, home);
}

function pickPlace(bag: Bag, item: Place) {
  bag.setPlace(item);
  bag.setQuery(item.label);
  bag.setPlaces([]);
  void fetchAir(bag, item);
}

function slideCadr(bag: Bag, next: number) {
  bag.setCadr(next);
  bag.setIndoor(bag.t("update"));
  void apiPost<{ estimate: number; low: number; high: number; reduction_pct: number }>("/api/v1/simulate/indoor", {
    c_out: bag.plan?.facts.pm25_now ?? bag.air?.series_pm25[0] ?? 100,
    room_area_m2: bag.profile.main_room_area_m2,
    leakiness: bag.profile.leakiness,
    cadr_m3h: next,
  })
    .then((data) => bag.setIndoor(`${data.estimate.toFixed(0)} (${data.low.toFixed(0)}–${data.high.toFixed(0)}), ${data.reduction_pct.toFixed(0)}%`))
    .catch(() => bag.setIndoor(bag.t("error")));
}

function generateBrief(bag: Bag) {
  void apiPost<{ notice_en: string; notice_hi: string; caveat: string }>("/api/v1/community-brief", {
    location: bag.place,
    community_type: "school",
    size_band: "medium",
    language: bag.language,
  }).then((data) => bag.setBrief(`${bag.language === "hi" ? data.notice_hi : data.notice_en} ${data.caveat}`));
}

function sendChat(bag: Bag, message: string) {
  bag.setDraft("");
  bag.setChat((lines) => [...lines, message]);
  void fetch("/api/v1/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message,
      language: bag.language,
      pm25_now: bag.plan?.facts.pm25_now ?? 100,
      room_area_m2: bag.profile.main_room_area_m2,
      series_pm25: bag.air?.series_pm25 ?? [],
      commute_mode: bag.profile.commute_mode,
      commute_km: bag.profile.commute_km_one_way,
      commute_days: bag.profile.commute_days_per_week,
    }),
  }).then(async (response) => {
    const text = await readChat(response, () => undefined);
    bag.setChat((lines) => [...lines, text]);
  });
}

export function useBriefing() {
  const bag = useBag();
  useEffect(() => {
    document.documentElement.lang = bag.language;
    document.documentElement.dataset.theme = bag.theme;
  }, [bag.language, bag.theme]);
  return {
    t: bag.t,
    language: bag.language,
    setLanguage: bag.setLanguage,
    theme: bag.theme,
    setTheme: bag.setTheme,
    profile: bag.profile,
    place: bag.place,
    query: bag.query,
    places: bag.places,
    air: bag.air,
    plan: bag.plan,
    error: bag.error,
    status: bag.status,
    chat: bag.chat,
    draft: bag.draft,
    setDraft: bag.setDraft,
    brief: bag.brief,
    cadr: bag.cadr,
    indoor: bag.indoor,
    loadAir: (next?: Place) => void fetchAir(bag, next ?? bag.place),
    loadPlan: () => void fetchPlan(bag),
    patch: (partial: Partial<Profile>) => bag.setProfile({ ...bag.profile, ...partial }),
    search: (value: string) => searchCities(bag, value),
    quickStart: () => quickStart(bag),
    pickPlace: (item: Place) => pickPlace(bag, item),
    slideCadr: (next: number) => slideCadr(bag, next),
    generateBrief: () => generateBrief(bag),
    sendChat: (message: string) => sendChat(bag, message),
  };
}
