import { useEffect, useRef, useState } from "react";
import { api } from "../../api/generated-client";
import type { AlertItem } from "../../api/types";
import { useAuth } from "../../auth/AuthContext";
import { BellIcon } from "../icons";

/** Bell with the number of segment alerts raised by validated reports (staff only). */
export function AlertsBell() {
  const { hasRole } = useAuth();
  const staff = hasRole("admin", "responsable");
  const [items, setItems] = useState<AlertItem[]>([]);
  const [total, setTotal] = useState(0);
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!staff) return;
    let active = true;
    api
      .GET("/alerts", { params: { query: { limit: 5 } } })
      .then(({ data }) => {
        if (!active || !data) return;
        setItems(data.items as AlertItem[]);
        setTotal(data.total);
      })
      .catch(() => {
        // No badge when the alerts cannot be read.
      });
    return () => {
      active = false;
    };
  }, [staff]);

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

  if (!staff) return null;

  return (
    <div className="bell" ref={box}>
      <button
        type="button"
        className="bell-button"
        onClick={() => setOpen((value) => !value)}
        aria-expanded={open}
        aria-label={total > 0 ? `Alertes : ${total}` : "Alertes"}
      >
        <BellIcon size={22} />
        {total > 0 && <span className="bell-badge">{total > 9 ? "9+" : total}</span>}
      </button>
      {open && (
        <div className="bell-popover" role="dialog" aria-label="Alertes de segments">
          <strong>Alertes de segments</strong>
          {items.length === 0 ? (
            <p className="muted">Aucune alerte pour le moment.</p>
          ) : (
            <ul>
              {items.map((item) => (
                <li key={item.id}>
                  <span>
                    {item.route}, segment {item.segment_code}
                  </span>
                  <small>{item.categorie.replace(/_/g, " ")}</small>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
}
