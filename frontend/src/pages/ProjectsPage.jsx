import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { NewProjectModal } from "../components/NewProjectModal";
import { useDeleteProjectMutation, useProjectsQuery } from "../hooks/queries";
import { formatDateTime } from "../lib/format";

export function ProjectsPage() {
  const navigate = useNavigate();
  const projectsQuery = useProjectsQuery();
  const deleteMutation = useDeleteProjectMutation();
  const [modalOpen, setModalOpen] = useState(false);

  function handleDelete(project) {
    if (window.confirm(`Delete project "${project.name}" and ALL its jobs? This cannot be undone.`)) {
      deleteMutation.mutate(project.id);
    }
  }

  const projects = projectsQuery.data?.items || [];

  return (
    <div className="page-stack">
      <div className="panel-title-row">
        <div />
        <button className="primary-button" type="button" onClick={() => setModalOpen(true)}>
          New Project
        </button>
      </div>

      {projectsQuery.isLoading && <div className="panel-note">Loading projects...</div>}

      {!projectsQuery.isLoading && projects.length === 0 && (
        <section className="panel" style={{ textAlign: "center", padding: "48px 24px" }}>
          <div style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: 8 }}>No projects yet</div>
          <div className="panel-note">Create a project to organize your analysis runs.</div>
        </section>
      )}

      {projects.length > 0 && (
        <div className="project-grid">
          {projects.map((p) => (
            <div key={p.id} className="project-card">
              <div className="project-card-header">
                <div>
                  <div className="project-card-name">{p.name}</div>
                  <div className="project-card-handle">{p.handle}</div>
                </div>
                <div className="project-card-count">{p.job_count} job{p.job_count !== 1 ? "s" : ""}</div>
              </div>
              {p.description && <div className="project-card-desc">{p.description}</div>}
              <div className="project-card-footer">
                <span className="panel-note">{p.created_at ? formatDateTime(p.created_at) : ""}</span>
                <div className="button-row">
                  <button className="secondary-button" type="button" onClick={() => navigate(`/jobs?project=${p.id}`)}>
                    View Jobs
                  </button>
                  <button className="secondary-button danger-action" type="button" onClick={() => handleDelete(p)}>
                    Delete
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      <NewProjectModal open={modalOpen} onClose={() => setModalOpen(false)} />
    </div>
  );
}
