import * as d3 from "d3";
import { useEffect, useMemo, useRef, useState } from "react";

import { formatPercent } from "../lib/format";

const CHART_COLORS = [
  "#4a90d9", "#e8954a", "#5aaa5a", "#d45a5a", "#7a6b8a",
  "#5b8fa8", "#d6a85d", "#c97b63", "#8ebd8d", "#9a7bba",
  "#d48aaa", "#6bbb9a", "#b0855a", "#4abbc7", "#c9635a",
  "#7ab84a", "#d49f4a", "#5a7ac9", "#bb6ab0", "#8c6e5d",
];

function stableColor(name) {
  let hash = 0;
  for (let i = 0; i < name.length; i++) {
    hash = name.charCodeAt(i) + ((hash << 5) - hash);
  }
  return CHART_COLORS[Math.abs(hash) % CHART_COLORS.length];
}

export function StackedBarChart({ compositions, summaries, yAxisMode, hiddenTaxa, onToggleTaxon, svgRef: externalRef }) {
  const containerRef = useRef(null);
  const localSvgRef = useRef(null);
  const svgRef = externalRef || localSvgRef;
  const [hovered, setHovered] = useState(null);
  const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });

  const { allTaxa, stackData, colorMap } = useMemo(() => {
    if (!compositions || !summaries?.length) return { allTaxa: [], stackData: [], colorMap: {} };

    const taxaSet = new Set();
    for (const jobId of Object.keys(compositions)) {
      for (const entry of compositions[jobId]) {
        if (!hiddenTaxa?.has(entry.taxon_name)) {
          taxaSet.add(entry.taxon_name);
        }
      }
    }
    const taxa = [...taxaSet];

    const cm = {};
    for (const t of taxa) cm[t] = stableColor(t);

    const data = summaries.map((s) => {
      const row = { jobId: s.job_id, sample: s.sample_name };
      const entries = compositions[s.job_id] || [];
      for (const t of taxa) {
        const e = entries.find((x) => x.taxon_name === t);
        row[t] = e ? e.percent : 0;
      }
      return row;
    });

    return { allTaxa: taxa, stackData: data, colorMap: cm };
  }, [compositions, summaries, hiddenTaxa]);

  useEffect(() => {
    if (!svgRef.current || !stackData.length || !allTaxa.length) return;

    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const margin = { top: 20, right: 220, bottom: 120, left: 60 };
    const width = 900;
    const height = 450;
    const innerW = width - margin.left - margin.right;
    const innerH = height - margin.top - margin.bottom;

    svg.attr("viewBox", `0 0 ${width} ${height}`).attr("preserveAspectRatio", "xMidYMid meet");

    const g = svg.append("g").attr("transform", `translate(${margin.left},${margin.top})`);

    const x = d3.scaleBand().domain(stackData.map((d) => d.sample)).range([0, innerW]).padding(0.25);

    // Compute y-domain based on mode
    let yMax;
    if (yAxisMode === "relative") {
      yMax = 1;
      // Normalize each row to sum to 1
      for (const row of stackData) {
        const total = allTaxa.reduce((s, t) => s + (row[t] || 0), 0) || 1;
        for (const t of allTaxa) row[t] = (row[t] || 0) / total;
      }
    } else if (yAxisMode === "normalized") {
      yMax = 100;
    } else {
      yMax = d3.max(stackData, (d) => allTaxa.reduce((s, t) => s + (d[t] || 0), 0)) || 100;
    }

    const y = d3.scaleLinear().domain([0, yMax]).range([innerH, 0]);

    const stack = d3.stack().keys(allTaxa);
    const series = stack(stackData);

    // Draw bars
    series.forEach((s) => {
      g.selectAll(`.bar-${s.key.replace(/\W/g, "_")}`)
        .data(s)
        .enter()
        .append("rect")
        .attr("x", (d) => x(d.data.sample))
        .attr("y", (d) => y(d[1]))
        .attr("width", x.bandwidth())
        .attr("height", (d) => Math.max(0, y(d[0]) - y(d[1])))
        .attr("fill", colorMap[s.key] || "#888")
        .attr("opacity", 0.9)
        .style("cursor", "pointer")
        .on("mouseenter", function (event) {
          d3.select(this).attr("opacity", 1).attr("stroke", "#fff").attr("stroke-width", 1);
          setHovered(s.key);
          const rect = svgRef.current.getBoundingClientRect();
          setTooltipPos({ x: event.clientX - rect.left + 10, y: event.clientY - rect.top - 10 });
        })
        .on("mouseleave", function () {
          d3.select(this).attr("opacity", 0.9).attr("stroke", "none");
          setHovered(null);
        });
    });

    // Y axis
    g.append("g").call(d3.axisLeft(y).ticks(6).tickFormat(yAxisMode === "relative" ? d3.format(".0%") : d3.format(".0f")))
      .selectAll("text").attr("fill", "var(--text-soft)").attr("font-size", "10px");
    g.selectAll(".domain, .tick line").attr("stroke", "var(--line)");

    // X axis labels
    g.append("g").attr("transform", `translate(0,${innerH})`)
      .selectAll("text.label")
      .data(stackData)
      .enter()
      .append("text")
      .attr("x", (d) => x(d.sample) + x.bandwidth() / 2)
      .attr("y", 14)
      .attr("text-anchor", "middle")
      .attr("fill", "var(--text)")
      .attr("font-size", "11px")
      .attr("font-weight", "600")
      .text((d) => d.sample.length > 16 ? d.sample.slice(0, 15) + "\u2026" : d.sample);

    // Summary stats below labels
    summaries.forEach((s) => {
      const cx = x(s.sample_name) + x.bandwidth() / 2;
      if (cx === undefined) return;
      g.append("text").attr("x", cx).attr("y", innerH + 30).attr("text-anchor", "middle")
        .attr("fill", "var(--text-dim)").attr("font-size", "9px").attr("font-family", "IBM Plex Mono, monospace")
        .text(`${s.classified_percent?.toFixed(0) || "?"}% classified`);
      if (s.shannon_index != null) {
        g.append("text").attr("x", cx).attr("y", innerH + 44).attr("text-anchor", "middle")
          .attr("fill", "var(--text-dim)").attr("font-size", "9px").attr("font-family", "IBM Plex Mono, monospace")
          .text(`Shannon: ${s.shannon_index}`);
      }
      if (s.simpson_index != null) {
        g.append("text").attr("x", cx).attr("y", innerH + 58).attr("text-anchor", "middle")
          .attr("fill", "var(--text-dim)").attr("font-size", "9px").attr("font-family", "IBM Plex Mono, monospace")
          .text(`Simpson: ${s.simpson_index}`);
      }
    });

    // Legend
    const legendG = svg.append("g").attr("transform", `translate(${width - margin.right + 16}, ${margin.top})`);
    allTaxa.forEach((taxon, i) => {
      const ly = i * 18;
      legendG.append("rect").attr("x", 0).attr("y", ly).attr("width", 12).attr("height", 12).attr("rx", 2)
        .attr("fill", colorMap[taxon]).attr("opacity", hovered === taxon ? 1 : 0.8)
        .style("cursor", "pointer")
        .on("click", () => onToggleTaxon?.(taxon));
      legendG.append("text").attr("x", 18).attr("y", ly + 10)
        .attr("fill", "var(--text-soft)").attr("font-size", "10px")
        .text(taxon.length > 22 ? taxon.slice(0, 21) + "\u2026" : taxon);
    });

    // "N not shown" text
    const maxShown = allTaxa.length;
    const totalCounts = summaries.map((s) => s.total_taxa_count || 0);
    const maxTotal = Math.max(...totalCounts, 0);
    if (maxTotal > maxShown) {
      legendG.append("text").attr("x", 0).attr("y", allTaxa.length * 18 + 14)
        .attr("fill", "var(--text-dim)").attr("font-size", "10px").attr("font-style", "italic")
        .text(`${maxTotal - maxShown} not shown`);
    }
  }, [stackData, allTaxa, colorMap, yAxisMode, summaries, hovered]);

  if (!compositions || !summaries?.length) {
    return <div className="chart-empty">Select samples to see comparison chart.</div>;
  }

  return (
    <section className="panel">
      <div className="panel-title">Stacked Composition</div>
      <div className="stacked-chart-container" ref={containerRef} style={{ position: "relative" }}>
        <svg ref={svgRef} className="stacked-chart-svg" />
        {hovered && (
          <div className="flow-tooltip" style={{ left: tooltipPos.x, top: tooltipPos.y }}>
            <div className="flow-tooltip-name">{hovered}</div>
          </div>
        )}
      </div>
    </section>
  );
}
