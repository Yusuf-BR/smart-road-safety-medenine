import { useState } from "react";
import type { FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { messageFromException } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import { ROLE_HOME } from "../auth/roles";
import { AuthShell } from "../components/AuthShell";
import { AuthField } from "../components/auth/AuthField";
import { ArrowRightIcon, LockIcon, MailIcon, UserIcon, UserPlusIcon } from "../components/icons";
import { Alert } from "../components/ui";

const STRENGTH_LABELS = ["", "Faible", "Moyenne", "Bonne"];

/** 0 = empty, 1 = weak (under 8 characters), 2 = medium, 3 = good. */
function passwordStrength(password: string): number {
  if (password.length === 0) return 0;
  if (password.length < 8) return 1;
  let score = 2;
  if (/[a-z]/.test(password) && /[A-Z]/.test(password)) score += 1;
  if (/\d/.test(password) && /[^A-Za-z0-9]/.test(password)) score += 1;
  else if (password.length >= 12) score += 1;
  return score >= 3 ? 3 : 2;
}

export function Register() {
  const { user, register } = useAuth();
  const navigate = useNavigate();

  const [nom, setNom] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [accepted, setAccepted] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (user) return <Navigate to={ROLE_HOME[user.role]} replace />;

  const strength = passwordStrength(password);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (nom.trim().length < 2) return setError("Le nom doit contenir au moins 2 caractères.");
    if (password.length < 8) {
      return setError("Le mot de passe doit contenir au moins 8 caractères.");
    }
    if (password !== confirm) return setError("Les deux mots de passe ne correspondent pas.");
    if (!accepted) {
      return setError("Acceptez les conditions d'utilisation et la politique de confidentialité pour continuer.");
    }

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
    <AuthShell
      title="Créer un compte"
      subtitle="Inscrivez-vous pour accéder aux services de la plateforme."
      icon={<UserPlusIcon size={34} />}
      communityText="Rejoignez notre communauté et contribuez à améliorer la sécurité routière à Médenine."
      footer={
        <>
          Vous avez déjà un compte ?{" "}
          <Link to="/login">
            Se connecter <ArrowRightIcon size={16} />
          </Link>
        </>
      }
    >
      <form onSubmit={onSubmit} noValidate>
        <AuthField
          label="Nom et prénom"
          icon={<UserIcon size={20} />}
          autoComplete="name"
          value={nom}
          onChange={setNom}
          required
        />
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
          autoComplete="new-password"
          value={password}
          onChange={setPassword}
          required
        />
        {strength > 0 && (
          <div className="astrength" data-level={strength} aria-live="polite">
            <span>Force du mot de passe :</span>
            <span className="astrength-bars" aria-hidden="true">
              <i />
              <i />
              <i />
            </span>
            <strong>{STRENGTH_LABELS[strength]}</strong>
          </div>
        )}
        <AuthField
          label="Confirmer le mot de passe"
          type="password"
          icon={<LockIcon size={20} />}
          autoComplete="new-password"
          value={confirm}
          onChange={setConfirm}
          required
        />

        <label className="aterms">
          <input type="checkbox" checked={accepted} onChange={(e) => setAccepted(e.target.checked)} />
          <span>
            J'accepte les{" "}
            <Link to="/conditions" target="_blank" rel="noopener">
              Conditions d'utilisation
            </Link>{" "}
            et la{" "}
            <Link to="/confidentialite" target="_blank" rel="noopener">
              Politique de confidentialité
            </Link>
            .
          </span>
        </label>

        {error && <Alert variant="error">{error}</Alert>}
        <button
          type="submit"
          className="abtn"
          disabled={submitting || !nom || !email || !password || !confirm}
        >
          {submitting ? <span className="spinner" aria-hidden="true" /> : <UserPlusIcon size={22} />}
          <span>{submitting ? "Création…" : "Créer mon compte"}</span>
          {!submitting && <ArrowRightIcon size={22} />}
        </button>
      </form>
    </AuthShell>
  );
}
