import { useMemo, useState } from "react";

import { formatNumber, formatPercent, titleCase } from "../lib/format";

const rankOptions = [
  "",
  "root",
  "root_branch",
  "domain",
  "kingdom",
  "phylum",
  "class",
  "order",
  "family",
  "genus",
  "species",
  "subspecies_or_leaf",
  "other",
];

const columns = [
  { key: "taxon_name", label: "Organism Name" },
  { key: "normalized_rank", label: "Rank" },
  { key: "taxon_id", label: "Tax ID" },
  { key: "percent_of_reads", label: "% of All Reads" },
  { key: "reads_direct", label: "# of Reads" },
  { key: "reads_clade", label: "Reads w/ Children", tooltip: "Total reads assigned to this taxon and all its descendants" },
  { key: "est_depth", label: "Est. Depth", tooltip: "Requires genome size reference data" },
  { key: "est_abundance", label: "Est. Abundance" },
];

function SortIcon({ active, direction }) {
  if (!active) return <span className="sort-icon sort-icon-inactive">&nbsp;\u2195</span>;
  return <span className="sort-icon">{direction === "asc" ? "\u2191" : "\u2193"}</span>;
}

function exportRowCsv(row) {
  const headers = ["Organism Name", "Rank", "Tax ID", "% of All Reads", "# of Reads", "Reads w/ Children"];
  const vals = [row.taxon_name, row.normalized_rank, row.taxon_id ?? "", row.percent_of_reads?.toFixed(4) ?? "", row.reads_direct ?? "", row.reads_clade ?? ""];
  const csv = [headers, vals].map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${row.taxon_name || "taxon"}.csv`;
  a.click();
  URL.revokeObjectURL(url);
}

function exportCsv(items, filename) {
  const headers = ["Organism Name", "Rank", "Tax ID", "% of All Reads", "# of Reads", "Reads w/ Children", "Est. Depth", "Est. Abundance"];
  const rows = items.map((r) => [
    r.taxon_name,
    r.normalized_rank,
    r.taxon_id ?? "",
    r.percent_of_reads?.toFixed(4) ?? "",
    r.reads_direct ?? "",
    r.reads_clade ?? "",
    "",
    r.normalized_rank === "species" ? r.percent_of_reads?.toFixed(2) + "%" : "",
  ]);
  const csv = [headers, ...rows].map((r) => r.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\n");
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function ResultTable({
  items,
  loading,
  search,
  rank,
  page,
  pageSize,
  total,
  totalReads,
  onSearchChange,
  onRankChange,
  onPageChange,
  jobId,
}) {
  const [sortField, setSortField] = useState("");
  const [sortDir, setSortDir] = useState("desc");

  function handleSort(field) {
    if (sortField === field) {
      if (sortDir === "desc") setSortDir("asc");
      else { setSortField(""); setSortDir("desc"); }
    } else {
      setSortField(field);
      setSortDir("desc");
    }
  }

  const sortedItems = useMemo(() => {
    if (!sortField || !items?.length) return items || [];
    const sorted = [...items].sort((a, b) => {
      let va = a[sortField];
      let vb = b[sortField];
      if (typeof va === "string") va = va.toLowerCase();
      if (typeof vb === "string") vb = vb.toLowerCase();
      if (va == null) return 1;
      if (vb == null) return -1;
      if (va < vb) return sortDir === "asc" ? -1 : 1;
      if (va > vb) return sortDir === "asc" ? 1 : -1;
      return 0;
    });
    return sorted;
  }, [items, sortField, sortDir]);

  const startRow = total ? (page - 1) * pageSize + 1 : 0;
  const endRow = total ? Math.min(page * pageSize, total) : 0;
  const confidenceThreshold = totalReads ? totalReads * 0.01 : 0;

  return (
    <section className="panel">
      <div className="panel-title-row">
        <div className="panel-title">Complete Result Table</div>
        <button
          className="secondary-button export-btn"
          type="button"
          onClick={() => exportCsv(items, `metaplexus-results-${jobId || "export"}.csv`)}
          disabled={!items?.length}
        >
          Save CSV
        </button>
      </div>
      <div className="filters-row">
        <input
          className="text-input"
          type="text"
          value={search}
          placeholder="Type to filter results..."
          onChange={(event) => onSearchChange(event.target.value)}
        />
        <select className="select-input" value={rank} onChange={(event) => onRankChange(event.target.value)}>
          {rankOptions.map((option) => (
            <option key={option || "all"} value={option}>
              {option ? titleCase(option) : "All ranks"}
            </option>
          ))}
        </select>
      </div>
      <div className="table-shell">
        <table className="data-table">
          <thead>
            <tr>
              {columns.map((col) => (
                <th
                  key={col.key}
                  className="sortable-th"
                  onClick={() => handleSort(col.key)}
                  title={col.tooltip || `Sort by ${col.label}`}
                >
                  {col.label}
                  {col.tooltip && <span className="table-header-info" title={col.tooltip}> &#9432;</span>}
                  <SortIcon active={sortField === col.key} direction={sortDir} />
                </th>
              ))}
              <th></th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr>
                <td colSpan={columns.length + 1} className="table-empty">
                  Loading result rows...
                </td>
              </tr>
            ) : sortedItems.length ? (
              sortedItems.map((row) => {
                const isSpecies = row.normalized_rank === "species";
                const isHighConfidence = isSpecies && row.reads_clade > confidenceThreshold;
                return (
                  <tr key={`${row.taxon_id}-${row.display_order}`}>
                    <td>
                      <span className="taxon-cell" style={{ paddingLeft: `${Math.min(row.depth * 16, 96)}px` }}>
                        {row.taxon_name}
                      </span>
                    </td>
                    <td>{titleCase(row.normalized_rank)}</td>
                    <td className="mono table-link">{row.taxon_id ?? "\u2014"}</td>
                    <td className="mono">{formatPercent(row.percent_of_reads, 2)}</td>
                    <td className="mono">{formatNumber(row.reads_direct)}</td>
                    <td className="mono">{formatNumber(row.reads_clade)}</td>
                    <td className="mono" title="Requires genome size reference data">{"\u2014"}</td>
                    <td className="mono">{isSpecies ? formatPercent(row.percent_of_reads, 2) : "\u2014"}</td>
                    <td className="table-actions-cell">
                      {isHighConfidence && <span className="confidence-star" title="High confidence call">{"\u2605"}</span>}
                      <button className="row-download-btn" type="button" title="Download row" onClick={() => exportRowCsv(row)}>{"\u2913"}</button>
                    </td>
                  </tr>
                );
              })
            ) : (
              <tr>
                <td colSpan={columns.length + 1} className="table-empty">
                  No rows matched the current search and rank filters.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="pagination-row">
        <span className="panel-note">
          Showing {total} {total === 1 ? "entry" : "entries"}
          {(search || rank) ? " (filtered)" : ""}
        </span>
        <div className="pagination-actions">
          <button className="secondary-button" type="button" disabled={page <= 1} onClick={() => onPageChange(page - 1)}>
            Previous
          </button>
          <button
            className="secondary-button"
            type="button"
            disabled={page * pageSize >= total}
            onClick={() => onPageChange(page + 1)}
          >
            Next
          </button>
        </div>
      </div>
      <div className="table-footer-note">
        Abundance and depth estimates are provided for all medium- and high-confidence species calls.
        <span className="confidence-star"> &#9733;</span> indicates a high confidence call.
      </div>
    </section>
  );
}
