import { useEffect, useState } from "react";
import { ArrowRight, Clock3, MoreHorizontal, Plus, Search, Sparkles, Trash2 } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { AppSidebar } from "../components/AppSidebar";
import { PromptLibrary } from "../components/PromptLibrary";
import { api, getErrorMessage } from "../lib/api";

export default function DashboardPage() {
  const navigate = useNavigate();
  const [projects, setProjects] = useState([]);
  const [prompt, setPrompt] = useState("");
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(false);
  const load = async () => { try { setProjects((await api.get("/projects")).data); } catch (e) { toast.error(getErrorMessage(e)); } };
  useEffect(() => { load(); }, []);
  const startBuild = async (selectedPrompt = prompt) => {
    if (!selectedPrompt.trim()) return;
    setBusy(true);
    try {
      const { data } = await api.post("/projects", { prompt: selectedPrompt, project_type: "fullstack" });
      navigate(`/builder/${data.project_id}`, { state: { autoGenerate: true, prompt: selectedPrompt } });
    } catch (e) { toast.error(getErrorMessage(e)); setBusy(false); }
  };
  const remove = async (event, id) => {
    event.stopPropagation();
    if (!window.confirm("Delete this project permanently?")) return;
    await api.delete(`/projects/${id}`); setProjects(projects.filter((item) => item.project_id !== id)); toast.success("Project deleted");
  };
  const filtered = projects.filter((item) => `${item.name} ${item.description}`.toLowerCase().includes(search.toLowerCase()));
  return (
    <div className="dashboard-shell" data-testid="dashboard-page">
      <AppSidebar onNew={() => document.getElementById("dashboard-prompt")?.focus()} />
      <main className="dashboard-main">
        <header className="dashboard-header" data-testid="dashboard-header">
          <div><p className="eyebrow" data-testid="dashboard-eyebrow">COMMAND CENTER</p><h1 data-testid="dashboard-heading">What will you build?</h1></div>
          <div className="header-meta" data-testid="dashboard-project-count"><span>{projects.length}</span> projects</div>
        </header>
        <section className="build-composer" data-testid="dashboard-build-composer">
          <Sparkles size={20} />
          <textarea id="dashboard-prompt" value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder="Describe a product, website, dashboard, store, portfolio…" rows={2} data-testid="dashboard-prompt-input" />
          <button onClick={() => startBuild()} disabled={busy || !prompt.trim()} data-testid="dashboard-generate-button">{busy ? "Starting…" : "Build it"}<ArrowRight size={17} /></button>
        </section>
        <section className="projects-section" data-testid="projects-section">
          <div className="section-heading"><div><p className="eyebrow">YOUR WORK</p><h2 data-testid="projects-heading">Recent projects</h2></div><label className="search-box" data-testid="project-search-label"><Search size={16} /><input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search projects" data-testid="project-search-input" /></label></div>
          <div className="project-grid" data-testid="project-grid">
            <button className="new-project-card" onClick={() => document.getElementById("dashboard-prompt")?.focus()} data-testid="new-project-card"><Plus size={22} /><span>Start a blank build</span></button>
            {filtered.map((project) => <article className="project-card" key={project.project_id} onClick={() => navigate(`/builder/${project.project_id}`)} data-testid={`project-card-${project.project_id}`}>
              <div className="project-preview" data-testid={`project-preview-${project.project_id}`}>{project.preview_html ? <iframe title={project.name} srcDoc={project.preview_html} tabIndex={-1} /> : <div className="draft-preview"><Sparkles size={25} /></div>}<span className={`status ${project.status}`}>{project.status}</span></div>
              <div className="project-info"><div><h3 data-testid={`project-name-${project.project_id}`}>{project.name}</h3><p data-testid={`project-description-${project.project_id}`}>{project.description}</p></div><button onClick={(e) => remove(e, project.project_id)} aria-label="Delete project" data-testid={`delete-project-${project.project_id}`}><Trash2 size={16} /></button></div>
              <footer data-testid={`project-updated-${project.project_id}`}><Clock3 size={13} />{new Date(project.updated_at).toLocaleDateString()}<MoreHorizontal size={15} /></footer>
            </article>)}
          </div>
        </section>
        <div id="prompt-library"><PromptLibrary onSelect={(value) => { setPrompt(value); window.scrollTo({ top: 0, behavior: "smooth" }); }} /></div>
      </main>
    </div>
  );
}