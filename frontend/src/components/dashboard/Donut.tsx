interface Slice {
  label: string;
  count: number;
  color: string;
}

/** Donut chart drawn with a CSS conic gradient; the legend carries the values. */
export function Donut({ title, items }: { title: string; items: Slice[] }) {
  const total = items.reduce((sum, i) => sum + i.count, 0);
  let done = 0;
  const stops = items.map((i) => {
    const start = done;
    done += total ? (i.count / total) * 100 : 0;
    return `${i.color} ${start}% ${done}%`;
  });
  return (
    <section className="dash-panel">
      <h2>{title}</h2>
      {total === 0 ? (
        <p className="muted">Aucune donnée.</p>
      ) : (
        <div className="dash-donut">
          <div className="dash-ring" style={{ background: `conic-gradient(${stops.join(",")})` }} aria-hidden="true">
            <span><strong>{total.toLocaleString("fr-FR")}</strong>total</span>
          </div>
          <ul>
            {items.map((i) => (
              <li key={i.label}>
                <i style={{ background: i.color }} />
                <span>{i.label}</span>
                <strong>{i.count.toLocaleString("fr-FR")} · {Math.round((i.count / total) * 100)} %</strong>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
