import type { Copy } from "../../i18n";
import type { Place, Profile } from "../../state/types";

type Props = {
  t: Copy;
  query: string;
  places: Place[];
  profile: Profile;
  onQuery: (value: string) => void;
  onQuick: () => void;
  onBuild: () => void;
  onPick: (place: Place) => void;
  onPatch: (partial: Partial<Profile>) => void;
};

export function Setup({ t, query, places, profile, onQuery, onQuick, onBuild, onPick, onPatch }: Props) {
  return (
    <section id="setup" className="panel">
      <h2>{t("navSetup")}</h2>
      <div className="row">
        <label className="field grow">{t("cityLabel")}
          <input aria-label={t("cityLabel")} value={query} placeholder={t("cityHint")} onChange={(event) => onQuery(event.target.value)} />
        </label>
        <button type="button" className="primary" onClick={onQuick}>{t("quick")}</button>
        <button type="button" onClick={onBuild}>{t("build")}</button>
      </div>
      {places.length > 0 ? (
        <ul className="city-list">
          {places.map((item) => (
            <li key={`${item.label}-${item.lat}`}>
              <button type="button" onClick={() => onPick(item)}>{item.label}</button>
            </li>
          ))}
        </ul>
      ) : null}
      <details>
        <summary>{t("householdEdit")}</summary>
        <p className="meta-line">{t("buildHint")}</p>
        <div className="row">
          <label className="field">{t("room")}
            <input aria-label={t("room")} type="number" min={4} max={80} value={profile.main_room_area_m2} onChange={(event) => onPatch({ main_room_area_m2: Number(event.target.value) })} />
          </label>
          <label className="field">{t("leak")}
            <select aria-label={t("leak")} value={profile.leakiness} onChange={(event) => onPatch({ leakiness: event.target.value as Profile["leakiness"] })}>
              <option value="tight">{t("tight")}</option>
              <option value="average">{t("average")}</option>
              <option value="leaky">{t("leaky")}</option>
            </select>
          </label>
          <label className="field">{t("mode")}
            <select aria-label={t("mode")} value={profile.commute_mode} onChange={(event) => onPatch({ commute_mode: event.target.value as Profile["commute_mode"] })}>
              <option value="walk">{t("modeWalk")}</option>
              <option value="cycle">{t("modeCycle")}</option>
              <option value="two_wheeler">{t("modeTwo")}</option>
              <option value="car">{t("modeCar")}</option>
              <option value="bus_metro">{t("modeBus")}</option>
              <option value="wfh">{t("modeWfh")}</option>
            </select>
          </label>
          <label className="field">
            <input type="checkbox" checked={profile.has_purifier} onChange={(event) => onPatch({ has_purifier: event.target.checked })} /> {t("purifierShort")}
          </label>
        </div>
      </details>
    </section>
  );
}
