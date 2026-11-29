interface Props {
  value: number | null;
  label: string;
  severity: number;
  icon: string;
  hideValue?: boolean;
}

const shapes: Record<string, string> = {
  circle: "●",
  square: "■",
  triangle: "▲",
  diamond: "◆",
  hexagon: "⬢",
  octagon: "⬣",
};

export function AqiBadge({ value, label, severity, icon, hideValue = false }: Props) {
  return (
    <p className={`badge sev-${severity}`}>
      <span aria-hidden="true">{shapes[icon] ?? "●"}</span>
      {hideValue ? null : <strong>{value ?? "—"}</strong>}
      <span>{label}</span>
    </p>
  );
}
