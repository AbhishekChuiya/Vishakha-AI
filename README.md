# Vishakha AI

An internal AI assistant for Vishakha employees, built on Django. It connects to the company's **Service Excellence (SEP)** ticketing platform. It also includes an **HR Onboarding portal** for raising joining-kit asset requests for new joiners.

It has two modules:

| Module | URL | What it does |
|---|---|---|
| **AI Assistant** | `/` | A chat assistant backed by a locally hosted LLM. It raises, searches and tracks SEP tickets in plain language, and has a personal ticket dashboard. |
| **Onboarding (Joining Kit)** | `/onboarding/` | HR sends an asset form for a new joiner to the L1 manager. The form is pre-filled from grade and level. The manager reviews it, and SEP tickets are raised automatically. |

---

## Table of contents

- [Features](#features)
- [Onboarding workflow](#onboarding-workflow)
- [Tech stack](#tech-stack)
- [Project structure](#project-structure)
- [Getting started](#getting-started)
- [Environment variables](#environment-variables)
- [Running the local LLM](#running-the-local-llm)
- [Users and roles](#users-and-roles)
- [URL reference](#url-reference)
- [Asset recommendation rules](#asset-recommendation-rules)
- [SEP ticket mapping](#sep-ticket-mapping)
- [Testing and audit tools](#testing-and-audit-tools)
- [Troubleshooting](#troubleshooting)
- [Roadmap](#roadmap)

---

## Features

### AI Assistant
- A conversational ticket workflow that asks for the department, category, subcategory, location, priority and description.
- Routing is driven by `data/ticket_routing.xlsx`, which maps department, request type and location to the SEP ticket type and resolver group.
- Asks for the extra fields some ticket types require: Mail ID and phone for IT, urgency for HR, and needed-by date and business justification for Service Requests.
- "My tickets" search, ticket status lookup by number, and filters for open, closed and other statuses.
- A dashboard with ticket counts and category analytics (`/api/dashboard/`).
- A chat library: saved and pinned conversations.
- Multiple accounts can be signed in on one browser, with switching between them.
- Input safety checks before anything is sent to the LLM or to SEP.

### HR Onboarding portal
- **HR dashboard**
  - Add test employees, until the PeopleStrong API is connected.
  - Save E-Codes and send asset forms.
  - Live search, stage filters, stats and Excel export.
- **Manager workspace**
  - Lists every joining-kit request assigned to the manager.
  - Asset picker pre-filled from the joiner's level, grade and department. The manager can override any recommendation.
- **Ticket review**
  - The manager can edit every SEP field before anything is created.
  - One ticket is raised per asset.
  - Tickets that already succeeded are never created again.
- **Live status sync**: "Refresh from SEP" pulls the current status of every ticket. HR and the manager see the same information.
- **Joinee profile**: document checklist with a verification progress bar.
- Modern responsive UI with spring animations, light and dark mode, confirmation dialogs and protection against double submission.

---

## Onboarding workflow

```mermaid
flowchart LR
    A[PeopleStrong<br/>E-Code generated] --> B[HR adds joinee<br/>+ E-Code]
    B --> C[HR sends<br/>asset form]
    C --> D[L1 Manager reviews<br/>pre-filled assets]
    D --> E[Manager reviews &<br/>edits SEP tickets]
    E --> F[Tickets created<br/>in Service Excellence]
    F --> G[Manager final<br/>submission]
    G --> H[HR & Manager track<br/>live SEP status]
```

| Step | Who | Request status |
|---|---|---|
| 1. Add joinee and E-Code | HR | — |
| 2. Send asset form | HR | `pending` (Awaiting Manager Response) |
| 3. Select assets | Manager | `pending` |
| 4. Review and create SEP tickets | Manager | `pending` until every ticket succeeds |
| 5. Confirm and submit the joining kit | Manager | `submitted` |
| 6. Track fulfilment | HR and Manager | `submitted` → `in_progress` → `fulfilled` |

---

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python 3.10+, Django 5.2 |
| Database | SQLite (development) |
| LLM | Llama 3.2 3B Instruct (GGUF, `q4_k_m`) served through an OpenAI-compatible API on `127.0.0.1:8080` |
| Ticketing | Service Excellence (SEP) ITSM REST API (`/api/itsm/v1/tickets`) |
| HRMS | PeopleStrong (client scaffolded; API access pending) |
| Excel | `openpyxl` (routing sheet and tracker export) |
| Frontend | Django templates, vanilla CSS and JS (no build step) |

---

## Project structure

```
Vishakha-AI/
├── ai/
│   ├── agent/            # Conversation state, workflow engine, catalog, department config, input safety
│   ├── llm/              # Local LLM client (OpenAI-compatible, streaming, cancellation)
│   ├── tools/ticketing/  # TicketingTool + Excel-based routing (find_route)
│   └── analytics/        # Ticket and category analytics for the dashboard
├── apps/
│   ├── assistant/        # Chat UI, chat storage, accounts, dashboard APIs
│   └── onboarding/       # HR Onboarding / Joining Kit module
│       ├── models.py     # Joinee, DocumentType, JoineeDocument, JoiningKitRequest, JoiningKitTicket
│       ├── views.py      # HR, manager and ticket views
│       ├── urls.py
│       ├── services/joining_kit_tickets.py   # Asset → SEP mapping, previews, ticket creation
│       └── migrations/
├── integrations/
│   ├── ticketing/client.py      # Low-level SEP API client
│   └── peoplestrong/            # PeopleStrong API client (pending access)
├── config/               # Django settings, urls, wsgi/asgi
├── data/ticket_routing.xlsx     # Department / request type / location → ticket type + group
├── templates/
│   ├── assistant/        # Chat, login and account pages
│   ├── onboarding/       # base_onboarding, dashboard, joinee_detail, joining_kit_detail, manager dashboard
│   └── registration/     # Password reset pages
├── static/
│   ├── css/              # main.css, login.css, onboarding.css
│   ├── js/               # chat.js, dashboard.js, auth.js, onboarding.js
│   └── images/
├── tools/                # SEP mapping / resolver audit and production readiness scripts
├── tests/                # Workflow, safety and SEP mapping tests
├── models/               # Place the .gguf model here (git-ignored)
├── requirements.txt
└── manage.py
```

---

## Getting started

### Prerequisites
- Python **3.10 or newer**
- Network access to the Service Excellence API
- A SEP **Personal Access Token (PAT)**
- About 4 GB of RAM for the 3B model (only needed for the AI Assistant)

### 1. Clone the repository
```bash
git clone https://github.com/<your-org>/Vishakha-AI.git
cd Vishakha-AI
```

### 2. Create a virtual environment and install dependencies

**Windows (PowerShell)**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Linux / macOS**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure the environment
Create a `.env` file next to `manage.py`. See [Environment variables](#environment-variables).

### 4. Set up the database
```bash
python manage.py migrate
python manage.py createsuperuser
```

### 5. Start the LLM server
This is only needed for the AI Assistant. See [Running the local LLM](#running-the-local-llm).

### 6. Run the app
```bash
python manage.py runserver 0.0.0.0:8000
```

- AI Assistant: http://127.0.0.1:8000/
- Onboarding: http://127.0.0.1:8000/onboarding/
- Admin: http://127.0.0.1:8000/admin/

> To reach the app from another machine on the LAN, add that machine's IP to `ALLOWED_HOSTS` in `config/settings.py`.

---

## Environment variables

Create `.env` in the project root. **Never commit this file**; it is already in `.gitignore`.

```env
# ---- Service Excellence (SEP) ----
TICKETING_BASE_URL=https://<your-sep-host>
TICKETING_PAT=<personal-access-token>
TICKETING_SOURCE=RPA
TICKETING_REQUESTER=<default-requester-email>
TICKETING_ACTOR=<default-actor-email>

# ---- PeopleStrong (optional, pending API access) ----
PEOPLESTRONG_BASE_URL=
PEOPLESTRONG_AUTH_URL=
PEOPLESTRONG_CLIENT_ID=
PEOPLESTRONG_CLIENT_SECRET=
PEOPLESTRONG_API_KEY=
PEOPLESTRONG_TENANT_ID=
PEOPLESTRONG_TIMEOUT=30
```

| Variable | Required | Description |
|---|---|---|
| `TICKETING_BASE_URL` | ✅ | Base URL of the SEP instance |
| `TICKETING_PAT` | ✅ | Personal Access Token used to authenticate with SEP |
| `TICKETING_SOURCE` | | Ticket source label (default `RPA`) |
| `TICKETING_REQUESTER` / `TICKETING_ACTOR` | | Default requester and actor emails. Onboarding tickets use the assigned manager's email instead. |
| `PEOPLESTRONG_*` | | Used by the PeopleStrong client once API access is granted |

---

## Running the local LLM

The assistant expects an **OpenAI-compatible** chat endpoint at `http://127.0.0.1:8080/v1/chat/completions`. This address is set in `ai/llm/client.py`.

1. Download `llama-3.2-3b-instruct-q4_k_m.gguf` into the `models/` folder. Model files are git-ignored.
2. Start a server using **one** of these options.

**Option A: llama-cpp-python**
```bash
pip install "llama-cpp-python[server]"
python -m llama_cpp.server --model models/llama-3.2-3b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 8080
```

**Option B: llama.cpp `llama-server`**
```bash
llama-server -m models/llama-3.2-3b-instruct-q4_k_m.gguf --host 127.0.0.1 --port 8080
```

> The **Onboarding module does not use the LLM**, so you can skip this step if you only need onboarding.

---

## Users and roles

Roles are currently matched by email in `apps/onboarding/views.py`:

```python
HR_EMAIL = "niranshu.mittal@vishakha.com"
MANAGER_EMAIL = "abhishek.chuiya@vishakha.com"
```

| Role | Requirements | Access |
|---|---|---|
| **HR** | Email = `HR_EMAIL` **and** `is_staff = True` | HR dashboard, add joinees, send asset forms, joinee profile, Excel export, read-only request view |
| **Manager** | Email = `MANAGER_EMAIL` | Manager workspace, asset selection, ticket review and creation, final submission |

Create the users in `/admin/` → **Users**, or with `python manage.py createsuperuser`. Make sure each account's **Email** field matches exactly. A manager who opens `/onboarding/` is redirected to the manager workspace automatically.

> These hard-coded emails are a stand-in until employee and manager data comes from PeopleStrong. See the [Roadmap](#roadmap).

---

## URL reference

### Onboarding (`/onboarding/`)

| Method | Path | Name | Role |
|---|---|---|---|
| GET | `/onboarding/` | `dashboard` | HR (managers are redirected) |
| POST | `/onboarding/add/` | `add_joinee` | HR |
| GET | `/onboarding/export/` | `export_excel` | HR |
| POST | `/onboarding/joinee/<id>/employee-code/` | `update_employee_code` | HR |
| GET | `/onboarding/joinee/<id>/` | `joinee_detail` | HR |
| POST | `/onboarding/document/<id>/update/` | `update_document` | HR |
| POST | `/onboarding/joinee/<id>/joining-kit/create/` | `create_joining_kit_request` | HR |
| GET | `/onboarding/joining-kit/manager/` | `manager_joining_kit_dashboard` | Manager |
| GET, POST | `/onboarding/joining-kit/<id>/` | `joining_kit_detail` | HR (read-only), Manager |
| GET, POST | `/onboarding/joining-kit/<id>/create-tickets/` | `create_joining_kit_tickets` | Manager |
| POST | `/onboarding/joining-kit/<id>/refresh-ticket-status/` | `refresh_joining_kit_ticket_status` | HR, Manager |
| POST | `/onboarding/joining-kit/<id>/submit/` | `submit_joining_kit_request` | Manager |

### Assistant

| Path | Purpose |
|---|---|
| `/` | Chat UI |
| `/api/chat/` | Send a chat message |
| `/api/chat/state/` | Current workflow state of a chat |
| `/api/chat/new/` | Start a new chat |
| `/api/chat/library/` | Saved conversations |
| `/api/dashboard/` | Ticket dashboard summary |
| `/accounts/` | Account chooser and switching |

---

## Asset recommendation rules

`get_recommended_assets()` in `apps/onboarding/views.py` pre-selects assets for the manager. These are **recommendations only**; the manager can change them.

| Level / Grade | Recommended |
|---|---|
| L2, L3, L4-D1 | Laptop + Email |
| L4-D2/D3 | Laptop (if the department rule is `yes`) + Email |
| L5, L6 | Laptop + Email (only if the department rule is `yes`) |

Department computer eligibility is defined in `DEPARTMENT_COMPUTER_RULES`:
- `yes`: laptop is recommended.
- `no`: no computer is pre-selected.
- `need_base`: the manager decides.

---

## SEP ticket mapping

`ASSET_TICKET_MAPPING` in `apps/onboarding/services/joining_kit_tickets.py` maps each asset to the SEP department, category and subcategory. The actual ticket type and resolver group are then resolved from `data/ticket_routing.xlsx` by `ai/tools/ticketing/routing.py`.

| Asset | Department | Category | Subcategory |
|---|---|---|---|
| Laptop | IT Department | Hardware | Laptop Machine |
| Desktop | IT Department | Hardware | Desktop Machine |
| Monitor | IT Department | Hardware | Monitor Display |
| Email Account | IT Department | Messaging Server | Generic Mail ID Creation-Deletion |
| ERP / SAP | IT Department | Application | SAP BASIS |
| PeopleStrong Access | HR Department | Software & Tools | People Strong |
| Safety items | Safety | PPE Compliance | PPE Issuance |
| Uniform | Admin | PPE Compliance | PPE Issuance |

**Required fields that depend on the ticket type:**

| SEP Ticket Type | Extra required fields | Where they come from |
|---|---|---|
| IT Service Request (55) | `Mail_Id`, `Phone_Number` | "Contact details for IT tickets" box on the review screen |
| IT Incident (56) | `Mail_Id`, `phone` | Same |
| HR Service Request (52) | `urgency` | Urgency dropdown on HR tickets |
| Service Requests (various) | `needed_by`, `business_justification` | Target Date and Business Justification fields |

Assets with no mapping (for example Headset, SIM or Access Card) show a **"Needs mapping"** badge. The manager must enter the department, category and subcategory before confirming.

---

## Testing and audit tools

```bash
# Unit tests
python manage.py test
python -m pytest tests ai/agent/tests

# SEP routing and mapping audits
python tools/audit_sep_mappings.py
python tools/audit_sep_resolver_groups.py
python tools/diagnose_sep_missing.py
python tools/check_production_readiness.py
```

Audit results are written to `sep_audit_results/`.

---

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| `TemplateSyntaxError: {% extends %} must be the first tag` | The old template is still in the file, for example commented out with `<!-- -->`. Django still parses tags inside HTML comments. Delete all old content so `{% extends %}` is on line 1. |
| `400 Client Error … FIELD_VALIDATION_FAILED: Mail_Id / Phone_Number required` | The IT ticket was sent without contact details. Fill in **Contact email / phone** on the review screen, then retry. Failed tickets can be retried; tickets that succeeded are never re-created. |
| `ValueError: TICKETING_BASE_URL …` | `.env` is missing or not in the project root. |
| `PermissionDenied` on `/onboarding/` | Your user's email does not match `HR_EMAIL` / `MANAGER_EMAIL`, or the HR user is missing `is_staff`. |
| `DisallowedHost` | Add the host or IP to `ALLOWED_HOSTS`. |
| Page still shows the old design | Hard refresh with **Ctrl + F5**. With `DEBUG=False`, run `python manage.py collectstatic`. Don't run `runserver` with `--noreload`, because it caches templates. |
| Chat does not reply | The LLM server is not running on `127.0.0.1:8080`. |

---

## Roadmap

- [ ] PeopleStrong API integration: auto-import new joiners and E-Codes, and resolve the L1 manager.
- [ ] Replace the hard-coded HR and manager emails with roles (Django groups or PeopleStrong reporting lines).
- [ ] Email or Teams notifications when an asset form is sent or submitted.
- [ ] Scheduled background sync of SEP ticket statuses.
- [ ] Move `SECRET_KEY` and `DEBUG` into `.env`, and use PostgreSQL for production.
- [ ] Add SEP mappings for the remaining assets (Headset, SIM, Access Card, Desk & Chair, Tools).

---

## Security notes

- Keep `.env`, `db.sqlite3` and the model files out of Git; they are already listed in `.gitignore`. Add `.venv/` to `.gitignore` if it isn't there.
- The SEP PAT has write access to the ticketing system. Rotate it if it is ever exposed.
- Set `DEBUG = False` and use a strong, private `SECRET_KEY` before any shared deployment.

---

<p align="center">Internal project · Vishakha Group · Built with Django</p>
