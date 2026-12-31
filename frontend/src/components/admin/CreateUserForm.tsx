import { useState } from "react";
import type { FormEvent } from "react";
import { messageFromError, messageFromException } from "../../api/errors";
import { api } from "../../api/generated-client";
import { Alert } from "../ui";

export const ROLES = { citoyen: "Citoyen", responsable: "Responsable", admin: "Administrateur" } as const;
export type RoleKey = keyof typeof ROLES;

export function CreateUserForm({ onCreated }: { onCreated: () => void }) {
  const [nom, setNom] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<RoleKey>("citoyen");
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setError(null);
    if (nom.trim().length < 2 || !email.includes("@") || password.length < 8) {
      return setError("Saisissez un nom, un e-mail valide et un mot de passe d'au moins 8 caractères.");
    }
    try {
      const { error } = await api.POST("/users", { body: { nom: nom.trim(), email: email.trim(), password, role } });
      if (error) return setError(messageFromError(error));
      setNom("");
      setEmail("");
      setPassword("");
      onCreated();
    } catch (exception) {
      setError(messageFromException(exception));
    }
  }

  return (
    <form className="users-panel users-form" onSubmit={onSubmit} noValidate>
      <h2>Nouveau compte</h2>
      {error && <Alert variant="error">{error}</Alert>}
      <input className="input" aria-label="Nom" placeholder="Nom complet" value={nom} onChange={(e) => setNom(e.target.value)} />
      <input className="input" aria-label="E-mail" placeholder="E-mail" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
      <input className="input" aria-label="Mot de passe" placeholder="Mot de passe (8 caractères min.)" type="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} />
      <select className="input" aria-label="Rôle" value={role} onChange={(e) => setRole(e.target.value as RoleKey)}>
        {Object.entries(ROLES).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
      </select>
      <button type="submit" className="btn btn-primary">Créer le compte</button>
    </form>
  );
}
