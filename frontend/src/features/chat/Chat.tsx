import type { FormEvent } from "react";
import type { Copy } from "../../i18n";

type Props = {
  t: Copy;
  lines: string[];
  draft: string;
  onDraft: (value: string) => void;
  onSend: (message: string) => void;
};

export function Chat({ t, lines, draft, onDraft, onSend }: Props) {
  function submit(event: FormEvent) {
    event.preventDefault();
    const message = draft.slice(0, 500);
    if (!message.trim()) return;
    onSend(message);
  }

  return (
    <section id="chat" className="panel no-print">
      <h2>{t("chat")}</h2>
      <div className="chat-log" role="log">
        {lines.length === 0 ? <p className="meta-line">{t("chatEmpty")}</p> : null}
        {lines.map((line, index) => (
          <p key={`${index}-${line.slice(0, 12)}`} className={index % 2 === 0 ? "bubble user" : "bubble ally"}>
            <span className="kicker">{index % 2 === 0 ? t("youSaid") : t("appName")}</span>{line}
          </p>
        ))}
      </div>
      <form className="row" onSubmit={submit}>
        <label className="field grow">{t("askHint")}
          <input aria-label={t("chat")} value={draft} maxLength={500} onChange={(event) => onDraft(event.target.value)} />
        </label>
        <button type="submit" className="primary">{t("send")}</button>
      </form>
    </section>
  );
}
