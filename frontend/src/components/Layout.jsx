import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";

import { useDashboardQuery, useHealthQuery } from "../hooks/queries";
import { useAuth } from "../lib/auth";
import { queryClient } from "../App";
import { ChatFAB } from "./ChatFAB";

const routeMeta = {
  "/": {
    title: "Dashboard",
    subtitle: "Workspace health and recent classifications",
  },
  "/projects": {
    title: "Projects",
    subtitle: "Organize and manage analysis projects",
  },
  "/upload": {
    title: "Upload / Import",
    subtitle: "Submit local FASTQ files for analysis",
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

function getInitialTheme() {
  const stored = localStorage.getItem("s2a-bio-theme");
  if (stored === "light" || stored === "dark") return stored;
  return window.matchMedia?.("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

function SidebarUser() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  function handleLogout() {
    logout();
    queryClient.clear();
    navigate("/login", { replace: true });
  }
  if (!user) return null;
  return (
    <div className="sidebar-user">
      <div className="sidebar-user-name">{user.name}</div>
      <div className="sidebar-user-org">{user.organization}</div>
      <button className="secondary-button full-width" type="button" onClick={handleLogout}>
        Sign Out
      </button>
    </div>
  );
}

export function Layout() {
  const location = useLocation();
  const { data: dashboard } = useDashboardQuery();
  const { data: health } = useHealthQuery();
  const meta = topbarMeta(location.pathname);
  const jobsBadge = dashboard?.summary.running_jobs || dashboard?.summary.queued_jobs || 0;
  const [theme, setTheme] = useState(getInitialTheme);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("s2a-bio-theme", theme);
  }, [theme]);

  function toggleTheme() {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  }

  return (
    <>
      <div className="app-shell">
        <aside className="sidebar">
          <div className="brand-block">
            <div className="brand-wordmark">
              S2A<span>-bio</span>
            </div>
            <div className="brand-tagline">Sequence to Analysis for Biology</div>
          </div>
          <nav className="sidebar-nav">
            <div className="nav-label">Workspace</div>
            <NavLink className="nav-item" end to="/">
              <span>Dashboard</span>
            </NavLink>
            <NavLink className="nav-item" to="/projects">
              <span>Projects</span>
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
          <SidebarUser />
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
              <button
                className="theme-toggle"
                type="button"
                onClick={toggleTheme}
                title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
                aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
              >
                {theme === "dark" ? "\u2600" : "\u263E"}
              </button>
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
