import { useEffect, useState } from "react";
import { ExternalLink } from "lucide-react";
import { useParams } from "react-router-dom";
import { BrandMark } from "../components/BrandMark";
import { api } from "../lib/api";

export default function PublicProjectPage() {
  const { slug } = useParams(); const [project, setProject] = useState(null); const [error, setError] = useState(false);
  useEffect(() => { api.get(`/published/${slug}`).then(({ data }) => setProject(data)).catch(() => setError(true)); }, [slug]);
  if (error) return <div className="route-loader" data-testid="published-project-error"><BrandMark /><span>This published project is unavailable.</span></div>;
  if (!project) return <div className="route-loader" data-testid="published-project-loading"><BrandMark /><span>Opening published project</span></div>;
  return <main className="public-project" data-testid="published-project-page"><header><BrandMark /><div><strong data-testid="published-project-name">{project.name}</strong><span data-testid="published-project-description">{project.description}</span></div><a href={project.preview_html ? `data:text/html;charset=utf-8,${encodeURIComponent(project.preview_html)}` : "#"} target="_blank" rel="noreferrer" data-testid="open-published-project-link"><ExternalLink size={15} />Open</a></header><iframe title={project.name} srcDoc={project.preview_html} sandbox="allow-scripts allow-forms allow-modals" data-testid="published-project-iframe" /></main>;
}