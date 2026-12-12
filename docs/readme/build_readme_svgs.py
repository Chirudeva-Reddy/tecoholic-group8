"""Build the animated SVGs used by README.md.

Run from the repository root:  python docs/readme/build_readme_svgs.py

The SVGs use only inline CSS and SMIL animation (no scripts, no web fonts),
so GitHub renders and animates them inside <img> tags.
"""

from pathlib import Path

OUT = Path(__file__).resolve().parent

BG = "#0B1D22"
PANEL = "#11292F"
LINE = "#2B4A50"
TEXT = "#FFFFFF"
MUTED = "#A9BEC0"
TEAL = "#3CC6B8"
AMBER = "#F3A847"
ROSE = "#E9798A"
VIOLET = "#9C8CF0"
FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

REDUCED = "@media (prefers-reduced-motion: reduce) { * { animation: none !important; } }"


def write(name: str, svg: str) -> None:
    (OUT / name).write_text(svg.strip() + "\n", encoding="utf-8")
    print(f"wrote docs/readme/{name}")


# --------------------------------------------------------------------------- hero
def hero() -> str:
    route = "M800 250 C870 130 980 96 1090 120 S1210 200 1248 150"
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 300" width="1280" height="300" role="img" aria-labelledby="t d">
  <title id="t">Masar: Dubai supply-chain disruption copilot</title>
  <desc id="d">Masar computes the impact of a shipment delay with tested tools, cites the governing policy and contract pages, and drafts a recovery plan for a planner to approve.</desc>
  <style>
    .title {{ font: 700 72px {FONT}; fill: {TEXT}; letter-spacing: 1px; }}
    .ar {{ font: 700 54px 'Geeza Pro', 'Segoe UI', Tahoma, Arial, sans-serif; fill: {AMBER}; }}
    .sub {{ font: 400 24px {FONT}; fill: {MUTED}; }}
    .tag {{ font: 600 15px {FONT}; fill: {TEAL}; letter-spacing: 2px; }}
    .route {{ fill: none; stroke: {AMBER}; stroke-width: 3; stroke-dasharray: 10 10; animation: flow 1.6s linear infinite; }}
    .route-base {{ fill: none; stroke: {LINE}; stroke-width: 3; }}
    .ring {{ fill: none; stroke: {TEAL}; stroke-width: 2; transform-box: fill-box; transform-origin: center; animation: ping 2.4s ease-out infinite; }}
    
    @keyframes flow {{ to {{ stroke-dashoffset: -40; }} }}
    @keyframes ping {{ 0% {{ transform: scale(.6); opacity: 1; }} 100% {{ transform: scale(2.6); opacity: 0; }} }}
    {REDUCED}
  </style>
  <rect width="1280" height="300" rx="18" fill="{BG}"/>
  <g opacity=".35" stroke="{LINE}">
    {''.join(f'<path d="M{x} 0V300"/>' for x in range(40, 1280, 40))}
    {''.join(f'<path d="M0 {y}H1280"/>' for y in range(20, 300, 40))}
  </g>
  <text class="tag" x="64" y="78">GROUP 8 · METAMINDS · BITS PILANI DUBAI × TECOHOLIC</text>
  <text class="title" x="60" y="160">Masar <tspan class="ar" dx="10">مسار</tspan></text>
  <text class="sub" x="64" y="208">A disruption copilot for Dubai logistics planners.</text>
  <text class="sub" x="64" y="242">Tools do the maths. Sources are cited. A person approves.</text>
  <path class="route-base" d="{route}"/>
  <path class="route" d="{route}"/>
  <path d="M800 250 C840 296 900 290 940 268" fill="none" stroke="{TEAL}" stroke-width="3" stroke-dasharray="10 10" opacity=".9">
    <animate attributeName="stroke-dashoffset" from="0" to="-40" dur="1.6s" repeatCount="indefinite"/>
  </path>
  <circle cx="800" cy="250" r="7" fill="{AMBER}"/><circle class="ring" cx="800" cy="250" r="7"/>
  <circle cx="1090" cy="120" r="6" fill="{TEAL}"/><circle class="ring" cx="1090" cy="120" r="6" style="animation-delay:.8s"/>
  <circle cx="940" cy="268" r="6" fill="{TEAL}"/><circle class="ring" cx="940" cy="268" r="6" style="animation-delay:1.6s"/>
  <circle r="6" fill="{TEXT}">
    <animateMotion dur="5s" repeatCount="indefinite" keyPoints="1;0" keyTimes="0;1" calcMode="linear" path="{route}"/>
  </circle>
  <text x="770" y="284" style="font: 600 14px {FONT}; fill: {AMBER};">Jebel Ali</text>
  <text x="1036" y="98" style="font: 600 14px {FONT}; fill: {MUTED};">Strait of Hormuz</text>
  <text x="954" y="290" style="font: 600 14px {FONT}; fill: {MUTED};">DWC sea-air</text>
