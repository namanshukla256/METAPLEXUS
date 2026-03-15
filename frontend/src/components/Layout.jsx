import { NavLink, Outlet, useLocation } from "react-router-dom";

import { useDashboardQuery, useHealthQuery } from "../hooks/queries";
import { ChatFAB } from "./ChatFAB";

const routeMeta = {
  "/": {
    title: "Dashboard",
    subtitle: "Workspace health and recent classifications",
  },
  "/upload": {
    title: "Upload / Import",
    subtitle: "Submit local FASTQ files for Kraken2 analysis",
  },
  "/jobs": {
    title: "Samples / Jobs",
    subtitle: "Track every local run from queue to results",
  },
  "/compare": {
    title: "Compare Samples",
    subtitle: "Side-by-side comparison of completed analysis jobs",
  },
};

function topbarMeta(pathname) {
  if (pathname.startsWith("/jobs/")) {
    return {
      title: "Analysis Results",
      subtitle: "Summary metrics, taxonomy flow, and raw tables",
    };
  }
  return routeMeta[pathname] || routeMeta["/"];
}

export function Layout() {
  const location = useLocation();
  const { data: dashboard } = useDashboardQuery();
  const { data: health } = useHealthQuery();
  const meta = topbarMeta(location.pathname);
  const jobsBadge = dashboard?.summary.running_jobs || dashboard?.summary.queued_jobs || 0;
  return (
    <>
      <div className="app-shell">
        <aside className="sidebar">
          <div className="brand-block">
            <div className="brand-wordmark">
              Meta<span>Plexus</span>
            </div>
            <div className="brand-tagline">Metagenomic Analysis Workspace</div>
          </div>
          <nav className="sidebar-nav">
            <div className="nav-label">Workspace</div>
            <NavLink className="nav-item" end to="/">
              <span>Dashboard</span>
            </NavLink>
            <NavLink className="nav-item" to="/upload">
              <span>Upload / Import</span>
            </NavLink>
            <NavLink className="nav-item" to="/jobs">
              <span>Samples / Jobs</span>
              {jobsBadge > 0 ? <span className="nav-badge">{jobsBadge}</span> : null}
            </NavLink>
            <NavLink className="nav-item" to="/compare">
              <span>Compare Samples</span>
            </NavLink>
          </nav>
          <div className="sidebar-footer">
            <div className="workspace-chip">
              <div className="workspace-chip-label">Runner</div>
              <div className="workspace-chip-value">{health?.runner_mode || "mock"}</div>
            </div>
          </div>
        </aside>
        <div className="main-panel">
          <header className="topbar">
            <div>
              <div className="topbar-title">{meta.title}</div>
              <div className="topbar-subtitle">{meta.subtitle}</div>
            </div>
            <div className="topbar-meta">
              <span className="utility-pill">API {health?.status || "..."}</span>
              <span className="utility-pill">DB {health?.database_ok ? "ready" : "checking"}</span>
            </div>
          </header>
          <main className="page">
            <Outlet />
          </main>
        </div>
      </div>
      <ChatFAB />
    </>
  );
}
