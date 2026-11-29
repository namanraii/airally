import { Chart } from "../../components/Chart";
import type { Copy } from "../../i18n";
import type { AirView } from "../../model/view";

export function Forecast({ t, air }: { t: Copy; air: AirView }) {
  return (
    <section id="forecast" className="panel">
      <p className="kicker">{t("model")}</p>
      <h2>{t("forecast")}</h2>
      <Chart times={air.series_time} values={air.series_pm25} label={air.confidence_label} tableLabel={t("viewTable")} hideLabel={t("hideTable")} />
    </section>
  );
}
