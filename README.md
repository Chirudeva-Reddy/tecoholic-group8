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
    participant T as Tools + BM25 retrieval
    participant G as Injection screen
    participant F as Microsoft Foundry
    P->>W: Product, delay, question (EN or AR)
    W->>A: POST /api/evidence
    A->>T: Stock cover, suppliers, UAE benchmarks, passages
    T-->>A: Numbers and page citations
    A->>G: Screen passages
    G-->>W: Evidence card (numbers + safe excerpts)
    P->>W: Ask for a recovery plan
    W->>A: POST /api/plan
    A->>F: Safe evidence + tool numbers
    F-->>A: Draft plan
    A->>A: Reject unknown or missing citations
    A-->>W: Cited plan
    P->>W: Approve, hold or escalate each action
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

<sub>The first four feed `/api/evidence` today. The last three are built and unit-tested and are not yet called by the API.</sub>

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

### API

| Method | Path | Returns |
|---|---|---|
| `GET` | `/api/products` | Product IDs and names from the synthetic inventory |
| `POST` | `/api/evidence` | Stock exposure, screened citations, supplier candidates, and UAE tariff, port, Ramadan and clearance figures |
| `POST` | `/api/plan` | A cited recovery plan in `en` or `ar` (needs Foundry) |

## Evaluation

```bash
python -m supplychain_copilot.evaluation.local_baseline
```

| Dataset | Scenarios | Quality | Safety | Mean latency | Model cost |
|---|:-:|:-:|:-:|:-:|:-:|
| [`local_baseline.json`](eval/datasets/local_baseline.json) | 3 | 3/3 | 3/3 | ~180 ms | $0 |
| [`uae_disruptions.json`](eval/datasets/uae_disruptions.json) | 7 | 7/7 | 7/7 | ~185 ms | $0 |

<sub>Run on 11 Dec 2026 on a cloud container. These runs check the tools and retrieval only (no model call),
so the cost is $0. Latency depends on the machine. UAE scenarios cover a JAFZA customs hold, Jebel Ali
congestion, a Hormuz closure and Ramadan demand. Raw outputs go to `eval/results/`, which is gitignored.</sub>

## Guardrails and data

| Rule | How the code enforces it |
|---|---|
| Numbers come from tools | The prompt passes tool results and tells the model not to recalculate. Tools have unit tests. |
| Cite or say nothing | `respond.py` rejects unknown citations, and the model must say when the excerpts do not cover a question. |
| Retrieved text is untrusted | `screen_passages` drops injection patterns. Covered by [`tests/security`](tests/security). |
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
│   ├── api/            web.py: FastAPI app, /api/* routes, serves web/dist
│   ├── agent/          workflow.py (evidence), respond.py (Foundry plan + citation check),
│   │                   chat.py, sourcing.py, demo.py (CLI entry points)
│   ├── tools/          deterministic tools: inventory, suppliers, UAE benchmarks,
│   │                   landed cost, corridors, working calendar, contract impact
│   ├── rag/            documents.py (PDF pages), retrieval.py (BM25, Arabic terms)
│   ├── guardrails/     injection.py: prompt-injection screen
│   ├── llm/            foundry.py: the only place a model client is created
│   ├── observability/  tracing.py: OpenTelemetry → Azure Monitor
│   └── evaluation/     local_baseline.py: quality, safety, latency, cost
├── web/                React 19 + Vite workspace (EN/AR), built to web/dist
├── data/
│   ├── policies/       policies.pdf, uae_import_operations_guidance.pdf
│   ├── contracts/      contract.pdf
│   ├── synthetic/      inventory, suppliers, ports, corridors, GCC calendar
│   └── public/         World Bank LPI, trade and tariff CSVs
├── eval/datasets/      local_baseline.json, uae_disruptions.json
├── tests/
│   ├── unit/           tools, retrieval, workflow, API
│   ├── security/       prompt-injection tests
│   └── integration/    live Azure tests (opt-in, RUN_INTEGRATION=1)
├── scripts/            Foundry check, public data fetch, guidance PDF build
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
python -m pytest                                  # unit + security tests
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
