import { useEffect, useMemo, useRef, useState } from "react";
import { ArrowLeft, Check, Code2, Download, ExternalLink, Laptop, LoaderCircle, Monitor, Play, Send, Smartphone, Sparkles } from "lucide-react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { toast } from "sonner";
import { BrandMark } from "../components/BrandMark";
import { API_URL, api, getErrorMessage } from "../lib/api";

export default function BuilderPage() {
  const { projectId } = useParams(); const navigate = useNavigate(); const location = useLocation();
  const [project, setProject] = useState(null); const [prompt, setPrompt] = useState("");
  const [tab, setTab] = useState("preview"); const [viewport, setViewport] = useState("desktop");
  const [activeFile, setActiveFile] = useState("index.html"); const [generating, setGenerating] = useState(false);
  const [progress, setProgress] = useState(0); const [statusText, setStatusText] = useState("");
  const [generationError, setGenerationError] = useState("");
  const autoStarted = useRef(false);
  const load = async () => { try { setProject((await api.get(`/projects/${projectId}`)).data); } catch (e) { toast.error(getErrorMessage(e)); navigate("/dashboard"); } };
  useEffect(() => { load(); }, [projectId]);

  const generate = async (text) => {
    if (!text.trim() || generating) return;
    setGenerating(true); setProgress(4); setStatusText("Opening a fresh canvas"); setGenerationError("");
    setProject((current) => ({ ...current, messages: [...(current?.messages || []), { message_id: `local-${Date.now()}`, role: "user", content: text, created_at: new Date().toISOString() }] }));
    setPrompt("");
    try {
      const response = await fetch(`${API_URL}/projects/${projectId}/generate`, { method: "POST", credentials: "include", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ prompt: text }) });
      if (!response.ok) throw new Error((await response.json()).detail || "Generation failed");
      const reader = response.body.getReader(); const decoder = new TextDecoder(); let buffer = "";
      while (true) {
        const { done, value } = await reader.read(); if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const blocks = buffer.split("\n\n"); buffer = blocks.pop();
        blocks.forEach((block) => {
          const type = block.match(/event: (.+)/)?.[1]; const raw = block.match(/data: (.+)/)?.[1]; if (!raw) return;
          const data = JSON.parse(raw);
          if (type === "status") { setStatusText(data.message); setProgress(data.progress); }
          if (type === "complete") { setProject((current) => ({ ...current, ...data.project, messages: [...(current?.messages || []), { message_id: `ai-${Date.now()}`, role: "assistant", content: data.message, created_at: new Date().toISOString() }] })); setProgress(100); toast.success("Your build is ready"); }
          if (type === "error") { setGenerationError(data.message); toast.error(data.message, { duration: 8000 }); setProject((current) => ({ ...current, status: "error" })); }
        });
      }
    } catch (e) { toast.error(getErrorMessage(e)); await load(); } finally { setGenerating(false); setStatusText(""); }
  };
  useEffect(() => { if (project && location.state?.autoGenerate && !autoStarted.current) { autoStarted.current = true; generate(location.state.prompt); window.history.replaceState({}, ""); } }, [project]);

  const publish = async () => { try { const { data } = await api.post(`/projects/${projectId}/publish`); setProject(data); await navigator.clipboard.writeText(`${window.location.origin}/p/${data.published_slug}`); toast.success("Published link copied"); } catch (e) { toast.error(getErrorMessage(e)); } };
  const exportCode = () => { const blob = new Blob([JSON.stringify({ name: project.name, files: project.files }, null, 2)], { type: "application/json" }); const url = URL.createObjectURL(blob); const link = document.createElement("a"); link.href = url; link.download = `${project.name.toLowerCase().replace(/[^a-z0-9]+/g, "-") || "forge-project"}.json`; link.click(); URL.revokeObjectURL(url); toast.success("Project code downloaded"); };
  const files = useMemo(() => Object.keys(project?.files || {}), [project]);
  if (!project) return <div className="route-loader" data-testid="builder-loading-state"><BrandMark /><span>Opening project</span></div>;
  return (
    <main className="builder-page" data-testid="builder-page">
      <header className="builder-topbar" data-testid="builder-topbar">
        <div className="builder-identity"><button onClick={() => navigate("/dashboard")} aria-label="Back to dashboard" data-testid="builder-back-button"><ArrowLeft size={17} /></button><BrandMark compact /><div><strong data-testid="builder-project-name">{project.name}</strong><span data-testid="builder-save-status"><Check size={12} />Saved</span></div></div>
        <div className="builder-actions"><button onClick={exportCode} disabled={!files.length} data-testid="export-code-button"><Download size={16} />Export</button><button className="publish-button" onClick={publish} disabled={!project.preview_html} data-testid="publish-project-button"><ExternalLink size={15} />{project.published_slug ? "Copy link" : "Publish"}</button></div>
      </header>
      <div className="builder-body">
        <aside className="chat-pane" data-testid="builder-chat-panel">
          <div className="chat-heading"><div><p className="eyebrow">FORGE AGENT</p><h2 data-testid="chat-heading">Build conversation</h2></div><span className="online-dot" data-testid="ai-online-status">ONLINE</span></div>
          <div className="messages" data-testid="chat-messages">
            <div className="ai-message" data-testid="ai-welcome-message"><Sparkles size={16} /><div><strong>Ready when you are.</strong><p>Describe what you want to create. Include the audience, style, and must-have features for a stronger first build.</p></div></div>
            {project.messages?.map((message) => <div key={message.message_id} className={`${message.role}-message`} data-testid={`chat-message-${message.message_id}`}><span>{message.role === "assistant" ? "FORGE" : "YOU"}</span><p>{message.content}</p></div>)}
            {generating && <div className="generation-state" data-testid="generation-progress-state"><div><LoaderCircle size={17} className="spin" /><span>{statusText}</span><strong>{progress}%</strong></div><div className="progress-track"><i style={{ width: `${progress}%` }} /></div></div>}
            {generationError && <div className="generation-error" role="alert" data-testid="generation-error-message">{generationError}</div>}
          </div>
          <form className="chat-composer" onSubmit={(e) => { e.preventDefault(); generate(prompt); }} data-testid="builder-prompt-form"><textarea value={prompt} onChange={(e) => setPrompt(e.target.value)} placeholder={project.preview_html ? "Ask for a change…" : "Describe your idea…"} rows={3} data-testid="builder-prompt-input" /><div><span data-testid="builder-model-label">{process.env.REACT_APP_LOCAL_MODE === "true" ? "LOCAL BUILDER" : "GPT-5.2"} · FULL STACK</span><button disabled={!prompt.trim() || generating} aria-label="Send prompt" data-testid="builder-send-prompt-button"><Send size={16} /></button></div></form>
        </aside>
        <section className="work-pane" data-testid="builder-work-panel">
          <div className="work-toolbar"><div className="view-tabs" data-testid="view-tabs"><button className={tab === "preview" ? "active" : ""} onClick={() => setTab("preview")} data-testid="preview-tab-button"><Play size={14} />Preview</button><button className={tab === "code" ? "active" : ""} onClick={() => setTab("code")} data-testid="code-tab-button"><Code2 size={15} />Code</button></div><div className="viewport-tabs" data-testid="viewport-controls">{[["desktop", Monitor], ["tablet", Laptop], ["mobile", Smartphone]].map(([name, Icon]) => <button key={name} className={viewport === name ? "active" : ""} onClick={() => setViewport(name)} aria-label={`${name} viewport`} data-testid={`viewport-${name}-button`}><Icon size={15} /></button>)}</div></div>
          <div className={`canvas ${generating ? "generating" : ""}`} data-testid="builder-canvas">
            {tab === "preview" ? <div className={`preview-frame ${viewport}`} data-testid="live-preview-frame">{project.preview_html ? <iframe title="Live project preview" srcDoc={project.preview_html} sandbox="allow-scripts allow-forms allow-modals" data-testid="live-preview-iframe" /> : <div className="empty-preview" data-testid="empty-preview-state"><div className="empty-mark"><Sparkles size={28} /></div><p>THE CANVAS IS READY</p><h2>Your idea appears here.</h2><span>Start the conversation to generate a working experience.</span></div>}</div> : <div className="code-workspace" data-testid="code-workspace"><nav data-testid="file-list">{files.map((file) => <button key={file} className={activeFile === file ? "active" : ""} onClick={() => setActiveFile(file)} data-testid={`file-${file.replace(/[^a-z0-9]/gi, "-")}`}><Code2 size={13} />{file}</button>)}</nav><pre data-testid="code-viewer"><code>{project.files?.[activeFile] || "Generate your project to see its files."}</code></pre></div>}
          </div>
        </section>
      </div>
    </main>
  );
}