import type { Copy } from "../../i18n";

export function About({ t, disclaimer }: { t: Copy; disclaimer: string | undefined }) {
  return (
    <section id="about" className="panel no-print">
      <h2>{t("about")}</h2>
      <p>{t("aboutBody")}</p>
      <p>{disclaimer}</p>
    </section>
  );
}
