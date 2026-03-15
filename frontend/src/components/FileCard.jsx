import { formatBytes, titleCase } from "../lib/format";

export function FileCard({ item }) {
  return (
    <div className={`file-card file-${item.state}`}>
      <div className="file-card-main">
        <div className="file-card-title">{item.name}</div>
        <div className="file-card-meta">
          <span>{formatBytes(item.size)}</span>
          <span>{item.extension || "invalid"}</span>
          <span>{item.role ? titleCase(item.role) : "role not inferred"}</span>
        </div>
      </div>
      <div className="file-card-message">{item.message || "Ready for upload."}</div>
    </div>
  );
}
