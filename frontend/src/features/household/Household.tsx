import type { Copy } from "../../i18n";
import { memberKey, type PlanView } from "../../model/view";

export function Household({ t, plan }: { t: Copy; plan: PlanView }) {
  return (
    <section id="household" className="panel">
      <h2>{t("householdCards")}</h2>
      <div className="home-cards">
        {plan.facts.household.map((member) => (
          <article key={member.group} className="person">
            <h3>{t(memberKey(member.group))}</h3>
            <p>{t("sensitivity")}: {member.sensitivity}</p>
            <p>{t("outdoorLimit")} {member.outdoor_limit_severity}</p>
          </article>
        ))}
      </div>
      {(plan.narrative.household_notes ?? []).map((note) => <p key={note.group}>{note.text}</p>)}
    </section>
  );
}
