import { useEffect, useState } from "react";
import { apiGet, apiPost, ApiError, readChat } from "./api/client";
import { AqiBadge } from "./components/AqiBadge";
import { Chart } from "./components/Chart";
import { translate, type Language } from "./i18n";
import { delhi, quickProfile, type Place, type Profile } from "./state/types";
import { loadProfile, saveProfile } from "./state/storage";

type Air = {
  aqi: { value: number | null; valid: boolean; category: { label: string; severity: number; icon: string } | null; dominant_pollutant: string | null };
  smog: { level: string; index: number | null };
  series_pm25: number[];
  series_time: string[];
  windows: Record<string, { start: string; end: string; mean_pm25: number }>;
  confidence_label: string;
};
type Plan = {
  facts: {
    actions: Array<{ id: string; title: string; steps: string[]; impact: { value: number | null; low: number | null; high: number | null; unit: string; assumptions: string[]; confidence: string } }>;
    routine_today: Array<{ start: string; end: string; kind: string; action_ids: string[] }>;
    household: Array<{ group: string; sensitivity: string; outdoor_limit_severity: number }>;
    pm25_now: number;
  };
  narrative: { headline: string; summary: string; household_notes: Array<{ group: string; text: string }> };
  meta: { narrative_source: "gemini" | "rules"; facts_ref: string; disclaimer: string };
};
type WindowKey = "exercise" | "avoid" | "commute" | "ventilation";

function roundish(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return "—";
  return String(Math.round(value));
}

function pollutantName(key: string | null | undefined): string {
  if (!key) return "—";
  if (key === "pm2_5") return "PM2.5";
  if (key === "pm10") return "PM10";
  if (key === "no2") return "NO₂";
  if (key === "o3") return "O₃";
  return key;
}

const windowCopy: Record<WindowKey, "bestExercise" | "avoidWindow" | "commuteWindow" | "ventWindow"> = {
  exercise: "bestExercise",
  avoid: "avoidWindow",
  commute: "commuteWindow",
  ventilation: "ventWindow",
};