</svg>"""


# ---------------------------------------------------------------- architecture
W, H = 184, 66  # box size
C0, C1, C2, C3, C4, C5 = 30, 290, 550, 810, 1070, 1330
R0, R1, R2, R3 = 54, 214, 374, 534

BOXES = {
    # id: (x, y, title, subtitle, colour, width)
    "signoff": (C0, R0, "Review and brief", "Per action, PDF EN / AR", TEAL, W),
    "store": (C3, R0, "Decision records", "SQLite: snapshot, plan", VIOLET, W),
    "bplanner": (C4, R0, "Bounded planner", "Checks numbers, citations", TEAL, W),
    "foundry": (C5, R0, "Microsoft Foundry", "Model and embeddings", AMBER, W),
    "planner": (C0, R1, "Planner", "Web workspace, EN / AR", MUTED, W),
    "api": (C1, R1, "FastAPI service", "/api/decisions, /api/chat", TEAL, W),
    "snapshot": (C2, R1, "Decision snapshot", "Runs every tool once", TEAL, W),
    "retrieval": (C3, R1, "Retrieval", "BM25 or Azure hybrid", TEAL, W),
    "screen": (C4, R1, "Injection screen", "Local check first", ROSE, W),
    "shields": (C5, R1, "Prompt Shields", "Azure AI Content Safety", ROSE, W),
    "data": (C1, R2, "Synthetic + public data", "xlsx, csv files", VIOLET, W),
    "tools": (C2, R2, "Tools", "Stock, ports, tariff, days", TEAL, W),
    "pdfs": (C3, R2, "Policy + contract PDFs", "data/policies, contracts", VIOLET, W),
    "search": (C5, R2, "Azure AI Search", "Hybrid index", AMBER, W),
    "insights": (C5, R3, "Application Insights", "Metadata-only spans", AMBER, W),
}


def cx(b: str) -> float:
    return BOXES[b][0] + BOXES[b][5] / 2


def cy(b: str) -> float:
    return BOXES[b][1] + H / 2


def left(b: str) -> float:
    return BOXES[b][0]


def right(b: str) -> float:
    return BOXES[b][0] + BOXES[b][5]


def top(b: str) -> float:
    return BOXES[b][1]


def bottom(b: str) -> float:
    return BOXES[b][1] + H


def mid(a: str, b: str) -> float:
    return (right(a) + left(b)) / 2


UP = cy("store") + 14  # snapshot -> store enters here
BACK = cy("store") - 14  # store -> sign-off leaves here
SEARCH_X = right("retrieval") + 14
SPANS_X = left("api") - 14

# (path, [(label, x, y, anchor)], colour)
EDGES = [
    (f"M{right('planner')} {cy('planner')}H{left('api') - 4}", [("POST", mid("planner", "api"), cy("api") - 10, "middle")], TEAL),
    (f"M{right('api')} {cy('api')}H{left('snapshot') - 4}", [("facts", mid("api", "snapshot"), cy("api") - 10, "middle")], MUTED),
    (f"M{right('snapshot')} {cy('snapshot')}H{left('retrieval') - 4}", [("question", mid("snapshot", "retrieval"), cy("api") - 10, "middle")], MUTED),
    (f"M{right('retrieval')} {cy('retrieval') - 12}H{left('screen') - 4}", [("passages", mid("retrieval", "screen"), cy("api") - 22, "middle")], MUTED),
    (f"M{right('screen')} {cy('screen')}H{left('shields') - 4}", [("opt-in", mid("screen", "shields"), cy("api") - 10, "middle")], ROSE),
    (f"M{cx('snapshot')} {bottom('snapshot')}V{top('tools') - 4}", [("stock, ETA", cx("tools") + 8, top("tools") - 26, "start")], MUTED),
    (f"M{left('tools')} {cy('tools')}H{right('data') + 4}", [("read", mid("data", "tools"), cy("tools") - 10, "middle")], MUTED),
    (f"M{cx('retrieval')} {bottom('retrieval')}V{top('pdfs') - 4}", [("BM25", cx("pdfs") + 8, top("pdfs") - 26, "start")], MUTED),
    (f"M{right('retrieval')} {cy('retrieval') + 14}H{SEARCH_X}V{cy('search')}H{left('search') - 4}", [("opt-in", SEARCH_X + 8, top("pdfs") - 26, "start")], AMBER),
    (f"M{cx('snapshot')} {top('snapshot')}V{UP}H{left('store') - 4}", [("save", cx("snapshot") + 8, top("snapshot") - 40, "start")], MUTED),
    (f"M{right('store')} {cy('store')}H{left('bplanner') - 4}", [("snapshot", mid("store", "bplanner"), cy("store") - 10, "middle")], MUTED),
    (f"M{right('bplanner')} {cy('bplanner')}H{left('foundry') - 4}", [("tool calls", mid("bplanner", "foundry"), cy("store") - 10, "middle")], AMBER),
    (f"M{left('store')} {BACK}H{right('signoff') + 4}", [("checked plan", mid("signoff", "store") - 120, BACK - 10, "middle")], TEAL),
    (f"M{left('api')} {cy('api') + 20}H{SPANS_X}V{cy('insights')}H{left('insights') - 4}", [("spans", SPANS_X + 8, cy("insights") - 10, "start")], AMBER),
]

BADGES = {
    1: (mid("planner", "api"), cy("planner") + 20),
    2: (mid("api", "snapshot"), cy("api") + 20),
    3: (mid("snapshot", "retrieval"), cy("api") + 20),
    4: (mid("retrieval", "screen") + 16, cy("api") + 22),
    5: (cx("snapshot") - 22, (UP + top("snapshot")) / 2),
    6: (mid("bplanner", "foundry"), cy("store") + 22),
    7: (mid("signoff", "store") - 120, BACK + 20),
}

TOUR = (
    f"M{cx('planner')} {cy('planner')}H{cx('snapshot')}V{UP}H{cx('foundry')}"
    f"V{BACK}H{cx('signoff')}"
)


def box(key: str, i: int) -> str:
    x, y, title, sub, colour, w = BOXES[key]
    return f"""
  <g>
    <rect x="{x}" y="{y}" width="{w}" height="{H}" rx="10" fill="{PANEL}" stroke="{colour}" stroke-width="1.6"/>
    <text x="{x + w / 2}" y="{y + 29}" class="bt">{title}</text>
    <text x="{x + w / 2}" y="{y + 50}" class="bs">{sub}</text>
  </g>"""


def edge(path: str, labels: list[tuple[str, float, float, str]], colour: str) -> str:
    out = f'\n  <path d="{path}" class="wire" stroke="{colour}" marker-end="url(#arrow)"/>'
    out += f'\n  <path d="{path}" class="pulse" stroke="{colour}"/>'
    for text, x, y, anchor in labels:
        out += f'\n  <text x="{x}" y="{y}" class="el" text-anchor="{anchor}">{text}</text>'
    return out


def badge(n: int, x: float, y: float) -> str:
    return (f'\n  <circle cx="{x}" cy="{y}" r="12" fill="{AMBER}" stroke="{BG}" stroke-width="3"/>'
            f'<text x="{x}" y="{y + 5}" class="num">{n}</text>')


def architecture() -> str:
    vw = right("foundry") + 30
    parts = [
        f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw} 720" width="{vw}" height="720" role="img" aria-labelledby="t d">
  <title id="t">Masar architecture</title>
  <desc id="d">The planner posts a decision to the FastAPI service on Azure Container Apps. The decision snapshot runs the deterministic tools and retrieval (local BM25, or Azure AI Search when enabled), screens passages locally and with Prompt Shields when enabled, and saves the snapshot. The bounded planner reads the snapshot through allowlisted tools and calls Microsoft Foundry; plans with new numbers or unread citations are rejected. The planner reviews each action and exports a PDF brief. Metadata-only spans go to Application Insights.</desc>
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M0 0L10 5L0 10z" fill="{MUTED}"/>
    </marker>
  </defs>
  <style>
    .bt {{ font: 600 16px {FONT}; fill: {TEXT}; text-anchor: middle; }}
    .bs {{ font: 400 12px {MONO}; fill: {MUTED}; text-anchor: middle; }}
    .el {{ font: 500 12px {MONO}; fill: {MUTED}; }}
    .num {{ font: 700 13px {FONT}; fill: {BG}; text-anchor: middle; }}
    .zone {{ font: 600 13px {FONT}; letter-spacing: 1.5px; }}
    .wire {{ fill: none; stroke-width: 1.6; opacity: .55; }}
    .pulse {{ fill: none; stroke-width: 2.4; stroke-dasharray: 6 14; animation: flow 1.2s linear infinite; }}
    
    @keyframes flow {{ to {{ stroke-dashoffset: -40; }} }}
    {REDUCED}
  </style>
  <rect width="{vw}" height="720" rx="18" fill="{BG}"/>
  <rect x="16" y="18" width="{W + 28}" height="{bottom('planner') + 24 - 18}" rx="14" fill="none" stroke="{LINE}" stroke-width="1.5" stroke-dasharray="5 5"/>
  <text x="32" y="40" class="zone" fill="{MUTED}">BROWSER</text>
  <rect x="{C1 - 20}" y="18" width="{right('screen') + 20 - (C1 - 20)}" height="{bottom('data') + 26 - 18}" rx="14" fill="#0F2429" stroke="{AMBER}" stroke-opacity=".45"/>
  <text x="{C1 - 2}" y="40" class="zone" fill="{AMBER}">AZURE CONTAINER APPS · MASAR API</text>
  <rect x="{C5 - 16}" y="18" width="{W + 32}" height="{bottom('insights') + 26 - 18}" rx="14" fill="none" stroke="{AMBER}" stroke-dasharray="5 5" stroke-opacity=".7"/>
  <text x="{C5 + W / 2}" y="40" class="zone" fill="{AMBER}" text-anchor="middle">AZURE SERVICES</text>""",
    ]
    for e in EDGES:
        parts.append(edge(*e))
    for i, key in enumerate(BOXES):
        parts.append(box(key, i))
    for n, (x, y) in BADGES.items():
        parts.append(badge(n, x, y))
    parts.append(f"""
  <circle r="7" fill="{AMBER}" opacity=".95">
    <animateMotion dur="9s" repeatCount="indefinite" path="{TOUR}"/>
  </circle>
  <g transform="translate(32 666)" style="font: 500 13px {FONT}; fill: {MUTED};">
    <rect width="14" height="14" rx="3" fill="{PANEL}" stroke="{TEAL}"/><text x="22" y="12">App and tools</text>
    <rect x="150" width="14" height="14" rx="3" fill="{PANEL}" stroke="{ROSE}"/><text x="172" y="12">Guardrail</text>
    <rect x="270" width="14" height="14" rx="3" fill="{PANEL}" stroke="{VIOLET}"/><text x="292" y="12">Data in the repo</text>
    <rect x="420" width="14" height="14" rx="3" fill="{PANEL}" stroke="{AMBER}"/><text x="442" y="12">Azure service</text>
    <circle cx="657" cy="7" r="10" fill="{AMBER}"/><text x="657" y="12" class="num">1</text><text x="676" y="12">Request order (see "How a request flows")</text>
  </g>
</svg>""")
    return "".join(parts)


