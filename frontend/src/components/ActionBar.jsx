import { Link } from "react-router-dom";

import { buildApiUrl, getApiBaseUrl } from "../lib/api";

export function ActionBar({ artifacts, jobId, onDelete, analysisTools }) {
  const tools = analysisTools || ["kraken2"];
  const krakenReport = artifacts?.find((a) => a.artifact_type === "report");
  const hasEsviritu = tools.includes("esviritu");

  return (
    <div className="action-bar">
      {krakenReport && (
        <a
          className="secondary-button"
          href={buildApiUrl(krakenReport.download_path.replace("/api/v1", ""))}
          target="_blank"
          rel="noreferrer"
        >
          Download Kraken2 Report
        </a>
      )}
      {hasEsviritu && jobId && (
        <a
          className="secondary-button"
          href={`${getApiBaseUrl()}/jobs/${jobId}/esviritu-download`}
          download
        >
          Download EsViritu Results (ZIP)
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
