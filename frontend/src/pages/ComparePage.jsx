import { useCallback, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { CompareControls } from "../components/CompareControls";
import { EmptyState } from "../components/EmptyState";
import { LoadingState } from "../components/LoadingState";
import { StackedBarChart } from "../components/StackedBarChart";
import { useCompareQuery, useJobsQuery } from "../hooks/queries";
import { formatNumber, formatPercent } from "../lib/format";
import { saveSvg } from "../lib/svg";

const jobPalette = ["#4a90d9", "#e8954a", "#5aaa5a", "#d45a5a", "#7a6b8a"];

function MetricsTable({ summaries }) {
  return (
    <section className="panel">
      <div className="panel-title">Metrics Comparison</div>
      <div className="table-shell">
        <table className="data-table compare-metrics-table">
          <thead>
            <tr>
              <th>Metric</th>
              {summaries.map((s) => <th key={s.job_id}>{s.sample_name}</th>)}
            </tr>
          </thead>
          <tbody>
            <tr><td>Total Reads</td>{summaries.map((s) => <td key={s.job_id} className="mono">{formatNumber(s.total_reads)}</td>)}</tr>
            <tr><td>Classified Reads</td>{summaries.map((s) => <td key={s.job_id} className="mono">{formatNumber(s.classified_reads)}</td>)}</tr>
            <tr><td>Classified %</td>{summaries.map((s) => <td key={s.job_id} className="mono">{formatPercent(s.classified_percent, 2)}</td>)}</tr>
            <tr><td>Top Taxon</td>{summaries.map((s) => <td key={s.job_id}>{s.top_taxon_name || "\u2014"}</td>)}</tr>
            <tr><td>Top Taxon %</td>{summaries.map((s) => <td key={s.job_id} className="mono">{s.top_taxon_percent ? formatPercent(s.top_taxon_percent, 2) : "\u2014"}</td>)}</tr>
            <tr><td>Shannon Index</td>{summaries.map((s) => <td key={s.job_id} className="mono">{s.shannon_index ?? "\u2014"}</td>)}</tr>
            <tr><td>Simpson Index</td>{summaries.map((s) => <td key={s.job_id} className="mono">{s.simpson_index ?? "\u2014"}</td>)}</tr>
            <tr><td>Database</td>{summaries.map((s) => <td key={s.job_id} className="mono">{s.database_key || "\u2014"}</td>)}</tr>
          </tbody>
        </table>
      </div>
    </section>
  );
}

function VennDiagram({ overlap, summaries }) {
  if (summaries.length !== 2) {
    return (
      <section className="panel">
        <div className="panel-title">Species Overlap</div>
        <div style={{ padding: "12px 0", fontSize: "0.88rem" }}>
          <strong>Shared:</strong> {overlap.shared_count}
          {summaries.map((s) => (
            <span key={s.job_id}> | <strong>Unique to {s.sample_name}:</strong> {overlap.unique_counts[s.job_id] || 0}</span>
          ))}
        </div>
      </section>
    );
  }
  const [a, b] = summaries;
  return (
    <section className="panel">
      <div className="panel-title">Species Overlap</div>
      <div className="venn-container">
        <svg className="venn-svg" viewBox="0 0 400 220">
          <circle cx="145" cy="110" r="90" fill={jobPalette[0]} opacity="0.25" stroke={jobPalette[0]} strokeWidth="2" />
          <circle cx="255" cy="110" r="90" fill={jobPalette[1]} opacity="0.25" stroke={jobPalette[1]} strokeWidth="2" />
          <text x="100" y="108" textAnchor="middle" fontSize="28" fontWeight="700" fill="var(--text)">{overlap.unique_counts[a.job_id] || 0}</text>
          <text x="100" y="130" textAnchor="middle" fontSize="11" fill="var(--text-soft)">unique</text>
          <text x="200" y="108" textAnchor="middle" fontSize="28" fontWeight="700" fill="var(--accent)">{overlap.shared_count}</text>
          <text x="200" y="130" textAnchor="middle" fontSize="11" fill="var(--text-soft)">shared</text>
          <text x="300" y="108" textAnchor="middle" fontSize="28" fontWeight="700" fill="var(--text)">{overlap.unique_counts[b.job_id] || 0}</text>
          <text x="300" y="130" textAnchor="middle" fontSize="11" fill="var(--text-soft)">unique</text>
          <text x="145" y="215" textAnchor="middle" fontSize="12" fill="var(--text-dim)">{a.sample_name}</text>
          <text x="255" y="215" textAnchor="middle" fontSize="12" fill="var(--text-dim)">{b.sample_name}</text>
        </svg>
      </div>
    </section>
  );
}

function exportComparison(data) {
  const { job_summaries: summaries, merged_taxa } = data;
  const jobIds = summaries.map((s) => s.job_id);
  const headers = ["Taxon", ...summaries.map((s) => s.sample_name + " (% reads)")];
  const rows = merged_taxa.map((t) => [t.taxon_name, ...jobIds.map((id) => (t.per_job[id] || 0).toFixed(2))]);
  const csv = [headers, ...rows].map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = "metaplexus-comparison.csv";
  a.click();
  URL.revokeObjectURL(url);
}

export function ComparePage() {
  const [searchParams] = useSearchParams();
  const preselected = searchParams.get("job");
  const [selectedIds, setSelectedIds] = useState(() => (preselected ? [preselected] : []));
  const [rank, setRank] = useState("species");
  const [minPercent, setMinPercent] = useState(0);
  const [limit, setLimit] = useState(20);
  const [yAxisMode, setYAxisMode] = useState("relative");
  const [hiddenTaxa, setHiddenTaxa] = useState(new Set());
  const chartRef = useRef(null);

  const jobsQuery = useJobsQuery();
  const completedJobs = useMemo(() => (jobsQuery.data?.items || []).filter((j) => j.status === "complete"), [jobsQuery.data]);
  const compareQuery = useCompareQuery(selectedIds, { rank, minPercent, limit, enabled: selectedIds.length >= 2 });

  const toggleJob = useCallback((id) => {
    setSelectedIds((prev) => prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 5 ? [...prev, id] : prev);
  }, []);

  const toggleTaxon = useCallback((name) => {
    setHiddenTaxa((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name); else next.add(name);
      return next;
    });
  }, []);

  if (jobsQuery.isLoading) return <LoadingState label="Loading jobs..." />;
  if (!completedJobs.length) return <EmptyState title="No completed jobs" description="Complete at least 2 analysis jobs to compare." />;

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-title">Select Samples to Compare (2-5)</div>
        <div className="compare-selector">
          {completedJobs.map((job) => (
            <label key={job.id} className={`compare-job-check${selectedIds.includes(job.id) ? " selected" : ""}`} onClick={() => toggleJob(job.id)}>
              <input type="checkbox" checked={selectedIds.includes(job.id)} readOnly style={{ accentColor: "var(--accent)" }} />
              {job.sample_name}
            </label>
          ))}
        </div>
        {selectedIds.length < 2 && <div className="panel-note" style={{ marginTop: 10 }}>Select at least 2 completed jobs.</div>}
      </section>

      {selectedIds.length >= 2 && (
        <CompareControls
          rank={rank} onRankChange={setRank}
          minPercent={minPercent} onMinPercentChange={setMinPercent}
          limit={limit} onLimitChange={setLimit}
          yAxisMode={yAxisMode} onYAxisModeChange={setYAxisMode}
          onExport={() => compareQuery.data && exportComparison(compareQuery.data)}
          onSaveImage={() => chartRef.current && saveSvg(chartRef.current, "compare-chart.svg")}
        />
      )}

      {compareQuery.isLoading && <LoadingState label="Comparing samples..." />}

      {compareQuery.data && (
        <>
          <StackedBarChart
            compositions={compareQuery.data.stacked_compositions}
            summaries={compareQuery.data.job_summaries}
            yAxisMode={yAxisMode}
            hiddenTaxa={hiddenTaxa}
            onToggleTaxon={toggleTaxon}
            svgRef={chartRef}
          />
          <MetricsTable summaries={compareQuery.data.job_summaries} />
          <VennDiagram overlap={compareQuery.data.overlap} summaries={compareQuery.data.job_summaries} />
        </>
      )}
    </div>
  );
}
