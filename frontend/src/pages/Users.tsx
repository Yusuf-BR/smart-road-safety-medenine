import { useCallback, useEffect, useState } from "react";
import { messageFromError, messageFromException } from "../api/errors";
import { api } from "../api/generated-client";
import type { components } from "../api/generated";
import { useAuth } from "../auth/AuthContext";
import { CreateUserForm, ROLES } from "../components/admin/CreateUserForm";
import type { RoleKey } from "../components/admin/CreateUserForm";
import { Alert, Spinner } from "../components/ui";
import "../styles/users.css";

type User = components["schemas"]["UserPublic"];

export function Users() {
  const { user: me } = useAuth();
  const [items, setItems] = useState<User[] | null>(null);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [resetId, setResetId] = useState<number | null>(null);
  const [newPassword, setNewPassword] = useState("");

  const load = useCallback(async () => {
    try {
      const { data, error } = await api.GET("/users", { params: { query: { limit: 100 } } });
      if (data) {
        setItems(data.items);
        setTotal(data.total);
      } else {
        setItems([]);
        setError(messageFromError(error));
      }
    } catch (exception) {
      setItems([]);
      setError(messageFromException(exception));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function run(action: () => Promise<{ error?: unknown }>, done: string) {
    setError(null);
    setSuccess(null);
    try {
      const { error } = await action();
      if (error) setError(messageFromError(error as Parameters<typeof messageFromError>[0]));
      else setSuccess(done);
      await load();
    } catch (exception) {
      setError(messageFromException(exception));
    }
  }

  const update = (id: number, body: { role?: RoleKey; actif?: boolean }) =>
    run(() => api.PATCH("/users/{user_id}", { params: { path: { user_id: id } }, body }), "Compte mis à jour.");

  async function reset(id: number) {
    if (newPassword.length < 8) return setError("Le mot de passe doit contenir au moins 8 caractères.");
    await run(
      () => api.POST("/users/{user_id}/reset-password", { params: { path: { user_id: id } }, body: { new_password: newPassword } }),
      "Mot de passe réinitialisé.",
    );
    setResetId(null);
    setNewPassword("");
  }

  return (
    <div className="users-page">
      <h1>Utilisateurs ({total})</h1>
      {error && <Alert variant="error">{error}</Alert>}
      {success && <Alert variant="success">{success}</Alert>}
      <CreateUserForm onCreated={() => { setError(null); setSuccess("Compte créé."); void load(); }} />
      <section className="users-panel">
        {!items ? (
          <Spinner />
        ) : (
          <div className="table-scroll">
            <table className="table">
              <thead><tr><th>Nom</th><th>E-mail</th><th>Rôle</th><th>État</th><th>Actions</th></tr></thead>
              <tbody>
                {items.map((u) => (
                  <tr key={u.id}>
                    <td>{u.nom}</td>
                    <td>{u.email}</td>
                    <td>
                      <select className="input" aria-label={`Rôle de ${u.nom}`} value={u.role} disabled={u.id === me?.id}
                        onChange={(e) => window.confirm(`Changer le rôle de ${u.nom} ?`) && update(u.id, { role: e.target.value as RoleKey })}>
                        {Object.entries(ROLES).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
                      </select>
                    </td>
                    <td><span className="users-state" data-active={u.actif}>{u.actif ? "Actif" : "Désactivé"}</span></td>
                    <td className="users-actions">
                      {u.id !== me?.id && (
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => update(u.id, { actif: !u.actif })}>
                          {u.actif ? "Désactiver" : "Activer"}
                        </button>
                      )}
                      {resetId === u.id ? (
                        <>
                          <input className="input" type="password" autoComplete="new-password" aria-label="Nouveau mot de passe" placeholder="Nouveau mot de passe" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
                          <button type="button" className="btn btn-primary btn-sm" onClick={() => reset(u.id)}>Enregistrer</button>
                        </>
                      ) : (
                        <button type="button" className="btn btn-secondary btn-sm" onClick={() => { setResetId(u.id); setNewPassword(""); }}>Mot de passe</button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
