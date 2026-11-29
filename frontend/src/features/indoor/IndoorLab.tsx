import type { Copy } from "../../i18n";

type Props = {
  t: Copy;
  cadr: number;
  indoor: string;
  onSlide: (value: number) => void;
};

export function IndoorLab({ t, cadr, indoor, onSlide }: Props) {
  return (
    <section id="lab" className="panel">
      <h2>{t("lab")}</h2>
      <label className="field">{t("cadr")}
        <input aria-label={t("cadr")} type="range" min={0} max={600} value={cadr} onChange={(event) => onSlide(Number(event.target.value))} />
      </label>
      <p className="figure">{indoor || t("update")}</p>
    </section>
  );
}