export function App() {
  const [language, setLanguage] = useState<Language>("en");
  const [theme, setTheme] = useState("system");
  const [profile, setProfile] = useState<Profile>(loadProfile() ?? quickProfile());
  const [place, setPlace] = useState<Place>(delhi);
  const [query, setQuery] = useState("");
  const [places, setPlaces] = useState<Place[]>([]);
  const [air, setAir] = useState<Air | null>(null);
  const [plan, setPlan] = useState<Plan | null>(null);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [chat, setChat] = useState<string[]>([]);
  const [draft, setDraft] = useState("");
  const [brief, setBrief] = useState("");
  const [cadr, setCadr] = useState(200);
  const [indoor, setIndoor] = useState("");
  const t = (key: Parameters<typeof translate>[1]) => translate(language, key);

  useEffect(() => {
    document.documentElement.lang = language;
    document.documentElement.dataset.theme = theme;
  }, [language, theme]);

  async function loadAir(next = place) {
    setStatus(t("loading"));
    setError("");
    try {
      setAir(await apiGet<Air>(`/api/v1/air?lat=${next.lat}&lon=${next.lon}&country=${next.country}`));
      setStatus("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("error"));
    }
  }

  async function loadPlan(nextPlace = place, nextProfile = profile) {
    setStatus(t("planLoading"));
    saveProfile(nextProfile);
    try {
      setPlan(await apiPost<Plan>("/api/v1/plan", { location: nextPlace, profile: nextProfile, language }));
      setStatus("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : t("error"));
    }
  }

  function patch(partial: Partial<Profile>) {
    setProfile({ ...profile, ...partial });
  }

  const category = air?.aqi.category;
  const windows = (["exercise", "ventilation", "commute", "avoid"] as WindowKey[]).flatMap((key) => {
    const item = air?.windows[key];
    return item ? [{ key, ...item }] : [];
  });

  return (
    <div className="app">
      <a className="skip" href="#main">{t("skip")}</a>
      <header className="mast">
        <div className="brand">
          <span className="mark" aria-hidden="true">Aa</span>
          <div>
            <h1>{t("appName")}</h1>
            <p className="tag">{place.label}</p>
          </div>
        </div>
        <div className="tools">
          <select aria-label={t("language")} value={language} onChange={(event) => setLanguage(event.target.value as Language)}>
            <option value="en">English</option>
            <option value="hi">हिन्दी</option>
          </select>
          <select aria-label={t("theme")} value={theme} onChange={(event) => setTheme(event.target.value)}>
            <option value="system">{t("themeSystem")}</option>
            <option value="light">{t("themeLight")}</option>
            <option value="dark">{t("themeDark")}</option>
            <option value="contrast">{t("themeContrast")}</option>
          </select>
        </div>
      </header>
      <div className="frame">
        <nav className="rail" aria-label="Sections">
          <a href="#setup">{t("navSetup")}</a>
          <a href="#air">{t("navAir")}</a>
          <a href="#forecast">{t("navForecast")}</a>
          <a href="#plan">{t("navPlan")}</a>
          <a href="#household">{t("navHome")}</a>
          <a href="#impact">{t("navImpact")}</a>
          <a href="#lab">{t("navLab")}</a>
          <a href="#community">{t("navCommunity")}</a>
          <a href="#chat">{t("navChat")}</a>
        </nav>
        <main id="main" className="page">
          <p className="sr-only" aria-live="polite">{status}</p>
          {error ? <p className="error" role="alert">{error} <button type="button" onClick={() => void loadAir()}>{t("retry")}</button></p> : null}

          <section id="setup" className="panel">
            <h2>{t("navSetup")}</h2>
            <div className="row">
              <label className="field grow">{t("cityLabel")}
                <input aria-label={t("cityLabel")} value={query} placeholder={t("cityHint")} onChange={(event) => {
                  const value = event.target.value;
                  setQuery(value);
                  if (value.trim().length < 2) { setPlaces([]); return; }
                  void apiGet<{ results: Place[] }>(`/api/v1/locations/search?q=${encodeURIComponent(value)}`).then((data) => setPlaces(data.results)).catch(() => setPlaces([]));
                }} />
              </label>
              <button type="button" className="primary" onClick={() => { const home = quickProfile(); setPlace(delhi); setProfile(home); void loadAir(delhi); void loadPlan(delhi, home); }}>{t("quick")}</button>
              <button type="button" onClick={() => void loadPlan()}>{t("build")}</button>
            </div>
            {places.length > 0 ? <ul className="city-list">{places.map((item) => <li key={`${item.label}-${item.lat}`}><button type="button" onClick={() => { setPlace(item); setQuery(item.label); setPlaces([]); void loadAir(item); }}>{item.label}</button></li>)}</ul> : null}
            <details>
              <summary>{t("householdEdit")}</summary>
              <p className="meta-line">{t("buildHint")}</p>
              <div className="row">
                <label className="field">{t("room")}
                  <input aria-label={t("room")} type="number" min={4} max={80} value={profile.main_room_area_m2} onChange={(event) => patch({ main_room_area_m2: Number(event.target.value) })} />
                </label>
                <label className="field">{t("leak")}
                  <select aria-label={t("leak")} value={profile.leakiness} onChange={(event) => patch({ leakiness: event.target.value as Profile["leakiness"] })}>
                    <option value="tight">{t("tight")}</option>
                    <option value="average">{t("average")}</option>
                    <option value="leaky">{t("leaky")}</option>
                  </select>
                </label>
                <label className="field">{t("mode")}
                  <select aria-label={t("mode")} value={profile.commute_mode} onChange={(event) => patch({ commute_mode: event.target.value as Profile["commute_mode"] })}>
                    <option value="walk">{t("modeWalk")}</option>
                    <option value="cycle">{t("modeCycle")}</option>
                    <option value="two_wheeler">{t("modeTwo")}</option>
                    <option value="car">{t("modeCar")}</option>
                    <option value="bus_metro">{t("modeBus")}</option>
                    <option value="wfh">{t("modeWfh")}</option>
                  </select>
                </label>
                <label className="field"><input type="checkbox" checked={profile.has_purifier} onChange={(event) => patch({ has_purifier: event.target.checked })} /> {t("purifierShort")}</label>
              </div>
            </details>
          </section>

          <section id="air" className="panel hero">
            {category ? (
              <>
                <div>
                  <h2>{t("airNow")}</h2>
                  <p className="kicker">{place.label}</p>
                  <p className="aqi-num">{air?.aqi.value ?? "—"}</p>
                  <AqiBadge hideValue value={air?.aqi.value ?? null} label={category.label} severity={category.severity} icon={category.icon} />
                  <p className="meta-line">{air?.confidence_label}</p>
                  <p className="meta-line">{t("dominant")}: {pollutantName(air?.aqi.dominant_pollutant)}</p>
                </div>
                <div className="side-stats">
                  <div className="stat">
                    <p className="kicker">{t("smog")}</p>
                    <strong className="cap">{air?.smog.level}</strong>
                    <svg viewBox="0 0 100 10" role="img" aria-label={`${t("smog")} ${air?.smog.level ?? ""}`}>
                      <rect className="track" x="0" y="2" width="100" height="6" rx="3" />
                      <rect className="fill" x="0" y="2" width={Math.max(4, Math.min(100, air?.smog.index ?? 0))} height="6" rx="3" />
                    </svg>
                  </div>
                  <div className="stat">
                    <p className="kicker">{t("pmNow")}</p>
                    <strong>{roundish(plan?.facts.pm25_now ?? air?.series_pm25[0])} {t("ug")}</strong>
                  </div>
                </div>
              </>
            ) : (
              <div className="empty-hero">
                <p className="kicker">{t("appName")}</p>
                <h2>{t("emptyTitle")}</h2>
                <p>{t("emptyBody")}</p>
              </div>
            )}
          </section>

          {windows.length > 0 ? (
            <section aria-label={t("windowStrip")}>
              <div className="windows">
                {windows.map((item) => (
                  <article key={item.key} className={`window ${item.key === "exercise" || item.key === "ventilation" ? "best" : ""} ${item.key === "avoid" ? "avoid" : ""}`}>
                    <p className="kicker">{t(windowCopy[item.key])}</p>
                    <b>{item.start}–{item.end}</b>
                    <span>{Math.round(item.mean_pm25)} {t("ug")}</span>
                  </article>
                ))}
              </div>
            </section>
          ) : null}

          {air ? <section id="forecast" className="panel">
            <p className="kicker">{t("model")}</p>
            <h2>{t("forecast")}</h2>
            <Chart times={air.series_time} values={air.series_pm25} label={air.confidence_label} tableLabel={t("viewTable")} hideLabel={t("hideTable")} />
          </section> : null}

          {plan ? <div className="split">
            <section id="plan" className="panel">
              <p className="kicker">{t("plan")}</p>
              <h2>{plan?.narrative.headline ?? t("plan")}</h2>
              <p className="badge">{plan.meta.narrative_source === "rules" ? t("rulesBadge") : t("geminiBadge")}</p>
              <p>{plan.narrative.summary}</p>
              <ol className="timeline">
                {plan.facts.routine_today.map((block) => (
                  <li key={`${block.kind}-${block.start}`}><span className="when">{block.start}–{block.end}</span><span>{block.kind === "protect" ? t("stepsLabel") : t(windowCopy[block.kind as WindowKey])}</span></li>
                ))}
              </ol>
            </section>
            <section id="household" className="panel">
              <h2>{t("householdCards")}</h2>
              <div className="home-cards">
                {plan.facts.household.map((member) => (
                  <article key={member.group} className="person">
                    <h3>{t(member.group === "older_adult" ? "older" : member.group === "infant" ? "infant" : member.group === "child" ? "child" : "adult")}</h3>
                    <p>{t("sensitivity")}: {member.sensitivity}</p>
                    <p>{t("outdoorLimit")} {member.outdoor_limit_severity}</p>
                  </article>
                ))}
              </div>
              {plan.narrative.household_notes.map((note) => <p key={note.group}>{note.text}</p>)}
            </section>
          </div> : null}

          {plan ? <section id="impact" className="panel">
            <h2>{t("impact")}</h2>
            <p className="meta-line">{t("impactNote")}</p>
            <div className="impact-grid">
              {plan?.facts.actions.map((action) => (
                <article key={action.id} className="card">
                  <h3>{action.title}</h3>
                  {action.impact.value != null ? <p className="figure">{roundish(action.impact.value)}{action.impact.unit === "percent" ? "%" : ` ${action.impact.unit}`}</p> : null}
                  <p>{action.impact.value != null ? `${t("range")} ${roundish(action.impact.low)}–${roundish(action.impact.high)} · ` : ""}{t("confidence")} {action.impact.confidence}</p>
                  <ul>{action.steps.map((step) => <li key={step}>{step}</li>)}</ul>
                  <details>
                    <summary>{t("assumptions")}</summary>
                    <ul>{action.impact.assumptions.map((item) => <li key={item}>{item}</li>)}</ul>
                  </details>
                </article>
              ))}
            </div>
          </section> : null}

          {air ? <div className="split">
            <section id="lab" className="panel">
              <h2>{t("lab")}</h2>
              <label className="field">{t("cadr")}
                <input aria-label={t("cadr")} type="range" min={0} max={600} value={cadr} onChange={(event) => {
                  const next = Number(event.target.value);
                  setCadr(next);
                  setIndoor(t("update"));
                  void apiPost<{ estimate: number; low: number; high: number; reduction_pct: number }>("/api/v1/simulate/indoor", {
                    c_out: plan?.facts.pm25_now ?? air?.series_pm25[0] ?? 100,
                    room_area_m2: profile.main_room_area_m2,
                    leakiness: profile.leakiness,
                    cadr_m3h: next,
                  }).then((data) => setIndoor(`${data.estimate.toFixed(0)} (${data.low.toFixed(0)}–${data.high.toFixed(0)}), ${data.reduction_pct.toFixed(0)}%`)).catch(() => setIndoor(t("error")));
                }} />
              </label>
              <p className="figure">{indoor || t("update")}</p>
            </section>
            <section id="community" className="panel community-sheet">
              <h2>{t("community")}</h2>
              <p>{brief || t("briefEmpty")}</p>
              <div className="row no-print">
                <button type="button" onClick={() => void apiPost<{ notice_en: string; notice_hi: string; caveat: string }>("/api/v1/community-brief", {
                  location: place, community_type: "school", size_band: "medium", language,
                }).then((data) => setBrief(`${language === "hi" ? data.notice_hi : data.notice_en} ${data.caveat}`))}>{t("generate")}</button>
                <button type="button" onClick={() => window.print()}>{t("print")}</button>
              </div>
            </section>
          </div> : null}

          <section id="chat" className="panel no-print">
            <h2>{t("chat")}</h2>
            <div className="chat-log" role="log">
              {chat.length === 0 ? <p className="meta-line">{t("chatEmpty")}</p> : null}
              {chat.map((line, index) => <p key={`${index}-${line.slice(0, 12)}`} className={index % 2 === 0 ? "bubble user" : "bubble ally"}><span className="kicker">{index % 2 === 0 ? t("youSaid") : t("appName")}</span>{line}</p>)}
            </div>
            <form className="row" onSubmit={(event) => {
              event.preventDefault();
              const message = draft.slice(0, 500);
              if (!message.trim()) return;
              setDraft("");
              setChat((lines) => [...lines, message]);
              void fetch("/api/v1/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message, language, pm25_now: plan?.facts.pm25_now ?? 100, room_area_m2: profile.main_room_area_m2, series_pm25: air?.series_pm25 ?? [], commute_mode: profile.commute_mode, commute_km: profile.commute_km_one_way, commute_days: profile.commute_days_per_week }),
              }).then(async (response) => {
                const text = await readChat(response, () => undefined);
                setChat((lines) => [...lines, text]);
              });
            }}>
              <label className="field grow">{t("askHint")}
                <input aria-label={t("chat")} value={draft} maxLength={500} onChange={(event) => setDraft(event.target.value)} />
              </label>
              <button type="submit" className="primary">{t("send")}</button>
            </form>
          </section>

          <section id="about" className="panel no-print">
            <h2>{t("about")}</h2>
            <p>{t("aboutBody")}</p>
            <p>{plan?.meta.disclaimer}</p>
          </section>
        </main>
      </div>
      <footer><p>{t("footer")}</p></footer>
    </div>
  );
}
