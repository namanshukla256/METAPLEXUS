import { useMemo, useRef, useState } from "react";

import { formatNumber, formatPercent } from "../lib/format";

const FLOW_LIMIT = 50;

const rankColors = {
  root: "#0d1117",
  domain: "#1a3a2a",
  kingdom: "#1a5c3a",
  phylum: "#2a7a50",
  class: "#4f946e",
  order: "#6bad84",
  family: "#8ebd8d",
  genus: "#5b8fa8",
  species: "#d6a85d",
  subspecies_or_leaf: "#c97b63",
};

function truncate(value, max = 20) {
  return value.length > max ? `${value.slice(0, max - 1)}\u2026` : value;
}

function saveSvg(svgEl) {
  const serializer = new XMLSerializer();
  const source = serializer.serializeToString(svgEl);
  const blob = new Blob([source], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "taxonomy-flow.svg";
  a.click();
  URL.revokeObjectURL(url);
}

export function TaxonomyFlowChart({ items }) {
  const [hovered, setHovered] = useState(null);
  const svgRef = useRef(null);

  const { visible, minReads, minPercent } = useMemo(() => {
    if (!items?.length) return { visible: [], minReads: 0, minPercent: 0 };
    const capped = items.slice(0, FLOW_LIMIT);
    const min = capped.length ? Math.min(...capped.map((i) => i.reads_clade || 0)) : 0;
    const minPct = capped.length ? Math.min(...capped.map((i) => i.percent_of_reads || 0)) : 0;
    return { visible: capped, minReads: min, minPercent: minPct };
  }, [items]);

  const { layout, width, height, nodeMap, maxReads } = useMemo(() => {
    const map = new Map();
    const max = Math.max(...visible.map((i) => i.reads_clade || 1), 1);
    const nodes = visible.map((item, index) => {
      const node = {
        ...item,
        x: 90 + item.depth * 140,
        y: 48 + index * 44,
        r: 8 + Math.min(16, Math.log10((item.reads_clade || 1) + 1) * 3.5),
        color: rankColors[item.normalized_rank] || "#1a5c3a",
      };
      if (item.taxon_id !== null && item.taxon_id !== undefined) {
        map.set(item.taxon_id, node);
      }
      return node;
    });
    const w = Math.max(680, ...nodes.map((n) => n.x + 180));
    const h = Math.max(280, (nodes.at(-1)?.y || 240) + 60);
    return { layout: nodes, width: w, height: h, nodeMap: map, maxReads: max };
  }, [visible]);

  if (!items?.length) {
    return (
      <section className="panel">
        <div className="panel-title">Taxonomic Chart of Classified Reads</div>
        <div className="chart-empty">Hierarchy flow becomes available once Kraken2 results are parsed.</div>
      </section>
    );
  }

  return (
    <section className="panel">
      <div className="panel-title-row">
        <div className="panel-title">Taxonomic Chart of Classified Reads</div>
        <button
          className="secondary-button flow-save-btn"
          type="button"
          onClick={() => svgRef.current && saveSvg(svgRef.current)}
        >
          Save Image
        </button>
      </div>
      <div className="flow-filter-info">
        Displaying {visible.length} nodes with at least {formatNumber(minReads)} reads
        ({"\u003E"}{formatPercent(minPercent, 1)} of classified reads)
      </div>
      <div className="flow-shell" style={{ position: "relative" }}>
        <svg
          ref={svgRef}
          viewBox={`0 0 ${width} ${height}`}
          className="flow-svg"
          role="img"
          aria-label="Taxonomy flow chart"
        >
          {layout.map((node) => {
            const parent = node.parent_taxon_id !== null ? nodeMap.get(node.parent_taxon_id) : null;
            if (!parent) return null;
            const midpoint = (parent.x + node.x) / 2;
            const opacity = 0.15 + 0.6 * ((node.reads_clade || 0) / maxReads);
            return (
              <path
                key={`${node.taxon_id || node.taxon_name}-path`}
                className="flow-link"
                d={`M ${parent.x} ${parent.y} C ${midpoint} ${parent.y}, ${midpoint} ${node.y}, ${node.x} ${node.y}`}
                style={{ strokeOpacity: Math.min(opacity, 0.8), strokeWidth: 1.5 + (node.reads_clade / maxReads) * 2 }}
              />
            );
          })}
          {layout.map((node) => (
            <g
              key={`${node.taxon_id || node.taxon_name}-node`}
              onMouseEnter={() => setHovered(node)}
              onMouseLeave={() => setHovered(null)}
              style={{ cursor: "pointer" }}
            >
              <circle
                cx={node.x}
                cy={node.y}
                r={node.r}
                fill={node.color}
                opacity={hovered && hovered.taxon_id !== node.taxon_id ? 0.4 : 0.9}
              />
              <text x={node.x + node.r + 6} y={node.y - 4} className="flow-name">
                {truncate(node.taxon_name)}
              </text>
              <text x={node.x + node.r + 6} y={node.y + 11} className="flow-meta">
                {node.normalized_rank} &middot; {formatPercent(node.percent_of_reads, 2)}
              </text>
            </g>
          ))}
        </svg>

        {hovered && (
          <div
            className="flow-tooltip"
            style={{
              left: hovered.x + hovered.r + 12,
              top: hovered.y - 10,
            }}
          >
            <div className="flow-tooltip-name">{hovered.taxon_name}</div>
            <div className="flow-tooltip-meta">
              Rank: {hovered.normalized_rank}<br />
              Clade reads: {formatNumber(hovered.reads_clade)}<br />
              % of reads: {formatPercent(hovered.percent_of_reads, 2)}
              {hovered.taxon_id && <><br />Tax ID: {hovered.taxon_id}</>}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
