import { useMemo, useState } from "react";

export function VirusDetectionTable({ viruses }) {
  const [sortKey, setSortKey] = useState("rpkmf");
  const [sortAsc, setSortAsc] = useState(false);
  const [search, setSearch] = useState("");

  const filtered = useMemo(() => {
    let rows = viruses;
    if (search.trim()) {
      const q = search.trim().toLowerCase();
      rows = rows.filter(
        (v) =>
          (v.name || "").toLowerCase().includes(q) ||
          (v.family || "").toLowerCase().includes(q) ||
          (v.species || "").toLowerCase().includes(q) ||
          (v.accession || "").toLowerCase().includes(q)
      );
    }
    return [...rows].sort((a, b) => {
      const va = a[sortKey] ?? 0;
      const vb = b[sortKey] ?? 0;
      if (typeof va === "string") return sortAsc ? va.localeCompare(vb) : vb.localeCompare(va);
      return sortAsc ? va - vb : vb - va;
    });
  }, [viruses, search, sortKey, sortAsc]);

  function handleSort(key) {
    if (sortKey === key) {
      setSortAsc((prev) => !prev);
    } else {
      setSortKey(key);
      setSortAsc(false);
    }
  }

  const indicator = (key) => (sortKey === key ? (sortAsc ? " \u25B2" : " \u25BC") : "");

  return (
    <div>
      <div style={{ marginBottom: 8 }}>
        <input
          className="text-input"
          placeholder="Search viruses..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{ maxWidth: 300 }}
        />
      </div>
      <div style={{ overflowX: "auto" }}>
        <table className="virus-table">
          <thead>
            <tr>
              <th onClick={() => handleSort("name")}>Virus Name{indicator("name")}</th>
              <th onClick={() => handleSort("family")}>Family{indicator("family")}</th>
              <th onClick={() => handleSort("accession")}>Accession{indicator("accession")}</th>
              <th onClick={() => handleSort("rpkmf")}>RPKMF{indicator("rpkmf")}</th>
              <th onClick={() => handleSort("read_count")}>Read Count{indicator("read_count")}</th>
              <th onClick={() => handleSort("covered_bases")}>Covered Bases{indicator("covered_bases")}</th>
              <th onClick={() => handleSort("mean_coverage")}>Mean Coverage{indicator("mean_coverage")}</th>
              <th onClick={() => handleSort("avg_read_identity")}>Avg Identity{indicator("avg_read_identity")}</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={8} style={{ textAlign: "center", color: "var(--text-dim)" }}>
                  {search ? "No matching viruses found." : "No viruses detected."}
                </td>
              </tr>
            ) : (
              filtered.map((v, i) => (
                <tr key={v.accession || i}>
                  <td>{v.name || v.species || "—"}</td>
                  <td>{v.family || "—"}</td>
                  <td style={{ fontFamily: "var(--mono)", fontSize: "0.8rem" }}>{v.accession || "—"}</td>
                  <td>{v.rpkmf?.toFixed(2) ?? "—"}</td>
                  <td>{(v.read_count ?? 0).toLocaleString()}</td>
                  <td>{(v.covered_bases ?? 0).toLocaleString()}</td>
                  <td>{v.mean_coverage?.toFixed(2) ?? "—"}</td>
                  <td>{v.avg_read_identity != null ? `${(v.avg_read_identity * 100).toFixed(1)}%` : "—"}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
      <div className="panel-note" style={{ marginTop: 6 }}>
        Showing {filtered.length} of {viruses.length} viruses
      </div>
    </div>
  );
}
