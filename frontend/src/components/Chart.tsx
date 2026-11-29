import { useState } from "react";

interface Props {
  times: string[];
  values: number[];
  label: string;
  tableLabel: string;
  hideLabel: string;
}

export function Chart({ times, values, label, tableLabel, hideLabel }: Props) {
  const [open, setOpen] = useState(false);
  const max = Math.max(...values, 1);
  const width = 640;
  const height = 220;
  const pad = 28;
  const coords = values.map((value, index) => {
    const x = pad + (index / Math.max(values.length - 1, 1)) * (width - pad * 2);
    const y = height - pad - (value / max) * (height - pad * 2);
    return { x, y };
  });
  const line = coords.map((point) => `${point.x},${point.y}`).join(" ");
  const area = coords.length
    ? `M ${coords[0].x} ${height - pad} ` + coords.map((point) => `L ${point.x} ${point.y}`).join(" ") + ` L ${coords[coords.length - 1].x} ${height - pad} Z`
    : "";
  const step = Math.max(1, Math.ceil(values.length / 6));
  return (
    <div>
      <svg className="chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label={label}>
        <line x1={pad} y1={height - pad} x2={width - pad} y2={height - pad} stroke="currentColor" strokeOpacity="0.25" />
        <path d={area} fill="currentColor" opacity="0.12" />
        <polyline points={line} className="pattern" strokeWidth="3" strokeLinejoin="round" strokeLinecap="round" />
        {coords.map((point, index) => index % step === 0 ? (
          <text key={`${times[index]}-${index}`} x={point.x} y={height - 8} fontSize="12" fill="currentColor">
            {times[index]}
          </text>
        ) : null)}
      </svg>
      <button type="button" onClick={() => setOpen((value) => !value)}>
        {open ? hideLabel : tableLabel}
      </button>
      {open ? (
        <table>
          <caption className="sr-only">{label}</caption>
          <thead>
            <tr>
              <th>Time</th>
              <th>PM2.5</th>
            </tr>
          </thead>
          <tbody>
            {times.map((time, index) => (
              <tr key={`${time}-${index}`}>
                <td>{time}</td>
                <td>{values[index]}</td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}
    </div>
  );
}
