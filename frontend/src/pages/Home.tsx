import { useAuth } from "../auth/AuthContext";
import { ROLE_LABELS } from "../auth/roles";

/** Home page: placeholder until the map arrives (step 2). */
export function Home() {
  const { user } = useAuth();
  return (
    <section className="card">
      <h1>Accueil</h1>
      {user ? (
        <p>
          Connecté en tant que <strong>{user.nom}</strong> ({ROLE_LABELS[user.role]}).
        </p>
      ) : (
        <p>Connectez-vous pour accéder à la plateforme.</p>
      )}
      <p>La carte des segments sera ajoutée à l'étape suivante.</p>
    </section>
  );
}
