import { Link } from "react-router-dom";

import { formatDateTime, formatPercent } from "../lib/format";
import { StatusBadge } from "./StatusBadge";

function actionCell(job, onCancel, onRetry, onDelete) {
  const canDelete = job.status !== "running" && job.status !== "parsing";
  return (
    <div className="table-actions-row">
      {job.status === "complete" && (
        <Link className="table-action" to={`/jobs/${job.id}`}>
          View
        </Link>
      )}
      {(job.status === "failed" || job.status === "canceled") && (
        <button className="table-action" type="button" onClick={() => onRetry?.(job.id)}>
          Retry
        </button>
      )}
      {(job.status === "queued" || job.status === "running" || job.status === "parsing" || job.status === "pending") && (
        <button className="table-action subtle" type="button" onClick={() => onCancel?.(job.id)}>
          Cancel
        </button>
      )}
      {canDelete && (
        <button
          className="table-action danger-action"
          type="button"
          onClick={() => {
            if (window.confirm(`Delete "${job.sample_name}"? This cannot be undone.`)) {
              onDelete?.(job.id);
            }
          }}
        >
          Delete
        </button>
      )}
    </div>
  );
}

export function JobsTable({ jobs, onCancel, onRetry, onDelete, compact = false }) {
  return (
    <div className="table-shell">
      <table className="data-table">
        <thead>
          <tr>
            <th>Sample</th>
            <th>Type</th>
            <th>Database</th>
            <th>Created</th>
            <th>Classified</th>
            <th>Status</th>
            {!compact ? <th aria-label="Actions" /> : null}
          </tr>
        </thead>
        <tbody>
          {jobs.map((job) => (
            <tr key={job.id}>
              <td>
                <Link className="table-link" to={`/jobs/${job.id}`}>
                  {job.sample_name}
                </Link>
                <div className="table-muted">{job.host_label}</div>
              </td>
              <td>{job.sample_type}</td>
              <td className="mono">{job.database_key}</td>
              <td className="mono">{formatDateTime(job.created_at)}</td>
              <td className="mono">{formatPercent(job.classified_percent)}</td>
              <td>
                <StatusBadge status={job.status} />
              </td>
              {!compact ? <td>{actionCell(job, onCancel, onRetry, onDelete)}</td> : null}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
