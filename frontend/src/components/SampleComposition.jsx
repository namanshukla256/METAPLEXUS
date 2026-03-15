import { useRef, useState } from "react";

import { useResultsTableQuery } from "../hooks/queries";
import { formatPercent } from "../lib/format";
import { saveSvg } from "../lib/svg";

const palette = [
  "#4a90d9", "#8faec9", "#e8954a", "#d4a85a", "#5aaa5a",
  "#9ad49a", "#d45a5a", "#d48aaa", "#7a6b8a", "#5b8fa8",
];

const displayRanks = [
  { value: "", label: "Auto (Top Taxa)" },
  { value: "species", label: "Species" },
  { value: "genus", label: "Genus" },
  { value: "family", label: "Family" },
  { value: "order", label: "Order" },
  { value: "phylum", label: "Phylum" },
  { value: "kingdom", label: "Kingdom" },
  { value: "domain", label: "Domain" },
];

function polarToCartesian(cx, cy, radius, deg) {
  const rad = ((deg - 90) * Math.PI) / 180;
  return { x: cx + radius * Math.cos(rad), y: cy + radius * Math.sin(rad) };
}

function buildArc(cx, cy, radius, startAngle, endAngle) {
  const start = polarToCartesian(cx, cy, radius, endAngle);
  const end = polarToCartesian(cx, cy, radius, startAngle);
  const large = endAngle - startAngle > 180 ? "1" : "0";
  return `M ${start.x} ${start.y} A ${radius} ${radius} 0 ${large} 0 ${end.x} ${end.y}`;
}

export function SampleComposition({ topTaxa, jobId }) {
  const [displayRank, setDisplayRank] = useState("");
  const [hoveredIndex, setHoveredIndex] = useState(null);
  const svgRef = useRef(null);

  const rankQuery = useResultsTableQuery(
    { jobId, search: "", rank: displayRank, page: 1, pageSize: 10 },
    { enabled: Boolean(displayRank) },
  );

  const items = displayRank ? (rankQuery.data?.items || []) : (topTaxa || []);
  const sliced = items.slice(0, 10);

  if (!sliced.length && !rankQuery.isLoading) {
    return (
      <section className="panel">
        <div className="panel-title">Sample Composition</div>
        <div className="chart-empty">Composition data will appear after analysis completes.</div>
      </section>
    );
  }

  const total = sliced.reduce((s, i) => s + (i.percent_of_reads || 0), 0) || 1;
  let cursor = 0;

  return (
    <section className="panel">
      <div className="panel-title-row">
        <div className="panel-title">Sample Composition</div>
        <select
          className="select-input composition-level-select"
          value={displayRank}
          onChange={(e) => setDisplayRank(e.target.value)}
        >
          {displayRanks.map((r) => (
            <option key={r.value} value={r.value}>{r.label}</option>
          ))}
        </select>
      </div>

      {rankQuery.isLoading && displayRank ? (
        <div className="chart-empty">Loading {displayRank} composition...</div>
      ) : (
        <div className="composition-two-col">
          {/* Left: Table */}
          <div className="composition-table-col">
            <table className="data-table composition-table">
              <thead>
                <tr>
                  <th></th>
                  <th>Name</th>
                  <th>Estimated Abundance</th>
                </tr>
              </thead>
              <tbody>
                {sliced.map((item, index) => (
                  <tr
                    key={item.taxon_name || index}
                    className={hoveredIndex === index ? "composition-row-hover" : ""}
                    onMouseEnter={() => setHoveredIndex(index)}
                    onMouseLeave={() => setHoveredIndex(null)}
                  >
                    <td>
                      <span
                        className="composition-swatch"
                        style={{ backgroundColor: palette[index % palette.length] }}
                      />
                    </td>
                    <td>{item.taxon_name}</td>
                    <td className="mono">{formatPercent(item.percent_of_reads, 2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Right: Donut */}
          <div className="composition-donut-col">
            <svg ref={svgRef} className="composition-donut-svg" viewBox="0 0 260 260" aria-hidden="true">
              <circle cx="130" cy="130" r="90" fill="none" stroke="var(--line-soft)" strokeWidth="36" />
              {sliced.map((item, index) => {
                const pct = item.percent_of_reads || 0;
                const sweep = (pct / total) * 360;
                if (sweep < 0.5) { cursor += sweep; return null; }
                const path = buildArc(130, 130, 90, cursor, cursor + sweep);
                cursor += sweep;
                const isHovered = hoveredIndex === index;
                return (
                  <path
                    key={item.taxon_name || index}
                    d={path}
                    fill="none"
                    stroke={palette[index % palette.length]}
                    strokeWidth={isHovered ? 42 : 36}
                    strokeLinecap="round"
                    opacity={hoveredIndex !== null && !isHovered ? 0.4 : 1}
                    style={{ transition: "all 160ms ease", cursor: "pointer" }}
                    onMouseEnter={() => setHoveredIndex(index)}
                    onMouseLeave={() => setHoveredIndex(null)}
                  />
                );
              })}
              <circle cx="130" cy="130" r="68" fill="var(--surface-strong)" />
              <text x="130" y="124" textAnchor="middle" className="donut-value" style={{ fontSize: "1.1rem" }}>
                {hoveredIndex !== null ? formatPercent(sliced[hoveredIndex]?.percent_of_reads || 0, 1) : sliced.length}
              </text>
              <text x="130" y="144" textAnchor="middle" className="donut-label">
                {hoveredIndex !== null
                  ? (sliced[hoveredIndex]?.taxon_name || "").slice(0, 20)
                  : "taxa"}
              </text>
            </svg>
            <button
              className="secondary-button"
              type="button"
              onClick={() => svgRef.current && saveSvg(svgRef.current, "sample-composition.svg")}
            >
              Save Image...
            </button>
          </div>
        </div>
      )}
    </section>
  );
}