# ------------------------------------------------------------- worked example
def stock_runway() -> str:
    # PRD-001 Pet Food: 145 units, 32 units/day, shipment 5 days late (synthetic data).
    x0, x1 = 80, 960  # day 0 .. day 5
    day = (x1 - x0) / 5
    stockout_x = x0 + day * 145 / 32
    ticks = "".join(
        f'<path d="M{x0 + day * d} 186v10" stroke="{MUTED}"/>'
        f'<text x="{x0 + day * d}" y="216" class="tick">day {d}</text>' for d in range(6)
    )
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 300" width="1120" height="300" role="img" aria-labelledby="t d">
  <title id="t">Worked example: stock runs out before the delayed shipment arrives</title>
  <desc id="d">Pet Food, PRD-001, synthetic data. 145 units in stock, 32 units sold per day, shipment 5 days late. Stock lasts 4.53 days, so 15 units are short when the shipment arrives.</desc>
  <style>
    .h {{ font: 600 20px {FONT}; fill: {TEXT}; }}
    .s {{ font: 400 14px {FONT}; fill: {MUTED}; }}
    .tick {{ font: 400 12px {MONO}; fill: {MUTED}; text-anchor: middle; }}
    .k {{ font: 700 15px {FONT}; }}
    .cursor {{ animation: walk 6s linear infinite; }}
    .gap {{ animation: blink 1.5s ease-in-out infinite alternate; }}
    @keyframes walk {{ 0% {{ transform: translateX(0); }} 85%,100% {{ transform: translateX({x1 - x0}px); }} }}
    @keyframes blink {{ from {{ opacity: .2; }} to {{ opacity: .5; }} }}
    {REDUCED}
  </style>
  <rect width="1120" height="300" rx="18" fill="{BG}"/>
  <text x="80" y="48" class="h">Worked example · Pet Food (PRD-001), shipment 5 days late</text>
  <text x="80" y="74" class="s">145 units in stock, 32 units sold per day. Synthetic data. Numbers from tools/inventory.py, not from the model.</text>
  <rect x="{x0}" y="112" width="{x1 - x0}" height="62" rx="8" fill="{PANEL}" stroke="{LINE}"/>
  <rect x="{x0}" y="112" width="{stockout_x - x0:.1f}" height="62" rx="8" fill="{TEAL}" opacity=".85"/>
  <rect class="gap" x="{stockout_x:.1f}" y="112" width="{x1 - stockout_x:.1f}" height="62" fill="{ROSE}" opacity=".35"/>
  <path d="M{stockout_x:.1f} 100V186" stroke="{ROSE}" stroke-width="2" stroke-dasharray="4 4"/>
  <path d="M{x1} 100V186" stroke="{AMBER}" stroke-width="3"/>
  {ticks}
  <path class="cursor" d="M{x0} 106V180" stroke="{TEXT}" stroke-width="3" stroke-linecap="round"/>
  <text x="{stockout_x - 8:.1f}" y="96" class="k" fill="{ROSE}" text-anchor="end">stock-out at 4.53 days</text>
  <text x="{x1 + 12}" y="138" class="k" fill="{AMBER}">shipment</text><text x="{x1 + 12}" y="158" class="k" fill="{AMBER}">arrives</text>
  <text x="80" y="258" class="k" fill="{TEXT}">4.53 days of cover · 0 units at arrival · <tspan fill="{ROSE}">15 units short</tspan> · cites [contract.pdf, p. 7]</text>
