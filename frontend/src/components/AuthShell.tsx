import type { ReactNode } from "react";
import "../styles/auth.css";
import { ShieldLockIcon, UsersIcon } from "./icons";
import { ShieldMark } from "./brand";

interface AuthShellProps {
  title: string;
  subtitle: string;
  /** Icon shown in the round badge beside the title. */
  icon: ReactNode;
  /** Text of the glass card at the bottom of the photo. */
  communityText: string;
  children: ReactNode;
  /** Line under the form, usually a link to the other page. */
  footer: ReactNode;
}

/** Sign-in and sign-up frame: street photo on the left, glass card on the right. */
export function AuthShell({ title, subtitle, icon, communityText, children, footer }: AuthShellProps) {
  return (
    <div className="auth2">
      <section className="auth2-hero">
        <div className="auth2-org">
          <ShieldMark size={72} />
          <span className="auth2-sep" aria-hidden="true" />
          <div className="auth2-org-text">
            <p lang="ar" dir="rtl" className="auth2-ar">
              المرصد الوطني لسلامة المرور
            </p>
            <p className="auth2-fr">
              Observatoire National
              <br />
              de la Sécurité Routière
            </p>
          </div>
        </div>

        <p className="auth2-headline">
          Ensemble, rendons
          <br />
          nos routes <span>plus sûres.</span>
        </p>
        <svg className="auth2-swoosh" viewBox="0 0 400 30" aria-hidden="true" focusable="false">
          <defs>
            <linearGradient id="swoosh" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0" stopColor="#6ad4f4" stopOpacity="0" />
              <stop offset="0.35" stopColor="#6ad4f4" />
              <stop offset="1" stopColor="#6ad4f4" stopOpacity="0" />
            </linearGradient>
          </defs>
          <path d="M2 24C90 4 250 2 398 16" stroke="url(#swoosh)" strokeWidth="3" fill="none" strokeLinecap="round" />
        </svg>

        <div className="auth2-community">
          <UsersIcon size={40} />
          <span className="auth2-sep" aria-hidden="true" />
          <p>{communityText}</p>
        </div>
      </section>

      <section className="auth2-panel">
        <div className="auth2-card">
          <header className="auth2-card-head">
            <span className="auth2-badge" aria-hidden="true">
              {icon}
            </span>
            <div>
              <h1>{title}</h1>
              <p>{subtitle}</p>
            </div>
          </header>
          {children}
          <p className="auth2-switch">{footer}</p>
          <p className="auth2-protect">
            <ShieldLockIcon size={22} />
            <span>Vos informations personnelles sont protégées.</span>
          </p>
        </div>
      </section>
    </div>
  );
}
