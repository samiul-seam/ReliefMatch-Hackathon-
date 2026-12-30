export default function EmptyState({ icon = "＋", title, children }) {
  return (
    <section className="empty-panel">
      <div className="empty-symbol" aria-hidden="true">{icon}</div>
      <h2>{title}</h2>
      <p>{children}</p>
    </section>
  );
}
