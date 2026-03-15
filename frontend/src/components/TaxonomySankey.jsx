import * as d3 from "d3";
import { useEffect, useMemo, useRef, useState } from "react";

import { formatNumber, formatPercent } from "../lib/format";
import { saveSvg } from "../lib/svg";

const rankColors = {
  root: "#6b7280",
  root_branch: "#6b7280",
  domain: "#5a6a7a",
  kingdom: "#4a7a8a",
  phylum: "#6b8fa8",
  class: "#7a6b8a",
  order: "#8ebd8d",
  family: "#d6a85d",
  genus: "#c97b63",
  species: "#e8954a",
  subspecies_or_leaf: "#d45a5a",
  other: "#888",
};
const fallbackColor = "#888";

function buildTree(items) {
  if (!items?.length) return null;
  const map = new Map();
  const roots = [];

  for (const item of items) {
    map.set(item.taxon_id, { ...item, children: [] });
  }

  for (const item of items) {
    const node = map.get(item.taxon_id);
    const parent = item.parent_taxon_id != null ? map.get(item.parent_taxon_id) : null;
    if (parent) {
      parent.children.push(node);
    } else {
      roots.push(node);
    }
  }

  if (roots.length === 0) return null;
  if (roots.length === 1) return roots[0];
  // Synthetic root wrapping multiple roots
  const totalClade = roots.reduce((s, r) => s + (r.reads_clade || 0), 0);
  return {
    taxon_name: "root",
    taxon_id: -1,
    normalized_rank: "root",
    reads_clade: totalClade,
    reads_direct: 0,
    percent_of_reads: 100,
    depth: 0,
    children: roots,
  };
}

