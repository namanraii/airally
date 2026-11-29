import type { Copy } from "../../i18n";
import { roundish, type PlanView } from "../../model/view";

export function Impact({ t, plan }: { t: Copy; plan: PlanView }) {
  return (
    <section id="impact" className="panel">
      <h2>{t("impact")}</h2>
      <p className="meta-line">{t("impactNote")}</p>
      <div className="impact-grid">
        {plan.facts.actions.map((action) => (
          <article key={action.id} className="card">
            <h3>{action.title}</h3>
            {action.impact.value != null ? <p className="figure">{roundish(action.impact.value)}{action.impact.unit === "percent" ? "%" : ` ${action.impact.unit}`}</p> : null}
            <p>{action.impact.value != null ? `${t("range")} ${roundish(action.impact.low)}–${roundish(action.impact.high)} · ` : ""}{t("confidence")} {action.impact.confidence}</p>
            <ul>{action.steps.map((step) => <li key={step}>{step}</li>)}</ul>
            <details>
              <summary>{t("assumptions")}</summary>
              <ul>{action.impact.assumptions.map((item) => <li key={item}>{item}</li>)}</ul>
            </details>
          </article>
        ))}
      </div>
    </section>
  );
}
