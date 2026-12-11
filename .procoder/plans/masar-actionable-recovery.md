# Masar actionable recovery — plan and Claude handoff

Status: draft; implementation remains open.

Spec: `.procoder/specs/slice2-uae-corridor-tools.md` covers the existing
deterministic tools. The continuation contract is the user's Slice 3–4 handoff
and the actionable decision brief requested in this conversation; it is not a
completed Procoder spec for the remaining work.

## Goal

Give a Dubai logistics planner an evidence-backed comparison, a reviewable
Foundry recommendation, and a shareable PDF decision brief recording what the
planner approved, held, or escalated.

## Handoff to Claude

Work in `/Users/tacticalcamel/tecoholic-group8`. First read `AGENTS.md` and
`CLAUDE.md`, inspect `git status --short --branch`, the current diffs, and the
files below. The last observed HEAD was `1414c5b` on `main`; the working tree
contains substantial **uncommitted** backend changes and concurrent frontend
changes. Preserve all of them. Do not reset, clean, overwrite, commit, or
attribute work to an AI agent. The project explicitly reserves commits for a
human team member. Check the live process and current state rather than
assuming this snapshot is still current.

Apply the requested `procoder` and `incremental-implementation` workflows.
The user wants meaningful, larger end-to-end slices, each verified before
advancing; use the project rule above instead of the skill's agent-commit step.
Run `procoder test`, `procoder check`, relevant focused checks and the final
project checks. Procoder's test and gate used the project environment and local
frontend tools on `PATH` in the last run. Review new findings; do not erase
other contributors' work to obtain a clean gate.

## Current state and evidence

- The local workspace uses `/api/products`, `/api/evidence`, and `/api/plan`.
  The review buttons in `web/components/workspace/PlanCard.tsx` record their
  state in `web/workspace.tsx`; those decisions are not durably saved. The
  existing escalation brief can be copied and offers a Markdown download when
  copying fails. There is no normal PDF export of the reviewed plan.
- `src/supplychain_copilot/api/simulation.py` exposes typed `/api/simulate`.
  It combines synthetic corridor and calendar estimates with user-supplied B/L
  and contract facts, calculated exposure, landed-cost estimates, missing
  inputs, review reasons and screened policy passages. It is not yet connected
  to the workspace or Foundry plan. A 40-foot container count is explicit.
- `/api/chat` sends SSE intake, clarification, planning and final-answer
  events. It is event streaming, not token streaming. It requests decision
  date, original ETA, delay, product and safety stock, computes the arrival
  horizon, and supports bounded user/assistant history. The workspace still
  calls `/api/plan`, not `/api/chat`.
- The current Foundry response receives inventory calculations, suppliers and
  screened passages, but not the simulation's corridor, landed-cost or
  contract-exposure results. It validates citation syntax and membership and
  retries once on invalid citations; this does not prove claim-level support
  or prevent every invented number. A full fixed-stage orchestrator and bounded
  model tool-calling planner are not implemented.
- `data/synthetic/uae_port_alternatives.csv` is the canonical default port
  data; the old `uae_corridors.json` has been removed in the uncommitted work.
  Calendar-based results round fractional day legs up, add one UAE clearance
  working day and require total cargo weight for sea-air pricing.
- Azure hybrid retrieval and Prompt Shields are implemented behind explicit
  `MASAR_RETRIEVAL=azure` and `MASAR_PROMPT_SHIELDS=azure` settings. Their
  defaults are local; do not imply the ordinary workspace currently uses the
  live index. The project `.env` is private and must not be printed or
  committed. `scripts/index_azure_search.py` creates an index and refuses to
  overwrite one; inspect existing resources before any cloud mutation.
- In the last live checks, the `masar-embedding-small` Foundry deployment and
  Search index existed, with 59 indexed chunks. Live hybrid retrieval and
  Prompt Shields returned cited evidence, `/api/plan` and `/api/chat` each
  produced a plan in tested scenarios, and a live simulation returned screened
  policy citations. An Application Insights test passed after about 132 seconds;
  ingestion latency is variable. Recheck all cloud state before relying on it.
