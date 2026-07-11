import html
import re


def _title_from_prompt(prompt: str) -> str:
    cleaned = re.sub(r"\b(build|create|design|make|a|an|the|website|web|app|for)\b", " ", prompt, flags=re.I)
    words = re.findall(r"[A-Za-z0-9]+", cleaned)[:5]
    return " ".join(word.capitalize() for word in words) or "New Digital Experience"


def build_local_project(prompt: str) -> dict:
    safe_prompt = html.escape(prompt.strip())
    title = _title_from_prompt(prompt)
    lower = prompt.lower()
    if any(word in lower for word in ("store", "shop", "commerce", "product")):
        category, action, metrics = "CURATED COMMERCE", "Explore collection", ["New arrivals", "Best sellers", "Editors' picks"]
    elif any(word in lower for word in ("dashboard", "analytics", "crm", "management")):
        category, action, metrics = "OPERATIONS SYSTEM", "Open dashboard", ["Live overview", "Team activity", "Weekly insights"]
    elif any(word in lower for word in ("portfolio", "designer", "photography", "creative")):
        category, action, metrics = "SELECTED WORK", "View projects", ["Brand systems", "Digital products", "Creative direction"]
    else:
        category, action, metrics = "DIGITAL PRODUCT", "Get started", ["Clear workflows", "Responsive design", "Fast experience"]
    cards = "".join(
        f'<article class="feature"><span>0{index}</span><h3>{html.escape(label)}</h3><p>Thoughtfully designed details that turn the idea into a useful, confident experience.</p></article>'
        for index, label in enumerate(metrics, 1)
    )
    preview = f"""<!doctype html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600&family=Manrope:wght@600;700&display=swap');
*{{box-sizing:border-box}}body{{margin:0;background:#f3f1eb;color:#171916;font-family:'DM Sans',sans-serif}}nav{{height:72px;display:flex;align-items:center;justify-content:space-between;padding:0 5vw;border-bottom:1px solid #cac8c1}}.logo{{font:700 19px Manrope}}nav div{{display:flex;gap:25px;align-items:center}}a{{color:inherit;text-decoration:none;font-size:14px}}button{{border:0;background:#171916;color:white;padding:12px 18px;cursor:pointer}}main{{min-height:calc(100vh - 72px)}}.hero{{min-height:64vh;padding:9vh 5vw 7vh;display:grid;grid-template-columns:1.35fr .65fr;align-items:end;gap:8vw}}.kicker,.feature span{{font-size:11px;letter-spacing:.18em;color:#6a6f67}}h1{{font:700 clamp(48px,8vw,118px)/.88 Manrope;margin:22px 0;max-width:1050px}}.hero-copy{{max-width:420px;border-left:1px solid #aaa;padding-left:25px}}.hero-copy p{{font-size:17px;line-height:1.6;color:#555b53}}.hero-copy button{{margin-top:16px}}.features{{background:#171916;color:#f5f4ef;padding:5vw;display:grid;grid-template-columns:repeat(3,1fr);gap:1px}}.feature{{padding:35px;background:#222521;min-height:220px}}.feature h3{{font:600 24px Manrope;margin:30px 0 12px}}.feature p{{color:#aeb2aa;line-height:1.6}}#notice{{position:fixed;right:20px;bottom:20px;background:#d8ff65;color:#171916;padding:12px 16px;transform:translateY(100px);transition:transform .25s}}#notice.show{{transform:translateY(0)}}@media(max-width:760px){{nav a{{display:none}}.hero{{grid-template-columns:1fr;gap:20px;padding-top:70px}}.hero-copy{{border-left:0;padding-left:0}}.features{{grid-template-columns:1fr}}}}
</style></head><body><nav><div class="logo">{html.escape(title)}</div><div><a href="#work">Overview</a><a href="#work">Features</a><button onclick="showNotice()">Contact</button></div></nav><main><section class="hero"><div><div class="kicker">{category}</div><h1>{html.escape(title)}</h1></div><div class="hero-copy"><p>{safe_prompt}</p><button onclick="document.querySelector('#work').scrollIntoView({{behavior:'smooth'}})">{action} →</button></div></section><section class="features" id="work">{cards}</section></main><div id="notice">Thanks — this interaction works locally.</div><script>function showNotice(){{const n=document.querySelector('#notice');n.classList.add('show');setTimeout(()=>n.classList.remove('show'),2400)}}</script></body></html>"""
    return {
        "name": title,
        "summary": f"A responsive local build created from: {prompt[:120]}",
        "preview_html": preview,
        "files": {
            "index.html": preview,
            "README.md": "# Local generated project\n\nThis project was generated entirely on your computer without an external AI service. Open index.html directly or use it inside Forge preview.",
            "src/App.jsx": f'export default function App() {{ return <main><h1>{title}</h1><p>{safe_prompt}</p></main>; }}',
            "src/styles.css": "body { margin: 0; font-family: sans-serif; background: #f3f1eb; color: #171916; }",
        },
    }