export function TaxonomySankey({ items }) {
  const svgRef = useRef(null);
  const gRef = useRef(null);
  const zoomRef = useRef(null);
  const [hovered, setHovered] = useState(null);
  const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });

  const treeRoot = useMemo(() => {
    if (!items?.length) return null;
    const tree = buildTree(items);
    if (!tree) return null;

    const root = d3.hierarchy(tree);

    // Assign value = reads_clade for each node directly.
    // For partition layout, leaf nodes need positive values.
    // We assign each leaf its reads_clade (which already includes children = 0 for leaves).
    // For internal nodes, D3 partition sums leaf values upward automatically.
    root.each((node) => {
      if (!node.children || node.children.length === 0) {
        // Leaf: use reads_clade as its value
        node.value = node.data.reads_clade || 1;
      }
    });
    // Now propagate: internal node value = sum of children
    root.eachAfter((node) => {
      if (node.children && node.children.length > 0) {
        node.value = node.children.reduce((s, c) => s + (c.value || 0), 0);
      }
    });

    root.sort((a, b) => (b.value || 0) - (a.value || 0));
    return root;
  }, [items]);

  const WIDTH = 1200;
  const HEIGHT = useMemo(() => {
    if (!treeRoot) return 500;
    return Math.max(500, treeRoot.leaves().length * 24);
  }, [treeRoot]);

  useEffect(() => {
    if (!svgRef.current || !treeRoot) return;

    const svg = d3.select(svgRef.current);
    const g = d3.select(gRef.current);
    g.selectAll("*").remove();

    // Update the background rect and viewBox to match HEIGHT
    svg.attr("viewBox", `0 0 ${WIDTH} ${HEIGHT}`);
    svg.select("rect.bg-rect").attr("height", HEIGHT);

    const partition = d3.partition().size([HEIGHT, WIDTH - 100]).padding(1).round(true);
    partition(treeRoot);

    // Collect rank columns: use the first x-position encountered per rank
    const rankColumns = new Map();
    treeRoot.each((d) => {
      const rank = d.data.normalized_rank;
      if (rank && !rankColumns.has(rank)) {
        rankColumns.set(rank, d.y0);
      }
    });

    // Sort rank columns by x position to avoid overlap
    const sortedRanks = [...rankColumns.entries()].sort((a, b) => a[1] - b[1]);

    for (const [rank, x] of sortedRanks) {
      g.append("line")
        .attr("x1", x).attr("x2", x)
        .attr("y1", 0).attr("y2", HEIGHT)
        .attr("stroke", "#333").attr("stroke-dasharray", "3,3").attr("opacity", 0.4);
      g.append("text")
        .attr("x", x + 4).attr("y", 16)
        .attr("fill", "#666").attr("font-size", "10px").attr("font-family", "IBM Plex Mono, monospace")
        .text(rank.replace("_", " "));
    }

    // Draw rectangles for all nodes except the root
    const visibleNodes = treeRoot.descendants().filter((d) => d.depth > 0 && (d.x1 - d.x0) > 0.5);

    const nodeGroups = g.selectAll("g.node")
      .data(visibleNodes)
      .enter().append("g").attr("class", "node");

    nodeGroups.append("rect")
      .attr("x", (d) => d.y0)
      .attr("y", (d) => d.x0)
      .attr("width", (d) => Math.max(0, d.y1 - d.y0 - 1))
      .attr("height", (d) => Math.max(0, d.x1 - d.x0 - 1))
      .attr("fill", (d) => rankColors[d.data.normalized_rank] || fallbackColor)
      .attr("opacity", 0.85)
      .attr("rx", 2)
      .style("cursor", "pointer")
      .on("mouseenter", function (event, d) {
        d3.select(this).attr("opacity", 1).attr("stroke", "#fff").attr("stroke-width", 1.5);
        setHovered(d.data);
        const rect = svgRef.current.getBoundingClientRect();
        setTooltipPos({ x: event.clientX - rect.left + 12, y: event.clientY - rect.top - 10 });
      })
      .on("mousemove", function (event) {
        const rect = svgRef.current.getBoundingClientRect();
        setTooltipPos({ x: event.clientX - rect.left + 12, y: event.clientY - rect.top - 10 });
      })
      .on("mouseleave", function () {
        d3.select(this).attr("opacity", 0.85).attr("stroke", "none");
        setHovered(null);
      });

    // Labels for large enough rects
    nodeGroups.each(function (d) {
      const w = d.y1 - d.y0;
      const h = d.x1 - d.x0;
      if (w > 50 && h > 14) {
        const fontSize = Math.min(12, h - 3);
        const maxChars = Math.floor((w - 8) / (fontSize * 0.6));
        const name = d.data.taxon_name || "";
        const label = name.length > maxChars ? name.slice(0, maxChars - 1) + "\u2026" : name;
        d3.select(this).append("text")
          .attr("x", d.y0 + 4)
          .attr("y", d.x0 + h / 2 + fontSize * 0.35)
          .attr("fill", "#f0f0f0")
          .attr("font-size", fontSize + "px")
          .attr("font-family", "IBM Plex Sans, sans-serif")
          .attr("pointer-events", "none")
          .text(`${label} (${formatNumber(d.data.reads_clade || 0)})`);
      }
    });

    // Setup zoom
    const zoom = d3.zoom()
      .scaleExtent([0.2, 6])
      .on("zoom", (event) => {
        g.attr("transform", event.transform);
      });
    svg.call(zoom);
    zoomRef.current = zoom;
  }, [treeRoot, HEIGHT, WIDTH]);

  function handleZoomIn() {
    if (svgRef.current && zoomRef.current) {
      d3.select(svgRef.current).transition().duration(300).call(zoomRef.current.scaleBy, 1.4);
    }
  }
  function handleZoomOut() {
    if (svgRef.current && zoomRef.current) {
      d3.select(svgRef.current).transition().duration(300).call(zoomRef.current.scaleBy, 0.7);
    }
  }
  function handleZoomReset() {
    if (svgRef.current && zoomRef.current) {
      d3.select(svgRef.current).transition().duration(300).call(zoomRef.current.transform, d3.zoomIdentity);
    }
  }

  if (!items?.length) {
    return (
      <section className="panel">
        <div className="panel-title">Taxonomic Chart of Classified Reads</div>
        <div className="chart-empty">Hierarchy chart becomes available once Kraken2 results are parsed.</div>
      </section>
    );
  }

  return (
    <section className="panel sankey-panel">
      <div className="panel-title-row">
        <div className="panel-title sankey-title">Taxonomic Chart of Classified Reads</div>
        <div className="sankey-controls">
          <div className="zoom-controls">
            <button className="zoom-btn" type="button" onClick={handleZoomIn} title="Zoom in">+</button>
            <button className="zoom-btn" type="button" onClick={handleZoomOut} title="Zoom out">&minus;</button>
            <button className="zoom-btn" type="button" onClick={handleZoomReset} title="Reset zoom">Reset</button>
          </div>
          <button
            className="secondary-button flow-save-btn"
            type="button"
            onClick={() => svgRef.current && saveSvg(svgRef.current, "taxonomy-chart.svg")}
          >
            Save Image
          </button>
        </div>
      </div>
      <div className="sankey-container" style={{ position: "relative" }}>
        <svg
          ref={svgRef}
          className="sankey-svg"
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          preserveAspectRatio="xMinYMin meet"
        >
          <rect className="bg-rect" width={WIDTH} height={HEIGHT} fill="#0d1117" rx="8" />
          <g ref={gRef} />
        </svg>
        {hovered && (
          <div className="flow-tooltip" style={{ left: tooltipPos.x, top: tooltipPos.y }}>
            <div className="flow-tooltip-name">{hovered.taxon_name}</div>
            <div className="flow-tooltip-meta">
              Rank: {hovered.normalized_rank}<br />
              Clade reads: {formatNumber(hovered.reads_clade || 0)}<br />
              Direct reads: {formatNumber(hovered.reads_direct || 0)}<br />
              % of reads: {formatPercent(hovered.percent_of_reads || 0, 2)}
              {hovered.taxon_id && <><br />Tax ID: {hovered.taxon_id}</>}
            </div>
          </div>
        )}
      </div>
    </section>
  );
}