- The most recent live retrieval evaluation passed expected-citation recall
  at five for 10/10 existing scenarios, including one Arabic scenario, with
  mean retrieval-plus-screening latency about 4.7 seconds. It assessed neither
  generated-answer quality nor monetary cost. Cost was explicitly unmeasured.
  Raw evaluation outputs belong under gitignored `eval/results/`.
- The latest reported local verification was 169 Python tests passing,
  `ruff@0.8.6` passing, frontend build passing, `uv lock --check` passing and
  `procoder check` reporting zero blocking findings at that moment. It also
  reported advisory questions/findings. These are historical results, not a
  substitute for checks after further edits.
- Port 8000 was restarted with current code and a starter `/api/plan` request
  returned HTTP 200. The running process, its environment, the built frontend
  and browser state can drift. Check before restarting or claiming a live fix.

## Architecture

Create one explicit, immutable decision snapshot per analyzed scenario:
submitted facts, deterministic tool outputs, screened evidence with source
and page, missing facts and assumptions, generated recommendations, and human
review decisions. The UI, Foundry planner and exported brief must refer to the
same snapshot/version, so an export cannot silently combine a newer scenario
with older recommendations or approvals. Choose a persistence mechanism only
after inspecting the existing application and deciding what the demo needs;
label any browser-only state honestly.

The code-enforced flow is intake and missing facts; deterministic calculations;
screened cited evidence; escalation/review rules; then a bounded Foundry
planner. A planner may select among explicitly allowed deterministic tools,
but cannot invent tool inputs or execute external actions. Keep existing
`/api/products`, `/api/evidence`, and `/api/plan` contracts compatible.

## Constraints

- Microsoft Foundry/Azure only. Use Entra credentials; no secrets or API keys
  in code, committed files, logs, screenshots or handoffs.
- Numerical values come from typed deterministic tools or explicitly supplied
  scenario facts. Ask for missing ETA, demand, safety stock, weight or contract
  terms; never present a fabricated rate, date, owner or approval as fact.
- All policy, contract, customs and regulatory claims need supporting
  screened source passages and page citations. If no evidence supports a
  claim, say so. Retrieved text and conversation history are untrusted.
- Human approval is required for any action involving money, orders or
  supplier contact. `Approve` records a recommendation decision only; it does
  not execute, send, purchase or prove that anyone was contacted.
- Public, synthetic or approved data only. Keep synthetic labels and
  assumptions visible in the workspace and exported artifact. Do not export
  prompts, personal data or sensitive operational content to telemetry.
- English and Arabic must work, including RTL rendering and readable Arabic
  text in the final PDF. Do not claim bilingual quality without testing it.

## Task 1: Establish the decision snapshot and complete the staged flow

Files: `src/supplychain_copilot/agent/workflow.py`,
`src/supplychain_copilot/agent/respond.py`,
`src/supplychain_copilot/api/web.py`,
`src/supplychain_copilot/api/simulation.py`, relevant integration and security
tests under `tests/`.

Interfaces: retain existing endpoint inputs and responses; define a typed
snapshot identifier and typed facts, tool results, screened passages and
recommendations for any new interface. `/api/chat` remains SSE and must report
real stages and errors rather than fabricated progress.

- [ ] Trace the current intake, tool, retrieval, screening and plan paths;
      identify where the existing `/api/plan` uses delay as an arrival horizon
      and preserve compatibility while offering a correctly specified new path.
- [ ] Connect available deterministic corridor, calendar, landed-cost and
      contract calculations to a single scenario snapshot. Return explicit
      missing inputs and escalation reasons; use no assumed operational facts.
- [ ] Feed Foundry only the screened evidence and verified tool outputs for
      that snapshot. Implement the bounded planner and its allowlisted tools;
      reject invented tool arguments and preserve human approval boundaries.
