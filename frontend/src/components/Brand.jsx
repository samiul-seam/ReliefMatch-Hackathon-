import { Link } from "react-router-dom";

export default function Brand({ to = "/" }) {
  return (
    <Link className="brand" to={to} aria-label="ReliefMatch home">
      <span className="brand-mark" aria-hidden="true">R</span>
      <span>ReliefMatch</span>
    </Link>
  );
}
