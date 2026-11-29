import type { Copy } from "../../i18n";
import { isWindowKey, windowCopy, type PlanView } from "../../model/view";

export function Routine({ t, plan }: { t: Copy; plan: PlanView }) {
  return (
    <section id="plan" className="panel">
      <p className="kicker">{t("plan")}</p>
      <h2>{plan.narrative.headline ?? t("plan")}</h2>
      <p className="badge">{plan.meta.narrative_source === "rules" ? t("rulesBadge") : t("geminiBadge")}</p>
      <p>{plan.narrative.summary}</p>
      <ol className="timeline">
        {plan.facts.routine_today.map((block) => (
          <li key={`${block.kind}-${block.start}`}>
            <span className="when">{block.start}–{block.end}</span>
            <span>{block.kind === "protect" || !isWindowKey(block.kind) ? t("stepsLabel") : t(windowCopy[block.kind])}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}
