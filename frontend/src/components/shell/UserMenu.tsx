import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../../auth/AuthContext";
import { ROLE_LABELS } from "../../auth/roles";
import { ChevronDownIcon, LogOutIcon, UserIcon } from "../icons";
import { initials } from "../ui";

/** Name, role and sign-out of the person who is logged in. */
export function UserMenu() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const close = (event: MouseEvent | KeyboardEvent) => {
      if (event instanceof KeyboardEvent) {
        if (event.key === "Escape") setOpen(false);
      } else if (box.current && !box.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", close);
    return () => {
      document.removeEventListener("mousedown", close);
      document.removeEventListener("keydown", close);
    };
  }, [open]);

  if (!user) return null;
  return (
    <div className="user-menu" ref={box}>
      <button type="button" className="user-menu-button" onClick={() => setOpen((v) => !v)} aria-expanded={open}>
        <span className="avatar" aria-hidden="true">
          {initials(user.nom)}
        </span>
        <span className="user-menu-name">{user.nom}</span>
        <ChevronDownIcon size={16} />
      </button>
      {open && (
        <div className="user-menu-popover">
          <p>
            {user.email}
            <small>{ROLE_LABELS[user.role]}</small>
          </p>
          <Link to="/profile" onClick={() => setOpen(false)}>
            <UserIcon size={16} /> Mon profil
          </Link>
          <button type="button" onClick={logout}>
            <LogOutIcon size={16} /> Se déconnecter
          </button>
        </div>
      )}
    </div>
  );
}
