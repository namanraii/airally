import type { Copy } from "../../i18n";

const links = [
  ["#setup", "navSetup"],
  ["#air", "navAir"],
  ["#forecast", "navForecast"],
  ["#plan", "navPlan"],
  ["#household", "navHome"],
  ["#impact", "navImpact"],
  ["#lab", "navLab"],
  ["#community", "navCommunity"],
  ["#chat", "navChat"],
] as const;

export function Rail({ t }: { t: Copy }) {
  return (
    <nav className="rail" aria-label="Sections">
      {links.map(([href, key]) => <a key={href} href={href}>{t(key)}</a>)}
    </nav>
  );
}
