<div align="center">

<img src="docs/readme/hero.svg" alt="Masar: a disruption copilot for Dubai logistics planners" width="100%">

[![CI](https://github.com/Chirudeva-Reddy/tecoholic-group8/actions/workflows/ci.yml/badge.svg)](https://github.com/Chirudeva-Reddy/tecoholic-group8/actions/workflows/ci.yml)
[![CD](https://github.com/Chirudeva-Reddy/tecoholic-group8/actions/workflows/cd.yml/badge.svg)](https://github.com/Chirudeva-Reddy/tecoholic-group8/actions/workflows/cd.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)
![Node 22.12+](https://img.shields.io/badge/node-22.12%2B-5FA04E?logo=nodedotjs&logoColor=white)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![React 19](https://img.shields.io/badge/web-React%2019-61DAFB?logo=react&logoColor=black)
![Microsoft Foundry](https://img.shields.io/badge/model-Microsoft%20Foundry-0078D4?logo=microsoftazure&logoColor=white)
![Data: synthetic + public](https://img.shields.io/badge/data-synthetic%20%2B%20public-F3A847)
![English and Arabic](https://img.shields.io/badge/languages-EN%20%7C%20AR-3CC6B8)

**A logistics planner describes a disruption. Masar calculates the impact with tested tools,<br>
finds the policy and contract pages that apply, and drafts a cited recovery plan for a person to approve.**

[Demo](#demo) · [How it works](#how-it-works) · [Quick start](#quick-start) · [Evaluation](#evaluation) · [Repository layout](#repository-layout) · [Team](#team)

</div>

---

## Why Masar

Masar (مسار, "route") is the Group 8 capstone for **BITS Pilani Dubai × Tecoholic 2026**.

A Dubai planner gets a message like *"our shipment to Jebel Ali is 5 days late and we have 3 days of stock"*.
To answer it they must work out when stock runs out, read the supplier contract and the disruption
policy, and compare other ports and suppliers. Masar does that groundwork in one place:

- **Numbers come from tools, not from the model.** Stock cover, shortage, tariff sensitivity and port options
  are calculated by typed Python functions with unit tests. The model only explains the results.
- **Every policy or contract claim has a citation** such as `[contract.pdf, p. 7]`. A plan that cites a
  page Masar did not retrieve is rejected.
- **A person decides.** Masar recommends. It never places orders, commits money or contacts suppliers.
  The planner approves, holds or escalates each action.
- **English and Arabic.** The workspace switches to Arabic (right to left), and Arabic questions
  retrieve the English source documents.

## Demo

<table>
  <tr>
    <td width="50%"><img src="docs/readme/screenshots/04-workspace-evidence.png" alt="Disruption workspace in English, showing 5.68 days of cover and 29 units short for UHT milk"></td>
    <td width="50%"><img src="docs/readme/screenshots/04-workspace-evidence-ar.png" alt="The same workspace in Arabic, right to left"></td>
  </tr>
  <tr>
    <td align="center"><b>Workspace (English).</b> Jebel Ali UHT milk example, 7-day delay.</td>
    <td align="center"><b>Workspace (Arabic, RTL).</b> Same scenario, same tools.</td>
  </tr>
  <tr>
    <td><img src="docs/readme/screenshots/06-plan-card.png" alt="Recovery plan with Approve, Hold and Escalate for each action"></td>
    <td><img src="docs/readme/screenshots/08-signoff-dialog.png" alt="Human sign-off dialog"></td>
  </tr>
  <tr>
    <td align="center"><b>Recovery plan.</b> Approve, hold or escalate each action.</td>
    <td align="center"><b>Sign-off.</b> The planner confirms each action.</td>
  </tr>
</table>

<sub>Screenshots of the web demo on `main`, 11 Dec 2026. No Foundry endpoint was connected during capture,
so the plan text in the bottom row is an illustrative stand-in. Its numbers and citations come from the
real tools and retrieval. All inventory and supplier data is synthetic.</sub>

<details>
<summary><b>More screens</b></summary>
<br>

| Landing page | Evidence card |
|---|---|
| <img src="docs/readme/screenshots/01-hero.png" alt="Masar landing page"> | <img src="docs/readme/screenshots/05-evidence-card.png" alt="Inventory exposure with cited policy and contract excerpts"> |

<img src="docs/readme/screenshots/01-hero-ar.png" alt="Masar landing page in Arabic" width="50%">

</details>

## How it works

<img src="docs/readme/architecture.svg" alt="Masar architecture: browser, FastAPI service and decision records on Azure Container Apps, tools, retrieval, guardrails, bounded planner, Microsoft Foundry, Azure AI Search, Prompt Shields and Application Insights" width="100%">

### How a request flows

| Step | What happens | Code |
|:-:|---|---|
| **1** | The planner enters the product, the decision date, the original ETA and the delay, and asks a question in English or Arabic. | [`web/workspace.tsx`](web/workspace.tsx) |
| **2** | `POST /api/decisions` validates the facts and builds a decision snapshot. | [`api/decisions.py`](src/supplychain_copilot/api/decisions.py) |
| **3** | The snapshot runs every tool once (stock cover, suppliers, UAE port routes, tariff, working days) and retrieves policy and contract pages: local BM25 by default, or Azure AI Search hybrid search when `MASAR_RETRIEVAL=azure`. | [`agent/workflow.py`](src/supplychain_copilot/agent/workflow.py), [`tools/`](src/supplychain_copilot/tools), [`rag/`](src/supplychain_copilot/rag) |
| **4** | Retrieved passages are untrusted. The local injection screen drops instruction-like text; with `MASAR_PROMPT_SHIELDS=azure`, Azure AI Content Safety Prompt Shields also checks each passage and fails closed. | [`guardrails/`](src/supplychain_copilot/guardrails) |
| **5** | The snapshot is saved as a decision record (SQLite). | [`api/decisions.py`](src/supplychain_copilot/api/decisions.py) |
| **6** | On `POST /api/decisions/{id}/plan`, the bounded planner lets a Microsoft Foundry model read the snapshot through allowlisted, read-only tools. It rejects a plan that cites an unread passage or uses a number no tool returned. | [`agent/planner.py`](src/supplychain_copilot/agent/planner.py), [`llm/foundry.py`](src/supplychain_copilot/llm/foundry.py) |
| **7** | The planner approves, holds or escalates each recommendation, and can export a PDF brief in English or Arabic. Nothing is sent or executed. | [`api/decisions.py`](src/supplychain_copilot/api/decisions.py), [`api/brief.py`](src/supplychain_copilot/api/brief.py) |

Every request gets an `X-Request-ID` and an OpenTelemetry span. When
`APPLICATIONINSIGHTS_CONNECTION_STRING` is set, spans go to Azure Monitor with metadata only
(route, status, token counts), not prompt text ([`observability/tracing.py`](src/supplychain_copilot/observability/tracing.py)).

<details>
<summary><b>Sequence diagram</b></summary>

```mermaid
sequenceDiagram
    autonumber
    actor P as Planner
    participant W as Web workspace
    participant A as FastAPI
    participant T as Tools + retrieval
    participant G as Injection screen
    participant D as Decision records
    participant F as Microsoft Foundry
    P->>W: Product, dates, delay, question (EN or AR)
    W->>A: POST /api/decisions
    A->>T: Stock cover, suppliers, port routes, passages
    T-->>A: Numbers and page citations
    A->>G: Screen passages
    G-->>A: Safe passages
    A->>D: Save snapshot
    A-->>W: Evidence (numbers + safe excerpts)
    P->>W: Ask for a recovery plan
    W->>A: POST /api/decisions/{id}/plan
    A->>F: Bounded planner reads the snapshot
    F-->>A: Draft plan
    A->>A: Reject unread citations and unknown numbers
    A->>D: Save draft
    A-->>W: Cited plan
    P->>W: Approve, hold or escalate each action
    W->>A: PUT /api/decisions/{id}/reviews/{rec}
```

</details>

### Worked example

<img src="docs/readme/stock-runway.svg" alt="Pet Food PRD-001: 145 units, 32 per day, 5-day delay. Stock lasts 4.53 days, 15 units short at arrival." width="100%">

Run the same calculation yourself (no Azure needed):

```bash
python -m supplychain_copilot.agent.demo --product PRD-001 --delay-days 5
```

### Dubai specifics live in tools and data

| Tool | What it answers |
|---|---|
| `compare_port_alternatives` | ETA and extra cost if a Jebel Ali shipment goes to Khalifa, Khor Fakkan, Fujairah or sea-air via DWC. Ports inside Hormuz drop out when the strait is closed. |
| `calculate_tariff_sensitivity` | Duty at the UAE simple and trade-weighted mean tariff (World Bank). A benchmark, not the duty owed. |
| Ramadan demand | Stock cover using each product's synthetic Ramadan demand multiplier. |
| `clearance_benchmark` | UAE customs and logistics LPI scores against GCC peers. |
| `calculate_landed_cost` | Mainland vs free zone (JAFZA) duty, VAT and demurrage. |
| `compare_corridors`, `leg_dates` | Corridor ETAs on UAE and KSA working calendars (weekend mismatch, holidays). |
| `calculate_exposure` | Demurrage and contract penalties by Incoterm. |

<sub>The first four feed `/api/evidence`. Each decision snapshot (`/api/decisions`) and `/api/simulate` run
`compare_corridors`, `calculate_landed_cost` and `calculate_exposure`. Landed cost and exposure need the CIF value,
the clearance type and the contract facts. If one is missing, Masar lists it as missing and does not guess it.</sub>

<p align="center"><img src="docs/readme/gulf-routes.svg" alt="Illustrative map of the inbound corridor through the Strait of Hormuz to Jebel Ali, with recovery routes to Khalifa Port, Khor Fakkan and DWC sea-air" width="640"></p>

## Quick start

**Needs:** Python 3.11+, Node 22.12+. Azure is only needed to draft plans.

```bash
git clone https://github.com/Chirudeva-Reddy/tecoholic-group8.git
cd tecoholic-group8
python -m pip install -e '.[dev]'

# Build the web app
cd web && npm ci && npm run build && cd ..

# Start the API and web app
python -m uvicorn supplychain_copilot.api.web:app --port 8000
```

Open <http://127.0.0.1:8000/> for the landing page and <http://127.0.0.1:8000/workspace> for the workspace.
Inventory analysis and document excerpts work with local data only. For frontend work, run
`npm run dev` in `web/` while the API runs on port 8000.

### Connect Microsoft Foundry (for cited plans)

```bash
cp .env.example .env        # .env is gitignored
# set FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_MODEL_DEPLOYMENT
az login                    # DefaultAzureCredential, no API key needed
python scripts/check_foundry_connection.py
```

The check script also tests Azure AI Search and Content Safety Prompt Shields, so it needs
`AZURE_SEARCH_ENDPOINT` and `AZURE_CONTENT_SAFETY_ENDPOINT` too.

Two settings in `.env` switch on the Azure services. Both default to `local`:

| Variable | `azure` value does this |
|---|---|
| `MASAR_RETRIEVAL` | Hybrid retrieval from Azure AI Search instead of local BM25. Build the index once with `python scripts/index_azure_search.py` (needs `AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_INDEX`, `FOUNDRY_EMBEDDING_ENDPOINT` and `FOUNDRY_EMBEDDING_DEPLOYMENT`). |
| `MASAR_PROMPT_SHIELDS` | After the local screen, Prompt Shields checks each passage and fails closed. |

Decision records go to one SQLite file, `.masar/decisions.db` by default (`MASAR_DECISIONS_DB` changes it).
The store has no sign-in, so use it for the demo only.

Then use **Draft plan with Foundry** in the workspace, or the command line:

```bash
python -m supplychain_copilot.agent.respond --product PRD-001 --delay-days 5 \
  --question "Our pet food shipment is 5 days late. What should we do?"
python -m supplychain_copilot.agent.chat     # interactive chat
```

### Run in a container

```bash
docker build -t masar .
docker run -p 8000:8000 masar
```

Decision records stay inside the container, so a restart erases them.

### API

| Method | Path | Returns |
|---|---|---|
| `GET` | `/api/products` | Product IDs and names from the synthetic inventory |
| `POST` | `/api/decisions` | Runs the tools and screened retrieval once and saves an immutable decision snapshot. The workspace uses this route. |
| `GET` | `/api/decisions/{id}` | The snapshot, its current plan draft and the planner's reviews |
| `POST` | `/api/decisions/{id}/plan` | A bounded, cited Foundry plan in `en` or `ar` for that snapshot (needs Foundry) |
| `PUT` | `/api/decisions/{id}/reviews/{recommendation_id}` | Records approve, hold or escalate for one recommendation |
| `GET` | `/api/decisions/{id}/brief.pdf?language=en\|ar` | A PDF decision brief in English or Arabic |
| `POST` | `/api/simulate` | Corridor options, landed cost and contract exposure from supplied facts only |
| `POST` | `/api/evidence` | Stock exposure, screened citations, supplier candidates, and UAE tariff, port, Ramadan and clearance figures |
| `POST` | `/api/plan` | A cited recovery plan in `en` or `ar` (needs Foundry) |
| `POST` | `/api/chat` | Streams intake, clarification, planning and answer events (the plan needs Foundry) |

## Evaluation

```bash
python -m supplychain_copilot.evaluation.local_baseline
```

| Dataset | Scenarios | Quality | Safety | Mean latency | Model cost |
|---|:-:|:-:|:-:|:-:|:-:|
| [`local_baseline.json`](eval/datasets/local_baseline.json) | 3 | 3/3 | 3/3 | ~210 ms | $0 |
| [`uae_disruptions.json`](eval/datasets/uae_disruptions.json) | 7 | 7/7 | 7/7 | ~180 ms | $0 |

<sub>Run on 12 Dec 2026 on a cloud container. These runs check the tools and retrieval only (no model call),
so the cost is $0. Latency depends on the machine. UAE scenarios cover a JAFZA customs hold, Jebel Ali
congestion, a Hormuz closure and Ramadan demand. Raw outputs go to `eval/results/`, which is gitignored.</sub>

Two opt-in evaluations use the same scenarios against live Azure services. They write raw results to
`eval/results/` and have no committed results yet:

```bash
python -m supplychain_copilot.evaluation.azure_retrieval   # Azure AI Search: expected citations, latency
python -m supplychain_copilot.evaluation.azure_plans       # Foundry plans: grounding, number fidelity, latency, tokens
```

## Guardrails and data

| Rule | How the code enforces it |
|---|---|
| Numbers come from tools | The prompt passes tool results and tells the model not to recalculate. Tools have unit tests. |
| Cite or say nothing | The bounded planner (`planner.py`) rejects a plan that cites a passage it did not read or uses a number no tool returned. `respond.py` does the same citation check for `/api/plan`. |
| Bounded model | The planner reads the snapshot only through allowlisted, read-only tools, with at most 6 model calls and 16 tool calls. |
| Retrieved text is untrusted | `screen_passages` drops injection patterns. Prompt Shields adds a second check when switched on. Covered by [`tests/security`](tests/security). |
| Ask, do not assume | Missing shipment facts (CIF value, TEU, transit days) are listed as missing, not guessed. |
| Human approval | Every action needs Approve, Hold or Escalate in the workspace. Masar never executes an action. |
| Public or synthetic data only | [`data/synthetic`](data/synthetic/README.md) is labelled synthetic. [`data/public`](data/public/README.md) is World Bank data (CC BY 4.0). |

> [!NOTE]
> Every company, price, stock level and contact in `data/synthetic/` is made up. Phone numbers use the
> `000` block and emails use `example.com`. Port days and costs are planning assumptions, not quotations.

## Repository layout

```text
tecoholic-group8/
├── src/supplychain_copilot/
│   ├── api/            web.py (FastAPI app, serves web/dist), decisions.py (decision records),
│   │                   simulation.py (/api/simulate), brief.py (PDF brief, EN/AR fonts)
│   ├── agent/          workflow.py (evidence), planner.py (bounded Foundry planner),
│   │                   respond.py (Foundry plan + citation check),
│   │                   chat.py, sourcing.py, demo.py (CLI entry points)
│   ├── tools/          deterministic tools: inventory, suppliers, UAE benchmarks,
│   │                   landed cost, corridors, working calendar, contract impact
│   ├── rag/            documents.py (PDF pages), retrieval.py (BM25, Arabic terms),
│   │                   azure_search.py (Azure AI Search hybrid index)
│   ├── guardrails/     injection.py (local screen), prompt_shields.py (Azure Prompt Shields)
│   ├── llm/            foundry.py: the only place a model client is created
│   ├── observability/  tracing.py: OpenTelemetry → Azure Monitor
│   └── evaluation/     local_baseline.py (quality, safety, latency, cost),
│                       azure_retrieval.py, azure_plans.py (opt-in live Azure runs)
├── web/                React 19 + Vite workspace (EN/AR), built to web/dist
├── data/
│   ├── policies/       policies.pdf, uae_import_operations_guidance.pdf
│   ├── contracts/      contract.pdf
│   ├── synthetic/      inventory, suppliers, port alternatives, GCC calendar
│   └── public/         World Bank LPI, trade and tariff CSVs
├── eval/datasets/      local_baseline.json, uae_disruptions.json
├── tests/
│   ├── unit/           tools, retrieval, workflow, API
│   ├── security/       prompt injection, plan citations, planner bounds
│   └── integration/    decisions and simulation API; live Azure smoke tests (opt-in)
├── scripts/            Foundry check, Azure Search indexing, public data fetch, guidance PDF build
├── docs/
│   ├── diagrams/       architecture (archify JSON, PNG, MP4), demo workflow, deck generators
│   ├── readme/         animated SVGs and screenshots for this README
│   ├── deployment.md   Azure Container Apps setup
│   └── resources/      capstone presentation guidance
├── .github/workflows/  ci.yml, cd.yml
├── Dockerfile
└── pyproject.toml
```

## Tests and CI

```bash
python -m pytest                                  # unit, security and API tests
python -m pytest tests/unit/test_inventory.py     # one file
RUN_INTEGRATION=1 python -m pytest tests/integration   # live Azure, opt-in
```

[`ci.yml`](.github/workflows/ci.yml) runs on every pull request and push to `main`:

| Job | Checks |
|---|---|
| `lint` | `ruff check src tests` |
| `test` | `pytest` on Python 3.11 |
| `security` | gitleaks secret scan, `pip-audit`, `npm audit --audit-level=high` |
| `build` | Python package, web build, Docker image with a smoke test on `/api/products` and `/` |

## Deployment

[`cd.yml`](.github/workflows/cd.yml) deploys `main` to **Azure Container Apps** after CI passes.
The image is built in Azure Container Registry, GitHub signs in to Azure with OIDC (no stored password),
and each deploy waits for approval on the `production` environment. The app reaches Foundry through
its managed identity. Setup steps: [`docs/deployment.md`](docs/deployment.md).

## Team

**Group 8: MetaMinds**, BITS Pilani Dubai × Tecoholic 2026

| Name |
|---|
| Mehul Gupta |
| Chirudeva Reddy |
| Vania Roy |
| Ankitha Gupta |

Each member records their own contribution in `docs/contributions/<name>.md`.

<sub>Diagram sources: [`docs/readme/build_readme_svgs.py`](docs/readme/build_readme_svgs.py) builds the
animated SVGs in this README. The original archify diagram is in [`docs/diagrams/`](docs/diagrams).</sub>
