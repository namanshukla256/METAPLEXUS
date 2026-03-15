import { Link } from "react-router-dom";

import { buildApiUrl } from "../lib/api";

export function ActionBar({ artifacts, jobId, onDelete }) {
  const reportArtifact = artifacts?.find((a) => a.artifact_type === "report");

  return (
    <div className="action-bar">
      {reportArtifact && (
        <a
          className="secondary-button"
          href={buildApiUrl(reportArtifact.download_path.replace("/api/v1", ""))}
          target="_blank"
          rel="noreferrer"
        >
          Download Report
        </a>
      )}
      {jobId && (
        <Link className="secondary-button" to={`/compare?job=${jobId}`}>
          Compare Sample
        </Link>
      )}
      {onDelete && (
        <button className="secondary-button danger-action" type="button" onClick={onDelete}>
          Delete Job
        </button>
      )}
    </div>
  );
}
