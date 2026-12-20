import { useState } from "react";
import type { FormEvent } from "react";
import { messageFromException } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import type { ProfileChanges } from "../auth/AuthContext";
import { ROLE_LABELS } from "../auth/roles";
import { PasswordField } from "../components/PasswordField";
import { Alert, Badge, initials } from "../components/ui";

export function Profile() {
  const { user, updateProfile } = useAuth();

  const [nom, setNom] = useState(user?.nom ?? "");
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  if (!user) return null; // ProtectedRoute guarantees a user; this keeps TypeScript happy.

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setSuccess(null);

    // Send only what changed: the API rejects unknown or empty fields.
    const changes: ProfileChanges = {};
    if (nom.trim() !== user!.nom) changes.nom = nom.trim();
    if (newPassword) {
      if (!currentPassword) return setError("Saisissez votre mot de passe actuel.");
      if (newPassword.length < 8) {
        return setError("Le nouveau mot de passe doit contenir au moins 8 caractères.");
      }
      changes.current_password = currentPassword;
      changes.new_password = newPassword;
    }
    if (Object.keys(changes).length === 0) return setError("Aucune modification à enregistrer.");

    setSubmitting(true);
    try {
      await updateProfile(changes);
      setCurrentPassword("");
      setNewPassword("");
      setSuccess("Profil mis à jour.");
    } catch (exception) {
      setError(messageFromException(exception));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="profile-page">
      <header className="profile-head">
        <span className="avatar avatar-lg" aria-hidden="true">
          {initials(user.nom)}
        </span>
        <div>
          <h1>{user.nom}</h1>
          <p className="muted">{user.email}</p>
        </div>
        <Badge tone="accent">{ROLE_LABELS[user.role]}</Badge>
      </header>

      <form onSubmit={onSubmit} noValidate className="panel">
        <h2>Informations personnelles</h2>
        <div className="field">
          <label htmlFor="profile-nom">Nom complet</label>
          <input id="profile-nom" className="input" value={nom} onChange={(e) => setNom(e.target.value)} required />
        </div>
        <div className="field">
          <label htmlFor="profile-email">Adresse e-mail</label>
          <input id="profile-email" className="input" value={user.email} disabled />
          <p className="field-hint">L'adresse e-mail ne peut pas être modifiée ici.</p>
        </div>

        <h2>Mot de passe</h2>
        <p className="field-hint">Laissez ces champs vides pour garder votre mot de passe actuel.</p>
        <PasswordField
          label="Mot de passe actuel"
          autoComplete="current-password"
          value={currentPassword}
          onChange={setCurrentPassword}
        />
        <PasswordField
          label="Nouveau mot de passe"
          autoComplete="new-password"
          value={newPassword}
          onChange={setNewPassword}
          hint="8 caractères minimum."
        />

        {error && <Alert variant="error">{error}</Alert>}
        {success && <Alert variant="success">{success}</Alert>}
        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting && <span className="spinner" aria-hidden="true" />}
          {submitting ? "Enregistrement…" : "Enregistrer les modifications"}
        </button>
      </form>
    </div>
  );
}
