export default function PageHeading({ eyebrow = "ReliefMatch workspace", title, description, action }) {
  return (
    <header className="page-heading">
      <div>
        <span className="kicker">{eyebrow}</span>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      {action}
    </header>
  );
}
