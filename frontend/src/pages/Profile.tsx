import { useState } from "react";
import type { FormEvent } from "react";
import { messageFromException } from "../api/errors";
import { useAuth } from "../auth/AuthContext";
import type { ProfileChanges } from "../auth/AuthContext";
import { ROLE_LABELS } from "../auth/roles";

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
    <section className="card narrow">
      <h1>Mon profil</h1>
      <dl className="profile-info">
        <dt>Adresse e-mail</dt>
        <dd>{user.email}</dd>
        <dt>Rôle</dt>
        <dd>{ROLE_LABELS[user.role]}</dd>
      </dl>
      <form onSubmit={onSubmit} noValidate>
        <label>
          Nom complet
          <input value={nom} onChange={(e) => setNom(e.target.value)} required />
        </label>
        <fieldset>
          <legend>Changer le mot de passe (facultatif)</legend>
          <label>
            Mot de passe actuel
            <input
              type="password"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
            />
          </label>
          <label>
            Nouveau mot de passe
            <input
              type="password"
              autoComplete="new-password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
            />
          </label>
        </fieldset>
        {error && (
          <p role="alert" className="form-error">
            {error}
          </p>
        )}
        {success && (
          <p role="status" className="form-success">
            {success}
          </p>
        )}
        <button type="submit" disabled={submitting}>
          {submitting ? "Enregistrement…" : "Enregistrer"}
        </button>
      </form>
    </section>
  );
}
