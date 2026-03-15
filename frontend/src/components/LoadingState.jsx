export function LoadingState({ label = "Loading…" }) {
  return (
    <section className="loading-state">
      <div className="loading-grid">
        <div className="loading-block large" />
        <div className="loading-block" />
        <div className="loading-block" />
        <div className="loading-block" />
      </div>
      <div className="panel-note">{label}</div>
    </section>
  );
}
