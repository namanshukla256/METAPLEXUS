import { formatRelativeStatus } from "../lib/format";

const STATUS_MAP = {
  pending: "neutral",
  queued: "queued",
  running: "running",
  parsing: "running",
  complete: "success",
  failed: "danger",
  canceled: "warning",
};

export function StatusBadge({ status }) {
  const tone = STATUS_MAP[status] || "neutral";
  return (
    <span className={`status-badge status-${tone}`}>
      <span className="status-dot" />
      {formatRelativeStatus(status)}
    </span>
  );
}
