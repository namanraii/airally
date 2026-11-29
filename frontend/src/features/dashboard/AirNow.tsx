import { AqiBadge } from "../../components/AqiBadge";
import type { Copy } from "../../i18n";
import { pollutantName, roundish, type AirView } from "../../model/view";

type Props = {
  t: Copy;
  placeLabel: string;
  air: AirView | null;
  pmNow: number | undefined;
};

export function AirNow({ t, placeLabel, air, pmNow }: Props) {
  const category = air?.aqi.category;
  if (!category) {
    return (
      <section id="air" className="panel hero">
        <div className="empty-hero">
          <p className="kicker">{t("appName")}</p>
          <h2>{t("emptyTitle")}</h2>
          <p>{t("emptyBody")}</p>
        </div>
      </section>
    );
  }
  return (
    <section id="air" className="panel hero">
      <div>
        <h2>{t("airNow")}</h2>
        <p className="kicker">{placeLabel}</p>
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
          <strong>{roundish(pmNow)} {t("ug")}</strong>
        </div>
      </div>
    </section>
  );
}
