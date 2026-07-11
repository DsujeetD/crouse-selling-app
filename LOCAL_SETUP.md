# Run Forge AI Builder

This is a full React + FastAPI + MongoDB application. Opening `frontend/public/index.html` directly shows a blank shell because React must be compiled and served.

## One-command start

1. Install and open Docker Desktop.
2. Open a terminal inside this extracted `forge-ai-builder` folder.
3. Run:

```bash
bash start.sh
```

Open **http://localhost:3000** after the services finish starting.

The downloaded version runs in **local mode by default**. Email registration, projects, generation, code view, responsive preview, export, and publishing work without Emergent AI or any external AI key.

Optional: to replace the local generator with live AI generation, set `EMERGENT_LLM_KEY` before starting:

```bash
export EMERGENT_LLM_KEY="your-key"
bash start.sh
```

Stop everything with `Ctrl+C`.