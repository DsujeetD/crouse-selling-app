# Forge AI Builder — Product Requirements & Build Record

## Original Problem Statement
"build an ai that can build anything webiste also give 10+10+10+ exmaple of prmopt like emergent ai give overall proffestional look webiste fully working with dashboard loging preview code view delopy option left side chat with ai and right hand previews build like anigravtiy very smart funtion string authentication"

## Product Definition
Forge is a professional prompt-to-product workspace where users describe a website or application, watch GPT-5.2 generate a working project, refine it through conversation, inspect code, preview responsive layouts, publish a shareable link, and export project source.

## User Personas
- Non-technical founders turning product ideas into prototypes.
- Designers and creators building polished websites from prompts.
- Developers generating starter code and iterating with AI.

## Architecture Decisions
- React 19 frontend with protected routes, dashboard, split builder, and public project route.
- FastAPI backend with modular auth/project routers and MongoDB persistence.
- GPT-5.2 via `emergentintegrations`, streamed over SSE with buffering disabled.
- Email/password uses bcrypt and seven-day JWT sessions; Google uses Emergent-managed OAuth with secure HTTP-only cookies.
- Generated previews are self-contained HTML rendered in sandboxed iframes; source is stored as filename/content pairs.

## Core Requirements (Static)
- Dashboard and strong authentication with Google plus email/password.
- AI frontend/full-stack generation and conversational refinement.
- Left chat with right live preview/code workspace.
- Desktop, tablet, and mobile preview modes.
- Persistent projects/chat, publish links, and source export.
- 30 prompt examples split into three categories of ten.
- Professional and responsive visual design.

## Implemented
### 2026-07-11 — MVP
- Built registration, login, logout, Google OAuth exchange, session validation, and protected routes.
- Built project creation, search, history, deletion, and 30 categorized prompt starters.
- Built GPT-5.2 SSE generation, persistence, revisions, progress, and provider-balance recovery.
- Built chat/preview workspace, code/file viewer, responsive controls, export, publishing, and public links.
- Completed desktop/mobile checks and backend/browser regression testing.
- Fixed bearer-session logout invalidation found during the final audit.
- Added a verified direct source ZIP endpoint that excludes secrets and heavy generated folders while including safe environment examples.
- Fixed downloaded blank previews with a zero-key local generator, one-command Docker startup, and automatic local fallback when cloud generation is unavailable.

## Prioritized Backlog
### P0
- Add universal-key balance before live GPT-5.2 generation; integration is complete but provider calls are paused by zero balance.

### P1
- In-browser code editing with preview refresh.
- Generation history, visual diffs, and rollback.
- Automatic project thumbnails and downloadable ZIP exports.

### P2
- Collaborative sharing and comments.
- Reusable brand kits and component libraries.
- Richer publish controls and visit analytics.

## Next Tasks
1. Fund the universal key and complete one production generation smoke test.
2. Implement editable code and project version history.
3. Add ZIP export and preview thumbnails.
4. Add collaboration and published-project analytics.