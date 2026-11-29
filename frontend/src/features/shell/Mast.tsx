import type { Copy, Language } from "../../i18n";

type Props = {
  t: Copy;
  placeLabel: string;
  language: Language;
  theme: string;
  onLanguage: (language: Language) => void;
  onTheme: (theme: string) => void;
};

export function Mast({ t, placeLabel, language, theme, onLanguage, onTheme }: Props) {
  return (
    <header className="mast">
      <div className="brand">
        <span className="mark" aria-hidden="true">Aa</span>
        <div>
          <h1>{t("appName")}</h1>
          <p className="tag">{placeLabel}</p>
        </div>
      </div>
      <div className="tools">
        <select aria-label={t("language")} value={language} onChange={(event) => onLanguage(event.target.value as Language)}>
          <option value="en">English</option>
          <option value="hi">हिन्दी</option>
        </select>
        <select aria-label={t("theme")} value={theme} onChange={(event) => onTheme(event.target.value)}>
          <option value="system">{t("themeSystem")}</option>
          <option value="light">{t("themeLight")}</option>
          <option value="dark">{t("themeDark")}</option>
          <option value="contrast">{t("themeContrast")}</option>
        </select>
      </div>
    </header>
  );
}
