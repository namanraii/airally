import type { Copy } from "../../i18n";

type Props = {
  t: Copy;
  brief: string;
  onGenerate: () => void;
};

export function Community({ t, brief, onGenerate }: Props) {
  return (
    <section id="community" className="panel community-sheet">
      <h2>{t("community")}</h2>
      <p>{brief || t("briefEmpty")}</p>
      <div className="row no-print">
        <button type="button" onClick={onGenerate}>{t("generate")}</button>
        <button type="button" onClick={() => window.print()}>{t("print")}</button>
      </div>
    </section>
  );
}