</svg>"""


# ------------------------------------------------------------------ route map
def route_map() -> str:
    # Geometry copied from web/components/CorridorTopology.tsx (illustrative, not to scale).
    inbound = "M655 150 Q605 109 548 119 C444 114 361 189 335 275"
    alternatives = ["M548 119 Q591 173 548 265", "M335 275 Q267 267 239 341", "M335 275 Q347 304 373 310"]
    hubs = [
        ("Strait of Hormuz", 548, 119, 470, 88, TEAL),
        ("Jebel Ali", 335, 275, 262, 251, AMBER),
        ("Khalifa Port", 239, 341, 130, 317, TEAL),
        ("Khor Fakkan", 548, 265, 520, 301, TEAL),
        ("DWC sea-air", 373, 310, 386, 354, TEAL),
    ]
    alt_paths = "".join(
        f'<path d="{d}" class="alt" />'
        for i, d in enumerate(alternatives)
    )
    hub_marks = "".join(
        f'<circle cx="{x}" cy="{y}" r="10" class="ring" stroke="{c}" style="animation-delay:{i * .4:.1f}s"/>'
        f'<circle cx="{x}" cy="{y}" r="5" fill="{c}"/>'
        f'<text x="{lx}" y="{ly}" class="hub">{name}</text>'
        for i, (name, x, y, lx, ly, c) in enumerate(hubs)
    )
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 450" width="680" height="450" role="img" aria-labelledby="t d">
  <title id="t">Gulf supply routes</title>
  <desc id="d">Illustrative map. The inbound corridor passes the Strait of Hormuz to Jebel Ali. Recovery routes go to Khalifa Port, Khor Fakkan and sea-air via DWC.</desc>
  <defs>
    <pattern id="grid" width="34" height="34" patternUnits="userSpaceOnUse">
      <path d="M34 0H0V34" fill="none" stroke="#43626a" stroke-width="1" opacity=".42"/>
    </pattern>
  </defs>
  <style>
    .land {{ fill: #1E3A40; stroke: #4A6A70; stroke-width: 1; }}
    .hub {{ font: 600 15px {FONT}; fill: {TEXT}; }}
    .water {{ font: 600 14px {FONT}; fill: {MUTED}; letter-spacing: 4px; }}
    .legend {{ font: 500 12px {FONT}; fill: {MUTED}; }}
    .in, .alt {{ fill: none; stroke-width: 3; stroke-linecap: round; }}
    .in {{ stroke: {AMBER}; }}
    .alt {{ stroke: {TEAL}; }}
    .flow {{ fill: none; stroke: {BG}; stroke-width: 1.6; stroke-dasharray: 5 9; animation: march 1s linear infinite; }}
    .ring {{ fill: none; stroke-width: 1.6; transform-box: fill-box; transform-origin: center; animation: ping 2.4s ease-out infinite; }}
    @keyframes march {{ to {{ stroke-dashoffset: -28; }} }}
    @keyframes ping {{ 0% {{ transform: scale(.7); opacity: 1; }} 100% {{ transform: scale(2.4); opacity: 0; }} }}
    {REDUCED}
  </style>
  <rect width="680" height="450" rx="16" fill="#102832"/>
  <rect width="680" height="415" fill="url(#grid)"/>
  <path class="land" d="M0 0H680V78L642 63 614 60 581 77 548 97 520 96 502 85 475 86 438 71 410 67 382 60 354 61 317 51 292 48 257 34 216 23 188 8 155 0Z"/>
  <path class="land" d="M0 375 64 367 98 353 133 373 169 370 197 352 222 350 239 341 263 316 285 311 307 286 335 275 355 249 380 235 393 213 421 198 444 166 468 165 484 146 515 129 536 138 529 166 517 184 525 205 522 228 538 244 548 265 551 298 582 318 602 344 668 382 680 400V415H0Z"/>
  <path class="land" d="M466 133l13-5 18 4-14 7-17 2zM287 291l13-11 9 0-8 11zM194 335l13-5 5 4-8 7z"/>
  <g fill="none" stroke="#43626a" opacity=".5"><circle cx="335" cy="275" r="68"/><circle cx="335" cy="275" r="120"/><circle cx="335" cy="275" r="173"/></g>
  <text x="170" y="173" class="water">THE GULF</text>
  <path d="{inbound}" class="in"/>
  {alt_paths}
  <path d="{inbound}" class="flow"/>
  {''.join(f'<path d="{d}" class="flow"/>' for d in alternatives)}
  {hub_marks}
  <circle r="5" fill="{TEXT}"><animateMotion dur="4s" repeatCount="indefinite" path="{inbound}"/></circle>
  <rect y="415" width="680" height="35" fill="{BG}"/>
  <path d="M20 433h24" stroke="{AMBER}" stroke-width="3" stroke-dasharray="6 4"/><text x="52" y="437" class="legend">Inbound corridor</text>
  <path d="M170 433h24" stroke="{TEAL}" stroke-width="3" stroke-dasharray="6 4"/><text x="202" y="437" class="legend">Recovery routes</text>
  <text x="660" y="437" class="legend" text-anchor="end">Illustrative map, not to scale</text>
</svg>"""


if __name__ == "__main__":
    write("hero.svg", hero())
    write("architecture.svg", architecture())
    write("stock-runway.svg", stock_runway())
    write("gulf-routes.svg", route_map())
