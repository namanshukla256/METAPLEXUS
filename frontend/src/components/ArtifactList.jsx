import { buildApiUrl } from "../lib/api";
import { formatBytes } from "../lib/format";

export function ArtifactList({ artifacts }) {
  if (!artifacts?.length) {
    return <div className="panel-note">No artifacts have been published yet.</div>;
  }
  return (
    <div className="artifact-list">
      {artifacts.map((artifact) => (
        <a
          key={artifact.id}
          className="artifact-item"
          href={buildApiUrl(artifact.download_path.replace("/api/v1", ""))}
          target="_blank"
          rel="noreferrer"
        >
          <div>
            <div className="artifact-title">{artifact.label}</div>
            <div className="artifact-meta">
              {artifact.artifact_type} · {formatBytes(artifact.size_bytes)}
            </div>
          </div>
          <span className="artifact-arrow">↗</span>
        </a>
      ))}
    </div>
  );
}
