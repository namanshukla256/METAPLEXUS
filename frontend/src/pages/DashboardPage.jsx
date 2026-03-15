import { Link } from "react-router-dom";

import { CompositionDonut } from "../components/CompositionDonut";
import { EmptyState } from "../components/EmptyState";
import { JobsTable } from "../components/JobsTable";
import { LoadingState } from "../components/LoadingState";
import { MetricCard } from "../components/MetricCard";
import { useDashboardQuery, useHealthQuery } from "../hooks/queries";
import { formatPercent } from "../lib/format";

export function DashboardPage() {
  const dashboardQuery = useDashboardQuery();
  const healthQuery = useHealthQuery();

  if (dashboardQuery.isLoading || healthQuery.isLoading) {
    return <LoadingState label="Loading dashboard…" />;
  }

  if (dashboardQuery.isError) {
    return (
      <EmptyState
        title="Dashboard unavailable"
        description={dashboardQuery.error.message}
        action={
          <button className="primary-button" type="button" onClick={() => dashboardQuery.refetch()}>
            Retry
          </button>
        }
      />
    );
  }

  const dashboard = dashboardQuery.data;
  if (dashboard.workspace_empty) {
    return (
      <EmptyState
        title="Your workspace is ready for its first run"
        description="Upload one FASTQ pair or a single-end file to start building local summaries, charts, and artifacts."
        action={
          <Link className="primary-button" to="/upload">
            Submit FASTQ
          </Link>
        }
      />
    );
  }

  return (
    <div className="page-stack">
      <section className="hero-panel">
        <div>
          <div className="hero-kicker">Local-first metagenomics</div>
          <h1 className="hero-title">Scientific review, without the queueing guesswork.</h1>
          <p className="hero-copy">
            Track live Kraken2 work, recent classifications, and dominant taxa across the current workstation.
          </p>
        </div>
        <div className="hero-meta">
          <div className="hero-meta-label">Runner mode</div>
          <div className="hero-meta-value">{dashboard.runner_mode}</div>
          <div className="hero-meta-sub">API {healthQuery.data?.status || "unknown"} · local SQLite attached</div>
        </div>
      </section>

      <section className="metrics-grid">
        <MetricCard label="Total jobs" value={dashboard.summary.total_jobs} detail="All submissions in this workspace" tone="default" />
        <MetricCard label="Queued" value={dashboard.summary.queued_jobs} detail="Waiting for worker pickup" tone="info" />
        <MetricCard label="Running" value={dashboard.summary.running_jobs} detail="Includes parsing and in-flight jobs" tone="accent" />
        <MetricCard
          label="Completed"
          value={dashboard.summary.completed_jobs}
          detail={`Avg classified ${formatPercent(dashboard.summary.average_classified_percent)}`}
          tone="success"
        />
      </section>

      <section className="content-grid">
        <div className="panel">
          <div className="panel-title-row">
            <div className="panel-title">Recent Jobs</div>
            <Link className="text-link" to="/jobs">
              View all
            </Link>
          </div>
          <JobsTable jobs={dashboard.recent_jobs.slice(0, 6)} compact />
        </div>
        <div className="stack-grid">
          <section className="panel">
            <div className="panel-title">Top Taxa Across Recent Completed Jobs</div>
            <div className="rank-list">
              {dashboard.top_taxa.length ? (
                dashboard.top_taxa.map((item, index) => (
                  <div className="rank-item" key={item.taxon_name}>
                    <div className="rank-row">
                      <span>{item.taxon_name}</span>
                      <span>{item.average_percent.toFixed(1)}%</span>
                    </div>
                    <div className="rank-track">
                      <div className="rank-fill" style={{ width: `${Math.max(item.average_percent, 4)}%`, animationDelay: `${index * 60}ms` }} />
                    </div>
                    <div className="panel-note">present in {item.sample_count} recent sample(s)</div>
                  </div>
                ))
              ) : (
                <div className="chart-empty">Completed runs will populate cross-sample taxa rankings here.</div>
              )}
            </div>
          </section>
          <CompositionDonut title="Recent Phylum Distribution" items={dashboard.recent_distribution} />
        </div>
      </section>
    </div>
  );
}
