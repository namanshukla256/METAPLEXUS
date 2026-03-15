export function MetricCard({ label, value, detail, tone = "default" }) {
  return (
    <section className={`metric-card metric-${tone}`}>
      <div className="metric-label">{label}</div>
      <div className="metric-value">{value}</div>
      <div className="metric-detail">{detail}</div>
    </section>
  );
}
