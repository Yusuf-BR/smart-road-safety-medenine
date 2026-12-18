import { useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { messageFromException } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import { ROLE_HOME } from "../auth/roles";

export function Login() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const from = (location.state as { from?: string } | null)?.from;

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  // Already logged in: go straight to the landing page of the role.
  if (user) return <Navigate to={from ?? ROLE_HOME[user.role]} replace />;

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const current = await login(email.trim(), password);
      navigate(from ?? ROLE_HOME[current.role], { replace: true });
    } catch (exception) {
      setError(messageFromException(exception));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="card narrow">
      <h1>Connexion</h1>
      <form onSubmit={onSubmit} noValidate>
        <label>
          Adresse e-mail
          <input
            type="email"
            autoComplete="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </label>
        <label>
          Mot de passe
          <input
            type="password"
            autoComplete="current-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        {error && (
          <p role="alert" className="form-error">
            {error}
          </p>
        )}
        <button type="submit" disabled={submitting || !email || !password}>
          {submitting ? "Connexion…" : "Se connecter"}
        </button>
      </form>
      <p>
        Pas encore de compte ? <Link to="/register">Créer un compte citoyen</Link>
      </p>
    </section>
  );
}
