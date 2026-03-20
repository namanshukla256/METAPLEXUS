import { useDeferredValue, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";

import { ActionBar } from "../components/ActionBar";
import { CompositionOverview } from "../components/CompositionOverview";
import { EmptyState } from "../components/EmptyState";
import { EsVirituResults } from "../components/EsVirituResults";
import { LoadingState } from "../components/LoadingState";
import { MetricCard } from "../components/MetricCard";
import { ResultTable } from "../components/ResultTable";
import { SampleComposition } from "../components/SampleComposition";
import { StatusBadge } from "../components/StatusBadge";
import { ACTIVE_JOB_STATUSES, useCancelJobMutation, useDeleteJobMutation, useJobDetailQuery, useResultsSummaryQuery, useResultsTableQuery, useRetryJobMutation } from "../hooks/queries";
import { formatNumber, formatPercent } from "../lib/format";

const STEP_DISPLAY = {
  upload: "Upload",
  queue: "Queue",
  kraken2: "Kraken2",
  parse: "Parse",
  esviritu: "EsViritu",
  parse_esviritu: "Parse EsViritu",
  publish: "Publish",
};

function StepTrail({ steps }) {
  return (
    <div className="step-grid">
      {steps.map((step) => (
        <div key={step.step_name} className={`step-card step-${step.status}`}>
          <div className="step-name">{STEP_DISPLAY[step.step_name] || step.step_name}</div>
          <div className="step-message">{step.message || "Waiting\u2026"}</div>
        </div>
      ))}
    </div>
  );
}

export function JobResultsPage() {
  const { id } = useParams();
  const [search, setSearch] = useState("");
  const [rank, setRank] = useState("");
  const [page, setPage] = useState(1);
  const [activeTool, setActiveTool] = useState(null);
  const deferredSearch = useDeferredValue(search);
  const navigate = useNavigate();
  const retryMutation = useRetryJobMutation();
  const deleteMutation = useDeleteJobMutation();
  const cancelMutation = useCancelJobMutation();

  function handleDelete() {
    if (window.confirm(`Delete "${jobQuery.data?.sample_name || id}"? This cannot be undone.`)) {
      deleteMutation.mutate(id, { onSuccess: () => navigate("/jobs") });
    }
  }

  function handleCancel() {
    cancelMutation.mutate(id);
  }

  const jobQuery = useJobDetailQuery(id, {
    refetchInterval: (query) => (ACTIVE_JOB_STATUSES.has(query.state.data?.status) ? 3000 : false),
  });

  const resultsEnabled = jobQuery.data?.status === "complete";
  const resultsQuery = useResultsSummaryQuery(id, { enabled: resultsEnabled });

  // Determine active tool for table query
  const tools = jobQuery.data?.analysis_tools || ["kraken2"];
  const currentTool = activeTool || tools[0];
  const showTabs = tools.length > 1;

  const tableQuery = useResultsTableQuery(
    {
      jobId: id,
      search: deferredSearch,
      rank,
      page,
      pageSize: 25,
      tool: currentTool,
    },
    { enabled: resultsEnabled },
  );

  if (jobQuery.isLoading) {
    return <LoadingState label="Loading job details\u2026" />;
  }

  if (jobQuery.isError) {
    return (
      <EmptyState
        title="Result page unavailable"
        description={jobQuery.error.message}
        action={
          <Link className="primary-button" to="/jobs">
            Back to jobs
          </Link>
        }
      />
    );
  }

  const job = jobQuery.data;

  if (job.status === "failed" || job.status === "canceled") {
    return (
      <div className="page-stack">
        <section className="panel">
          <div className="panel-title-row">
            <div>
              <div className="panel-title">{job.sample_name}</div>
              <div className="panel-note">{job.database_key}</div>
            </div>
            <StatusBadge status={job.status} />
          </div>
          <div className="message-block danger">{job.error_message || "This job did not complete successfully."}</div>
          <StepTrail steps={job.steps} />
          <div className="button-row">
            <button className="primary-button" type="button" onClick={() => retryMutation.mutate(job.id)}>
              Retry job
            </button>
            <Link className="secondary-button" to="/jobs">
              Back to jobs
            </Link>
            <button className="secondary-button danger-action" type="button" onClick={handleDelete}>
              Delete job
            </button>
          </div>
        </section>
      </div>
    );
  }

  if (ACTIVE_JOB_STATUSES.has(job.status)) {
    return (
      <div className="page-stack">
        <section className="panel">
          <div className="panel-title-row">
            <div>
              <div className="panel-title">{job.sample_name}</div>
              <div className="panel-note">
                {job.sample_type} &middot; {(job.analysis_tools || ["kraken2"]).map(t => t === "kraken2" ? "Kraken2" : "EsViritu").join(" + ")}
                {job.database_key ? ` \u00B7 ${job.database_key}` : ""}
              </div>
            </div>
            <StatusBadge status={job.status} />
          </div>
          <div className="message-block info">
            Results are not ready yet. This page will keep polling until parsing and publishing complete.
          </div>
          <StepTrail steps={job.steps} />
          <section className="panel inset-panel">
            <div className="panel-title">Recent log lines</div>
            <pre className="log-terminal">{job.log_summary.length ? job.log_summary.join("\n") : "No logs yet."}</pre>
          </section>
          <div className="button-row">
            <button
              className="secondary-button danger-action"
              type="button"
              onClick={handleCancel}
              disabled={cancelMutation.isPending}
            >
              {cancelMutation.isPending ? "Canceling..." : "Cancel job"}
            </button>
            <Link className="secondary-button" to="/jobs">
              Back to jobs
            </Link>
          </div>
        </section>
      </div>
    );
  }

  if (resultsQuery.isLoading) {
    return <LoadingState label="Loading published results\u2026" />;
  }

  if (resultsQuery.isError) {
    return (
      <EmptyState
        title="Published results unavailable"
        description={resultsQuery.error.message}
        action={
          <button className="primary-button" type="button" onClick={() => resultsQuery.refetch()}>
            Retry
          </button>
        }
      />
    );
  }

  const results = resultsQuery.data;
  const toolResults = results.tool_results || {};
  const kraken2Result = toolResults.kraken2;
  const esvirituResult = toolResults.esviritu;

  return (
    <div className="page-stack">
      {/* Header */}
      <section className="panel">
        <div className="panel-title-row">
          <div>
            <div className="panel-title">{job.sample_name}</div>
            <div className="panel-note">
              {job.sample_type} &middot; {job.host_label}
              {job.database_key ? ` \u00B7 ${job.database_key}` : ""}
              {" \u00B7 "}
              {tools.map(t => t === "kraken2" ? "Kraken2" : "EsViritu").join(" + ")}
            </div>
          </div>
          <StatusBadge status={job.status} />
        </div>
      </section>

      {/* Tool Tabs (only when multiple tools) */}
      {showTabs && (
        <div className="tool-tabs">
          {tools.map((t) => (
            <button
              key={t}
              className={`tool-tab${currentTool === t ? " active" : ""}`}
              onClick={() => {
                setActiveTool(t);
                setPage(1);
                setSearch("");
                setRank("");
              }}
            >
              {t === "kraken2" ? "Kraken2" : "EsViritu"}
            </button>
          ))}
        </div>
      )}

      {/* Kraken2 Results */}
      {currentTool === "kraken2" && kraken2Result && (
        <>
          <section className="panel">
            <CompositionOverview
              topTaxa={kraken2Result.top_taxa}
              classificationOverview={kraken2Result.classification_overview}
            />
            <div className="metrics-grid">
              <MetricCard
                label="Total reads"
                value={formatNumber(kraken2Result.summary_metrics.total_reads)}
                detail="Parsed from Kraken2 report"
                tone="info"
              />
              <MetricCard
                label="Classified reads"
                value={formatNumber(kraken2Result.summary_metrics.classified_reads)}
                detail={`${formatPercent(kraken2Result.summary_metrics.classified_percent, 2)} classified`}
                tone="success"
              />
              <MetricCard
                label="Unclassified reads"
                value={formatNumber(kraken2Result.summary_metrics.unclassified_reads)}
                detail="Reads left outside classified taxa"
                tone="warning"
              />
              <MetricCard
                label="Top taxon"
                value={kraken2Result.summary_metrics.top_taxon_name || "\u2014"}
                detail={formatPercent(kraken2Result.summary_metrics.top_taxon_percent, 2)}
                tone="accent"
              />
            </div>
          </section>

          <ActionBar artifacts={results.artifact_links} jobId={id} onDelete={handleDelete} analysisTools={tools} />
          <SampleComposition topTaxa={kraken2Result.top_taxa} jobId={id} />

          <ResultTable
            items={tableQuery.data?.items || []}
            loading={tableQuery.isLoading}
            search={search}
            rank={rank}
            page={page}
            pageSize={25}
            total={tableQuery.data?.total || 0}
            totalReads={kraken2Result.summary_metrics.total_reads}
            onSearchChange={(value) => { setSearch(value); setPage(1); }}
            onRankChange={(value) => { setRank(value); setPage(1); }}
            onPageChange={setPage}
            jobId={id}
          />
        </>
      )}

      {/* EsViritu Results */}
      {currentTool === "esviritu" && (
        <>
          <EsVirituResults toolResult={esvirituResult} />
          <ActionBar artifacts={results.artifact_links} jobId={id} onDelete={handleDelete} analysisTools={tools} />
        </>
      )}

      {/* Fallback: single Kraken2 tool with backward-compatible flat fields */}
      {currentTool === "kraken2" && !kraken2Result && results.summary_metrics?.total_reads && (
        <>
          <section className="panel">
            <CompositionOverview
              topTaxa={results.top_taxa}
              classificationOverview={results.classification_overview}
            />
            <div className="metrics-grid">
              <MetricCard label="Total reads" value={formatNumber(results.summary_metrics.total_reads)} detail="Parsed from Kraken2 report" tone="info" />
              <MetricCard label="Classified reads" value={formatNumber(results.summary_metrics.classified_reads)} detail={`${formatPercent(results.summary_metrics.classified_percent, 2)} classified`} tone="success" />
              <MetricCard label="Unclassified reads" value={formatNumber(results.summary_metrics.unclassified_reads)} detail="Reads left outside classified taxa" tone="warning" />
              <MetricCard label="Top taxon" value={results.summary_metrics.top_taxon_name || "\u2014"} detail={formatPercent(results.summary_metrics.top_taxon_percent, 2)} tone="accent" />
            </div>
          </section>
          <ActionBar artifacts={results.artifact_links} jobId={id} onDelete={handleDelete} analysisTools={tools} />
          <SampleComposition topTaxa={results.top_taxa} jobId={id} />
          <ResultTable
            items={tableQuery.data?.items || []}
            loading={tableQuery.isLoading}
            search={search} rank={rank} page={page} pageSize={25}
            total={tableQuery.data?.total || 0}
            totalReads={results.summary_metrics.total_reads}
            onSearchChange={(v) => { setSearch(v); setPage(1); }}
            onRankChange={(v) => { setRank(v); setPage(1); }}
            onPageChange={setPage}
            jobId={id}
          />
        </>
      )}

    </div>
  );
}