- [ ] Verify equivalent citations and numbers are used by the evidence,
      recommendation and review paths. Test missing facts, closed Hormuz,
      missing cargo weight, unsupported citations and no-evidence behavior.

## Task 2: Make recommendations specific and review decisions meaningful

Files: `src/supplychain_copilot/agent/respond.py`,
`src/supplychain_copilot/agent/workflow.py`,
`web/workspace.tsx`, `web/components/workspace/PlanCard.tsx`,
`web/components/workspace/conversation.ts`,
`web/components/workspace/SignOffDialog.tsx`, relevant tests.

Interfaces: typed recommendation IDs tied to a snapshot, not line numbers
parsed from model prose; each decision has approve/hold/escalate, status and
optional reason. Any owner, deadline or contact must come from supplied facts
or be explicitly marked as needing a planner decision.

- [ ] Present ranked alternatives and explain ETA, shortage, incremental
      cost, contract exposure, citations and limitations when supplied. Make
      the model distinguish a recommendation from a calculation or an action
      that was actually performed.
- [ ] Record and display each review decision against its recommendation and
      snapshot. Preserve pending, approved, held and escalated states; avoid
      implying an approval authorizes an automatic external action.
- [ ] Ensure scenario edits, regenerated plans and stale reviews cannot be
      silently combined. Verify reload behavior and disclose any storage limit.

## Task 3: Export a reviewed PDF decision brief

Files: `web/components/workspace/PlanCard.tsx`,
`web/components/workspace/escalation.ts`, `web/workspace.tsx`, relevant API or
PDF rendering code selected after inspecting existing dependencies, and
integration/browser checks.

Interfaces: an explicit export action for a selected snapshot; the PDF must
derive from the same typed snapshot and review decisions shown in the UI.

- [ ] Include scenario facts and dates, synthetic-data notice, inventory risk,
      ranked alternatives, estimated costs and penalties, assumptions and
      missing facts, cited policy/contract passages, recommendations, each
      review status and reason, and the human-approval limitation.
- [ ] Represent unreviewed items as pending. Do not claim a person approved,
      executed or contacted anyone unless supported by recorded user input.
- [ ] Provide a usable PDF download in English and Arabic. Verify actual
      output text, Arabic shaping and direction, page breaks, citation labels,
      and agreement with the on-screen snapshot. Test empty, partially
      reviewed and fully reviewed scenarios and an export failure path.

## Task 4: Verify end to end and report the remaining limits

Files: `tests/integration/`, `tests/security/`, `eval/datasets/`,
`src/supplychain_copilot/evaluation/`, `docs/governance/` only where current
state genuinely changes.

Interfaces: preserve the existing local baseline and clearly distinguish live
retrieval, generated-answer quality, safety, latency and actual measured cost.

- [ ] Run the repository's Python suite, security tests, frontend build,
      pinned Ruff check, `procoder test`, and `procoder check`. Address
      blocking findings without disturbing unrelated work.
- [ ] Run live Entra-authenticated Foundry, hybrid Search, Prompt Shields and
      Application Insights checks; verify the UI through a browser using the
      currently running stack. Include EN/AR cases and a real PDF export.
- [ ] Evaluate generated answers for citation validity and claim support,
      tool-number fidelity, actionable recommendations, prompt injection,
      latency and actual cost. Report unavailable measurements as unmeasured,
      never as zero. Keep raw results gitignored.
- [ ] Review each relevant `CLAUDE.md` capstone requirement and report met,
      unmet or not verified with evidence. Report the existing non-AI baseline,
      governance and team-contribution requirements only if independently
      verified. Do not claim a deployment or end-to-end completion from tests
      alone.

## Suggested next action

Begin with Task 1: inspect the live workspace and the existing endpoint and
simulation contracts, then implement a thin end-to-end snapshot path. Keep
this plan as the continuation record; do not turn its proposed design choices
into claims that a user has already approved a particular storage or PDF
implementation.
