export function EmptyState({ title, description, action }) {
  return (
    <section className="empty-state">
      <div className="empty-mark">∅</div>
      <h2>{title}</h2>
      <p>{description}</p>
      {action}
    </section>
  );
}
