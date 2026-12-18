import { useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { messageFromException } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import { ROLE_HOME } from "../auth/roles";

export function Register() {
  const { user, register } = useAuth();
  const navigate = useNavigate();

  const [nom, setNom] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (user) return <Navigate to={ROLE_HOME[user.role]} replace />;

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (nom.trim().length < 2) return setError("Le nom doit contenir au moins 2 caractères.");
    if (password.length < 8) {
      return setError("Le mot de passe doit contenir au moins 8 caractères.");
    }
    if (password !== confirm) return setError("Les deux mots de passe ne correspondent pas.");

    setSubmitting(true);
    try {
      // The account is always a citizen; the API logs us in right after.
      const created = await register(nom.trim(), email.trim(), password);
      navigate(ROLE_HOME[created.role], { replace: true });
    } catch (exception) {
      setError(messageFromException(exception));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="card narrow">
      <h1>Créer un compte</h1>
      <form onSubmit={onSubmit} noValidate>
        <label>
          Nom complet
          <input value={nom} onChange={(e) => setNom(e.target.value)} autoComplete="name" required />
        </label>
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
          Mot de passe (8 caractères minimum)
          <input
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </label>
        <label>
          Confirmer le mot de passe
          <input
            type="password"
            autoComplete="new-password"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
            required
          />
        </label>
        {error && (
          <p role="alert" className="form-error">
            {error}
          </p>
        )}
        <button type="submit" disabled={submitting || !nom || !email || !password || !confirm}>
          {submitting ? "Création…" : "Créer mon compte"}
        </button>
      </form>
      <p>
        Déjà inscrit ? <Link to="/login">Se connecter</Link>
      </p>
    </section>
  );
}
