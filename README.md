# CondoBase

> **Portfolio project.** A full-stack condominium / property-management system: a Windows desktop client, a REST API backend, and a responsive web app — sharing one data model end to end, including a complete inspection/compliance ("Fiscalização") workflow with photo evidence and automatic notification drafting.
>
> This started as an internal pilot for a condominium administrator. The client discontinued the initiative before commercial launch, so it is published here, finished and self-contained, as a portfolio piece. The application UI itself is in Brazilian Portuguese (its original target audience); this README is in English for readability.

<p align="center">
  <img src="docs/screenshots/login.png" alt="CondoBase login screen" width="46%" />
  &nbsp;&nbsp;
  <img src="docs/screenshots/dashboard.png" alt="CondoBase units dashboard with demo data" width="46%" />
</p>

## Try it in one click

1. Download the installer: [`installer/output/CondoBase_Setup_1.0.0-pilot.exe`](installer/output/CondoBase_Setup_1.0.0-pilot.exe).
2. Run it and launch **CondoBase**. On first launch it automatically starts a local API + SQLite database — no separate server or database install required.
3. Log in with the demo account:
   - **E-mail:** `admin@condobase.demo`
   - **Senha:** `abc@123`
4. The database opens pre-populated with example condominiums, units, and one sample inspection so there's something to look at immediately (see [Demo data](#demo-data)).

## Why it looks like this

- **Backend-API-first, not a local-only app.** Even the desktop client talks to a real FastAPI service (spawned locally and automatically when no external server is configured) instead of embedding its own SQLite logic — the same API also serves the web frontend, so both clients share one authoritative data model.
- **RBAC with per-user overrides.** Three roles (`admin`, `engenharia`, `consulta`) get sane defaults, and any individual permission can be granted or revoked per user without a new role.
- **Fiscalização is a real audited workflow, not a stub.** Irregularity catalog → inspection → checklist → photo evidence → generated notification → optional Outlook draft, with every step going through `AuditService`.
- **AI is opt-in and advisory only.** An optional Claude-vision suggestion pass on inspection photos proposes which irregularities might apply; it never auto-applies anything — the inspector always confirms.

## Architecture

```
Desktop (CustomTkinter)  ─┐
                          ├──►  FastAPI backend  ──►  PostgreSQL (prod) / SQLite (local & dev)
Web (Next.js / React)    ─┘        (JWT auth, RBAC, audit log)
```

The desktop app can either point at a shared hosted backend, or (default, zero-config) spawn its own local copy of the API on `localhost:8000` backed by a SQLite file — everything running on a single machine with no external dependencies.

## Features

- Condominiums and units: create, search, edit, deactivate, Excel import/export, CSV/XLSX export.
- Fiscalização module: irregularity-rule catalog, inspections with checklist items, photo attachments, server-generated formal notification text, Microsoft Outlook draft creation (never auto-sends), full inspection history per unit.
- Role-based access control (`admin` / `engenharia` / `consulta`) with granular per-user permission overrides.
- JWT authentication with refresh-token rotation and automatic silent refresh.
- Audit log covering auth, CRUD, imports, exports, and backups.
- Manual backups with SHA-256 checksum verification.
- Optional AI-assisted irregularity suggestions from inspection photos (Claude vision, human-in-the-loop, off by default).
- A custom "liquid glass" design system built on CustomTkinter (frosted-glass cards, status badges, consistent spacing/type scale).
- Responsive Next.js web frontend.

## Tech stack

| Layer    | Stack |
|----------|-------|
| Desktop  | Python, CustomTkinter, httpx, Pillow, pywin32 (Outlook COM) |
| Backend  | FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL / SQLite, PyJWT, bcrypt, Anthropic SDK |
| Web      | Next.js, React, TypeScript, TanStack Query, Tailwind CSS, Zod, React Hook Form |
| Testing  | pytest (desktop + backend), Vitest + Playwright (web) |

## Running from source

### Desktop + local backend (single machine, recommended for trying it out)

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

`main.py` launches the desktop client, which auto-starts a bundled FastAPI instance backed by a local SQLite database in `data/` — nothing else to install or configure.

### Backend standalone (Docker + PostgreSQL)

```bash
cd backend
docker compose up --build
```

Copy `backend/.env.example` to `backend/.env` first if you want to override defaults (database URL, admin credentials, demo-data seeding, etc.).

### Web frontend

```bash
cd frontend-web
npm install
npm run dev
```

Point it at a running backend via `NEXT_PUBLIC_CONDOBASE_API_URL` in `frontend-web/.env.local` (defaults to `http://localhost:8000`).

## Demo data

Whenever the backend boots against an empty database with `ENABLE_DEV_DEFAULT_ADMIN` and `SEED_DEMO_DATA` set (both default to `true` for local/dev use), it seeds:

- One admin account (`admin@condobase.demo` / `abc@123`).
- A starter catalog of 4 common irregularity rules.
- 2 example condominiums — "Residencial Jardim das Palmeiras" and "Edifício Bela Vista".
- 8 example units spread across every status the app supports (`ativo`, `alugado`, `vazio`, `em_obra`, `reservado`, `em_revisao`, `inativo`).
- 1 sample inspection with checked irregularities and a generated notification, to show the Fiscalização flow already in motion.

All names, emails, and phone numbers are fictional (`*.example.com`). Seeding is idempotent and skips itself entirely once any condominium already exists, so it never overwrites real data.

## Permission model

| Role | Access |
|------|--------|
| `admin` | Full access: users, permissions, condominiums, units, inspections, irregularity catalog, imports, exports, backups, audit log. |
| `engenharia` | Create/edit units and inspections, manage inspection photos, generate notifications, import/export — no user management or catalog editing. |
| `consulta` | Read-only: view units, dashboard, and inspections. |

Any individual permission code can be granted or revoked per user on top of these defaults (`UserPermission` overrides) without creating a new role.

## Project structure

```
condobase/
├── main.py                # Desktop entry point
├── app/                   # Desktop client (CustomTkinter)
│   ├── services/           # API client wrappers
│   ├── ui/                  # Views, dialogs, design system (theme.py, components.py)
│   └── local_api.py        # Spawns/manages the local backend process
├── backend/                # FastAPI service
│   └── app/
│       ├── models/ repositories/ services/ routers/ schemas/
│       └── alembic/versions/
├── frontend-web/           # Next.js web app
├── installer/               # Inno Setup script + built installer
└── requirements.txt
```

## Testing

```bash
python -m pytest
cd backend && python -m pytest
```

```bash
cd frontend-web
npm test
npm run typecheck
npm run lint
npm run build
```

## Building the desktop installer

```powershell
.\build_installer.ps1
```

Produces `dist\CondoBase\CondoBase.exe`, `dist\CondoBaseApi\CondoBaseApi.exe`, and the final installer at `installer\output\CondoBase_Setup_1.0.0-pilot.exe`.

## License

[MIT](LICENSE)
