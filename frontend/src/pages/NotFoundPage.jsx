import { Link } from "react-router-dom";

export default function NotFoundPage() {
  return <main className="not-found"><strong>404</strong><h1>Page not found</h1><p>That ReliefMatch page does not exist.</p><Link className="button button-primary" to="/">Go home</Link></main>;
}
