import { useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { messageFromException } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import { ROLE_HOME } from "../auth/roles";
import { AuthShell } from "../components/AuthShell";
import { AuthField } from "../components/auth/AuthField";
import { ArrowRightIcon, LockIcon, LogInIcon, MailIcon, UserIcon } from "../components/icons";
import { Alert } from "../components/ui";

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
    <AuthShell
      title="Connexion"
      subtitle="Accédez à la carte et au suivi de la sécurité routière."
      icon={<UserIcon size={34} />}
      communityText="Retrouvez la carte du réseau, vos signalements et le suivi des interventions à Médenine."
      footer={
        <>
          Pas encore de compte ?{" "}
          <Link to="/register">
            Créer un compte <ArrowRightIcon size={16} />
          </Link>
        </>
      }
    >
      <form onSubmit={onSubmit} noValidate>
        <AuthField
          label="Adresse e-mail"
          type="email"
          icon={<MailIcon size={20} />}
          autoComplete="email"
          value={email}
          onChange={setEmail}
          required
        />
        <AuthField
          label="Mot de passe"
          type="password"
          icon={<LockIcon size={20} />}
          autoComplete="current-password"
          value={password}
          onChange={setPassword}
          required
        />
        {error && <Alert variant="error">{error}</Alert>}
        <button type="submit" className="abtn" disabled={submitting || !email || !password}>
          {submitting ? <span className="spinner" aria-hidden="true" /> : <LogInIcon size={22} />}
          <span>{submitting ? "Connexion…" : "Se connecter"}</span>
          {!submitting && <ArrowRightIcon size={22} />}
        </button>
      </form>
    </AuthShell>
  );
}
