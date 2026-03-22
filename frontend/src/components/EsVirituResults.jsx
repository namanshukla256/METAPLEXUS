import { useEffect, useMemo, useState } from "react";
import { apiRequest } from "../lib/api";
import { VirusDetectionTable } from "./VirusDetectionTable";

export function EsVirituResults({ toolResult }) {
  const [reportExpanded, setReportExpanded] = useState(true);
  const [reportHtml, setReportHtml] = useState("");
  const [reportLoading, setReportLoading] = useState(false);
  const [reportError, setReportError] = useState("");
  const metrics = toolResult?.summary_metrics || {};
  const topViruses = toolResult?.top_viruses || [];
  const familyDist = toolResult?.family_distribution || [];
  const reportPath = toolResult?.html_report_url || null;

  useEffect(() => {
    let cancelled = false;

    async function loadReport() {
      if (!reportPath) {
        setReportHtml("");
        setReportError("");
        return;
      }

      setReportLoading(true);
      setReportError("");

      try {
        const response = await apiRequest(reportPath, {
          headers: { Accept: "text/html" },
        });
        const html = await response.text();
        if (!cancelled) {
          setReportHtml(html);
        }
      } catch (error) {
        if (!cancelled) {
          setReportHtml("");
          setReportError(error.message || "Unable to load the EsViritu report.");
        }
      } finally {
        if (!cancelled) {
          setReportLoading(false);
        }
      }
    }

    loadReport();

    return () => {
      cancelled = true;
    };
  }, [reportPath]);

  const reportBlobUrl = useMemo(() => {
    if (!reportHtml) {
      return null;
    }
    return URL.createObjectURL(new Blob([reportHtml], { type: "text/html" }));
  }, [reportHtml]);

  useEffect(() => {
    return () => {
      if (reportBlobUrl) {
        URL.revokeObjectURL(reportBlobUrl);
      }
    };
  }, [reportBlobUrl]);

  if (!toolResult) {
    return <div className="panel-note">No EsViritu results available.</div>;
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="metric-grid">
          <MetricCard label="Viruses Detected" value={toolResult.virus_count ?? 0} />
          <MetricCard label="Filtered Reads" value={(toolResult.total_filtered_reads ?? 0).toLocaleString()} />
          <MetricCard
            label="Top Virus (RPKMF)"
            value={metrics.top_virus_name || "\u2014"}
            sub={metrics.top_virus_rpkmf != null ? `RPKMF: ${metrics.top_virus_rpkmf.toFixed(2)}` : ""}
          />
          <MetricCard
            label="Avg Read Identity"
            value={metrics.avg_read_identity != null ? `${(metrics.avg_read_identity * 100).toFixed(1)}%` : "\u2014"}
          />
        </div>
      </section>

      {reportPath && (
        <section className="panel">
          <div className="panel-title-row">
            <div className="panel-title">EsViritu Interactive Report</div>
            <div style={{ display: "flex", gap: 8 }}>
              <a
                className="secondary-button"
                href={reportBlobUrl || "#"}
                target="_blank"
                rel="noopener noreferrer"
                aria-disabled={!reportBlobUrl}
                onClick={(event) => {
                  if (!reportBlobUrl) {
                    event.preventDefault();
                  }
                }}
              >
                Open in new tab
              </a>
              <button
                className="secondary-button"
                type="button"
                onClick={() => setReportExpanded((p) => !p)}
              >
                {reportExpanded ? "Collapse" : "Expand"}
              </button>
            </div>
          </div>
          {reportLoading && <div className="panel-note">Loading EsViritu report…</div>}
          {reportError && <div className="message-block danger">{reportError}</div>}
          {reportExpanded && (
            <iframe
              srcDoc={reportHtml}
              title="EsViritu Report"
              className="esviritu-report-frame"
            />
          )}
        </section>
      )}

      {familyDist.length > 0 && (
        <section className="panel">
          <div className="panel-title">Viral Family Distribution</div>
          <div className="sequence-list">
            {familyDist.map((f) => (
              <div key={f.family} className="sequence-row">
                <span>{f.family}</span>
                <strong>{f.virus_count} virus{f.virus_count !== 1 ? "es" : ""} \u2014 {f.percent_of_reads?.toFixed(2)}% of reads</strong>
              </div>
            ))}
          </div>
        </section>
      )}

      {topViruses.length > 0 && (
        <section className="panel">
          <div className="panel-title">Detected Viruses</div>
          <VirusDetectionTable viruses={topViruses} />
        </section>
      )}
    </div>
  );
}

function MetricCard({ label, value, sub }) {
  return (
    <div className="metric-card">
      <div className="metric-label">{label}</div>
      <div className="metric-value">{value}</div>
      {sub && <div className="metric-sub">{sub}</div>}
    </div>
  );
}
