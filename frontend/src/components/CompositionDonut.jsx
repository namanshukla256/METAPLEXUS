const palette = ["#1a5c3a", "#2a7a50", "#4f946e", "#8ebd8d", "#d6a85d", "#c97b63"];

function polarToCartesian(cx, cy, radius, angleInDegrees) {
  const angleInRadians = ((angleInDegrees - 90) * Math.PI) / 180.0;
  return {
    x: cx + radius * Math.cos(angleInRadians),
    y: cy + radius * Math.sin(angleInRadians),
  };
}

function buildArc(startAngle, endAngle) {
  const start = polarToCartesian(70, 70, 48, endAngle);
  const end = polarToCartesian(70, 70, 48, startAngle);
  const largeArcFlag = endAngle - startAngle <= 180 ? "0" : "1";
  return `M ${start.x} ${start.y} A 48 48 0 ${largeArcFlag} 0 ${end.x} ${end.y}`;
}

export function CompositionDonut({ title, items }) {
  if (!items?.length) {
    return (
      <section className="panel">
        <div className="panel-title">{title}</div>
        <div className="chart-empty">Composition will appear after classified taxa are published.</div>
      </section>
    );
  }
  const total = items.reduce((sum, item) => sum + Number(item.percent_of_reads || item.average_percent || 0), 0) || 1;
  let cursor = 0;
  return (
    <section className="panel">
      <div className="panel-title">{title}</div>
      <div className="donut-layout">
        <svg className="donut-chart" viewBox="0 0 140 140" aria-hidden="true">
          <circle cx="70" cy="70" r="48" className="donut-track" />
          {items.slice(0, 6).map((item, index) => {
            const value = Number(item.percent_of_reads || item.average_percent || 0);
            const sweep = (value / total) * 360;
            const path = buildArc(cursor, cursor + sweep);
            cursor += sweep;
            return (
              <path
                key={item.taxon_name}
                d={path}
                className="donut-segment"
                stroke={palette[index % palette.length]}
              />
            );
          })}
          <circle cx="70" cy="70" r="30" className="donut-center" />
          <text x="70" y="66" textAnchor="middle" className="donut-value">
            {items.length}
          </text>
          <text x="70" y="82" textAnchor="middle" className="donut-label">
            taxa
          </text>
        </svg>
        <div className="legend-list">
          {items.slice(0, 6).map((item, index) => (
            <div className="legend-item" key={item.taxon_name}>
              <span className="legend-swatch" style={{ backgroundColor: palette[index % palette.length] }} />
              <span className="legend-name">{item.taxon_name}</span>
              <span className="legend-value">
                {(item.percent_of_reads ?? item.average_percent ?? 0).toFixed(1)}%
              </span>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}
