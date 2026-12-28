interface Bar {
  label: string;
  count: number;
  color?: string;
}

/** Horizontal bars, scaled to the largest value. */
export function BarList({ title, items }: { title: string; items: Bar[] }) {
  const max = Math.max(1, ...items.map((i) => i.count));
  return (
    <section className="dash-panel">
      <h2>{title}</h2>
      {items.length === 0 && <p className="muted">Aucune donnée.</p>}
      {items.map((i) => (
        <div key={i.label} className="dash-bar">
          <span>{i.label}</span>
          <strong>{i.count.toLocaleString("fr-FR")}</strong>
          <div><i style={{ width: `${(i.count / max) * 100}%`, background: i.color }} /></div>
        </div>
      ))}
    </section>
  );
}
