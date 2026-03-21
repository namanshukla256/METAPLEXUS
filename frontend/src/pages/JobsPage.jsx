import { useCallback, useDeferredValue, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { EmptyState } from "../components/EmptyState";
import { JobsTable } from "../components/JobsTable";
import { LoadingState } from "../components/LoadingState";
import { ACTIVE_JOB_STATUSES, useCancelJobMutation, useDeleteJobMutation, useJobsQuery, useProjectsQuery, useRetryJobMutation } from "../hooks/queries";

const filterOptions = ["all", "pending", "queued", "running", "parsing", "complete", "failed", "canceled"];

export function JobsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [projectFilter, setProjectFilter] = useState(searchParams.get("project") || "");
  const projectsQuery = useProjectsQuery();
  const deferredSearch = useDeferredValue(search);
  const jobsQuery = useJobsQuery({
    refetchInterval: (query) =>
      query.state.data?.items?.some((job) => ACTIVE_JOB_STATUSES.has(job.status)) ? 3000 : false,
  });
  const cancelMutation = useCancelJobMutation();
  const retryMutation = useRetryJobMutation();
  const deleteMutation = useDeleteJobMutation();
  const [cancelingIds, setCancelingIds] = useState(new Set());

  const handleCancel = useCallback((jobId) => {
    setCancelingIds((prev) => new Set(prev).add(jobId));
    cancelMutation.mutate(jobId);
  }, [cancelMutation]);

  if (jobsQuery.isLoading) {
    return <LoadingState label="Loading jobs…" />;
  }

  if (jobsQuery.isError) {
    return (
      <EmptyState
        title="Jobs view unavailable"
        description={jobsQuery.error.message}
        action={
          <button className="primary-button" type="button" onClick={() => jobsQuery.refetch()}>
            Retry
          </button>
        }
      />
    );
  }

  const jobs = jobsQuery.data.items.filter((job) => {
    const matchesStatus = statusFilter === "all" ? true : job.status === statusFilter;
    const haystack = `${job.sample_name} ${job.sample_type} ${job.host_label} ${job.database_key} ${job.status} ${job.project_name || ""}`.toLowerCase();
    const matchesSearch = deferredSearch ? haystack.includes(deferredSearch.toLowerCase()) : true;
    const matchesProject = projectFilter ? String(job.project_id) === projectFilter : true;
    return matchesStatus && matchesSearch && matchesProject;
  });

  if (!jobsQuery.data.items.length) {
    return (
      <EmptyState
        title="No jobs yet"
        description="Start with a local FASTQ upload, then return here to monitor queueing, parsing, and artifact publication."
        action={
          <Link className="primary-button" to="/upload">
            New submission
          </Link>
        }
      />
    );
  }

  return (
    <div className="page-stack">
      <section className="filters-panel">
        <div className="filters-row">
          <input
            className="text-input"
            type="search"
            value={search}
            placeholder="Search sample name, database, host, or status"
            onChange={(event) => setSearch(event.target.value)}
          />
          <Link className="primary-button" to="/upload">
            New submission
          </Link>
        </div>
        <div className="chip-row">
          {filterOptions.map((option) => (
            <button
              key={option}
              className={`filter-chip ${statusFilter === option ? "active" : ""}`}
              type="button"
              onClick={() => setStatusFilter(option)}
            >
              {option === "all" ? "All" : option}
            </button>
          ))}
          {(projectsQuery.data?.items?.length > 0) && (
            <select
              className="select-input"
              value={projectFilter}
              onChange={(e) => setProjectFilter(e.target.value)}
              style={{ marginLeft: "auto", maxWidth: 200 }}
            >
              <option value="">All projects</option>
              {projectsQuery.data.items.map((p) => (
                <option key={p.id} value={String(p.id)}>{p.name}</option>
              ))}
            </select>
          )}
        </div>
      </section>

      {!jobs.length ? (
        <EmptyState
          title="No jobs match the current filters"
          description="Clear the search or choose a different status chip to see more submissions."
        />
      ) : (
        <JobsTable
          jobs={jobs}
          onCancel={handleCancel}
          onRetry={(jobId) => retryMutation.mutate(jobId)}
          onDelete={(jobId) => deleteMutation.mutate(jobId)}
          cancelingIds={cancelingIds}
        />
      )}
    </div>
  );
}
