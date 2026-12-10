import { Link, Outlet } from "react-router-dom";

/**
 * Page frame: header with the scope banner, then the current page.
 * CR-10: the banner must stay visible on every page.
 */
export function Layout() {
  return (
    <div className="app">
      <header className="app-header">
        <Link to="/" className="app-title">
          Smart Road Safety — Médenine
        </Link>
        <p className="scope-banner" role="note">
          Cette plateforme couvre le volet infrastructure du Système Sûr.
        </p>
      </header>
      <main className="app-main">
        <Outlet />
      </main>
    </div>
  );
}
