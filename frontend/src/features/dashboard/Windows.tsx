import type { Copy } from "../../i18n";
import { windowCopy, type WindowKey } from "../../model/view";

type Item = { key: WindowKey; start: string; end: string; mean_pm25: number };

export function Windows({ t, items }: { t: Copy; items: Item[] }) {
  if (items.length === 0) return null;
  return (
    <section aria-label={t("windowStrip")}>
      <div className="windows">
        {items.map((item) => (
          <article key={item.key} className={`window ${item.key === "exercise" || item.key === "ventilation" ? "best" : ""} ${item.key === "avoid" ? "avoid" : ""}`}>
            <p className="kicker">{t(windowCopy[item.key])}</p>
            <b>{item.start}–{item.end}</b>
            <span>{Math.round(item.mean_pm25)} {t("ug")}</span>
          </article>
        ))}
      </div>
    </section>
  );
}
