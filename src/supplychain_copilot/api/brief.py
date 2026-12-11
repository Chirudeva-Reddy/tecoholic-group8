"""Render a decision record as a PDF brief in English or Arabic."""

from __future__ import annotations

import re
from datetime import date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from fpdf import FPDF

if TYPE_CHECKING:
    from supplychain_copilot.api.decisions import DecisionRecord, Recommendation
    from supplychain_copilot.api.simulation import SimulatedOption

Language = Literal["en", "ar"]
FONTS = Path(__file__).parent / "fonts"
_ARABIC = re.compile(r"[؀-ۿ]")
_ISO_DATE = re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b")
_LIGATURES = str.maketrans(
    {"\ufb00": "ff", "\ufb01": "fi", "\ufb02": "fl", "\ufb03": "ffi", "\ufb04": "ffl"}
)
_MONTHS = (
    ("January", "يناير"),
    ("February", "فبراير"),
    ("March", "مارس"),
    ("April", "أبريل"),
    ("May", "مايو"),
    ("June", "يونيو"),
    ("July", "يوليو"),
    ("August", "أغسطس"),
    ("September", "سبتمبر"),
    ("October", "أكتوبر"),
    ("November", "نوفمبر"),
    ("December", "ديسمبر"),
)

TEXT = {
    "title": ("Masar decision brief", "موجز القرار من مسار"),
    "synthetic": (
        "Synthetic data. For planning review only.",
        "بيانات اصطناعية. لأغراض مراجعة التخطيط فقط.",
    ),
    "decision": ("Decision record", "سجل القرار"),
    "analyzed": ("Analyzed", "وقت التحليل"),
    "draft": ("Draft", "المسودة"),
    "scenario": ("Scenario", "السيناريو"),
    "product": ("Product", "المنتج"),
    "decision_date": ("Decision date", "تاريخ القرار"),
    "original_eta": ("Original port ETA", "موعد الوصول الأصلي إلى الميناء"),
    "delay": ("Reported delay (days)", "التأخير المُبلّغ عنه (بالأيام)"),
    "revised_eta": ("Revised port ETA", "موعد الوصول المعدّل إلى الميناء"),
    "hormuz": ("Strait of Hormuz", "مضيق هرمز"),
    "open": ("Open", "مفتوح"),
    "closed": ("Closed", "مغلق"),
    "containers_40ft": ("40-foot containers", "حاويات ٤٠ قدمًا"),
    "cargo_weight_kg": ("Cargo weight (kg)", "وزن الشحنة (كغ)"),
    "cif_value_aed": ("CIF value (AED)", "قيمة CIF (درهم)"),
    "clearance": ("Clearance", "التخليص"),
    "mainland": ("Mainland", "البر الرئيسي"),
    "free_zone": ("Free zone", "المنطقة الحرة"),
    "contract": ("Contract facts", "بيانات العقد"),
    "incoterm": ("Incoterm", "شرط التسليم (Incoterm)"),
    "bl_number": ("Bill of lading", "بوليصة الشحن"),
    "required_delivery": ("Required delivery", "موعد التسليم المطلوب"),
    "contract_value_aed": ("Contract value (AED)", "قيمة العقد (درهم)"),
    "grace_days": ("Grace days", "أيام السماح"),
    "penalty_rate_per_day": ("Penalty per day", "الغرامة اليومية"),
    "penalty_cap_rate": ("Penalty cap", "الحد الأقصى للغرامة"),
    "free_time_days": ("Free time (days)", "فترة السماح في الميناء (بالأيام)"),
    "demurrage_aed_per_container_day": (
        "Demurrage per container per day (AED)",
        "غرامة التأخير لكل حاوية يوميًا (درهم)",
    ),
    "disruption_cause": ("Disruption cause", "سبب الاضطراب"),
    "force_majeure_events": ("Force majeure events", "أحداث القوة القاهرة"),
    "not_provided": ("Not provided", "غير مُدخل"),
    "inventory": ("Inventory risk", "مخاطر المخزون"),
    "as_of": ("Inventory date", "تاريخ بيانات المخزون"),
    "stock": ("Current stock (units)", "المخزون الحالي (بالوحدات)"),
    "demand": ("Daily demand (units)", "الطلب اليومي (بالوحدات)"),
    "safety": ("Safety stock (units)", "مخزون الأمان (بالوحدات)"),
    "cover": ("Days of cover", "أيام تغطية المخزون"),
    "at_arrival": (
        "Stock at revised port ETA (units)",
        "المخزون عند موعد الوصول المعدّل (بالوحدات)",
    ),
    "short": (
        "Short at revised port ETA (units)",
        "العجز عند موعد الوصول المعدّل (بالوحدات)",
    ),
    "options": ("Ranked alternatives", "البدائل مرتّبة"),
    "ranking": (
        "Ranked by shortage at delivery, then route cost. Amounts in AED.",
        "مرتّبة حسب العجز عند التسليم ثم تكلفة المسار. المبالغ بالدرهم.",
    ),
    "route": ("Route", "المسار"),
    "delivered": ("Delivered", "التسليم"),
    "units_short": ("Units short", "العجز"),
    "route_cost": ("Route cost", "تكلفة المسار"),
    "demurrage": ("Demurrage", "غرامة التأخير"),
    "penalty": ("Penalty", "غرامة العقد"),
    "landed": ("Landed cost", "التكلفة الواصلة"),
    "unavailable": (
        "Unavailable: inside the closed strait",
        "غير متاح: داخل المضيق المغلق",
    ),
    "unknown": ("Needs facts", "بيانات ناقصة"),
    "recommendations": (
        "Recommendations and planner review",
        "التوصيات ومراجعة المخطّط",
    ),
    "ai": (
        "Drafted by a model in Microsoft Foundry. Dates and amounts next to each recommendation come from the calculations in this brief.",
        "أعدّها نموذج في Microsoft Foundry. التواريخ والمبالغ المذكورة بجانب كل توصية مأخوذة من الحسابات الواردة في هذا الموجز.",
    ),
    "no_plan": (
        "No recommendations have been drafted.",
        "لم تُعدّ أي توصيات.",
    ),
    "why": ("Why", "السبب"),
    "sources": ("Sources", "المصادر"),
    "no_source": (
        "No source cited. Check any policy, contract or customs statement before acting.",
        "لا يوجد مصدر. تحقّق من أي عبارة تتعلّق بسياسة أو عقد أو جمارك قبل التنفيذ.",
    ),
    "owner": (
        "Owner and deadline: planner to decide",
        "المسؤول والموعد النهائي: يحدّدهما المخطّط",
    ),
    "status": ("Review", "المراجعة"),
    "pending": ("Pending review", "بانتظار المراجعة"),
    "approve": ("Approved for manual execution", "معتمد للتنفيذ اليدوي"),
    "hold": ("On hold", "معلّق"),
    "escalate": ("Escalated for review", "مصعّد للمراجعة"),
    "reason": ("Reason", "سبب القرار"),
    "attention": ("Needs human review", "يحتاج إلى مراجعة بشرية"),
    "inventory_shortage": ("Stock shortage", "عجز في المخزون"),
    "contract_penalty": ("Contract penalty", "غرامة تعاقدية"),
    "force_majeure": ("Possible force majeure", "احتمال قوة قاهرة"),
    "destination_charges_payer": (
        "Who pays destination charges",
        "الطرف الذي يتحمّل رسوم الوجهة",
    ),
    "no_policy_evidence": (
        "No policy or contract passage found",
        "لم يُعثر على مقتطف من سياسة أو عقد",
    ),
    "excluded_passages": (
        "Unsafe passages were excluded",
        "استُبعدت مقتطفات غير آمنة",
    ),
    "missing": ("Missing facts", "البيانات الناقصة"),
    "none": ("None", "لا يوجد"),
    "assumptions": ("Assumptions", "الافتراضات"),
    "passages": ("Policy and contract passages", "مقتطفات من السياسات والعقود"),
    "original_language": (
        "Passages are quoted in their original language.",
        "تُعرض المقتطفات بلغتها الأصلية.",
    ),
    "limits": ("Limits of this brief", "حدود هذا الموجز"),
    "limit_text": (
        "Masar advises. An approval records a planner's decision and does not place an order, spend money or contact anyone. Reviewer identity is not verified.",
        "يقدّم مسار التوصيات. يسجّل الاعتماد قرار المخطّط ولا يُنشئ طلبًا ولا ينفق مالًا ولا يتواصل مع أي جهة. لا يتم التحقّق من هوية المراجع.",
    ),
    "page": ("Page", "صفحة"),
}
OPTION_NAMES_AR = {
    "jebel_ali_wait": "ميناء جبل علي",
    "khalifa": "ميناء خليفة",
    "khor_fakkan": "ميناء خورفكان",
    "fujairah": "ميناء الفجيرة",
    "dwc_sea_air": "بحري-جوي عبر مطار آل مكتوم (DWC)",
}


class _Brief(FPDF):
    def __init__(self, language: Language) -> None:
        super().__init__(format="A4")
        self.arabic = language == "ar"
        for style, weight in (("", 400), ("B", 700)):
            for family in ("latin", "arabic"):
                name = f"ibm-plex-sans-arabic-{family}-{weight}-normal.woff"
                self.add_font(family, style, FONTS / name)
        self.set_fallback_fonts(["arabic"])
        self.set_margin(16)
        self.set_auto_page_break(True, 18)
        self.set_lang("ar" if self.arabic else "en")
        self.set_title(self.t("title"))
        self.set_creator("Masar")

    def t(self, key: str) -> str:
        return TEXT[key][self.arabic]

    def footer(self) -> None:
        self.set_y(-13)
        self.line_text(f"{self.t('synthetic')} {self.t('page')} {self.page_no()}", 8)

    def day(self, value: date) -> str:
        return f"{value.day} {_MONTHS[value.month - 1][self.arabic]} {value.year}"

    def number(self, value: float) -> str:
        return f"{value:,.2f}".rstrip("0").rstrip(".")

    def line_text(self, text: str, size: float = 10, style: str = "") -> None:
        """Write a wrapped paragraph in the direction of its own text."""
        # The PDF sources use ligature characters that the font subset lacks.
        text = text.translate(_LIGATURES)
        rtl = bool(_ARABIC.search(text))
        if rtl:
            # Bidi reorders ISO dates to day-month-year, so spell the month out.
            text = _ISO_DATE.sub(
                lambda m: (
                    f"{int(m[3])} {_MONTHS[int(m[2]) - 1][1]} {m[1]}"
                    if 1 <= int(m[2]) <= 12
                    else m[0]
                ),
                text,
            )
        self.set_text_shaping(True, direction="rtl" if rtl else "ltr")
        self.set_font("latin", style, size)
        self.multi_cell(
            0,
            size * 0.55,
            text,
            align="R" if rtl else "L",
            new_x="LMARGIN",
            new_y="NEXT",
        )

    def heading(self, key: str) -> None:
        if self.will_page_break(28):
            self.add_page()
        self.ln(5)
        self.line_text(self.t(key), 13, "B")
        self.set_draw_color(150)
        self.line(self.l_margin, self.y + 1, self.w - self.r_margin, self.y + 1)
        self.ln(3)

    def grid(
        self, rows: list[list[str]], widths: tuple[int, ...], header: bool
    ) -> None:
        """Draw a table, mirrored for Arabic."""
        self.set_text_shaping(True, direction="rtl" if self.arabic else "ltr")
        self.set_font("latin", "", 9)
        if self.arabic:
            rows, widths = [row[::-1] for row in rows], widths[::-1]
        with self.table(
            rows,
            col_widths=widths,
            first_row_as_headings=header,
            text_align="RIGHT" if self.arabic else "LEFT",
            borders_layout="HORIZONTAL_LINES",
            line_height=5.2,
            padding=1,
        ):
            pass
        self.ln(1)


def _scenario(pdf: _Brief, record: DecisionRecord) -> None:
    snapshot, facts = record.snapshot, record.snapshot.facts
    pdf.heading("scenario")
    absent = pdf.t("not_provided")

    def optional(value: float | None) -> str:
        return absent if value is None else pdf.number(value)

    rows = [
        [pdf.t("product"), f"{snapshot.product.name} ({snapshot.product.id})"],
        [pdf.t("decision_date"), pdf.day(facts.decision_date)],
        [pdf.t("original_eta"), pdf.day(facts.original_eta)],
        [pdf.t("delay"), str(facts.reported_delay_days)],
        [pdf.t("revised_eta"), pdf.day(snapshot.revised_eta)],
        [pdf.t("hormuz"), pdf.t("closed" if facts.hormuz_closed else "open")],
        [pdf.t("containers_40ft"), optional(facts.containers_40ft)],
        [pdf.t("cargo_weight_kg"), optional(facts.cargo_weight_kg)],
        [pdf.t("cif_value_aed"), optional(facts.cif_value_aed)],
        [pdf.t("clearance"), pdf.t(facts.clearance) if facts.clearance else absent],
    ]
    if facts.contract is None:
        rows.append([pdf.t("contract"), absent])
    else:
        for key, value in facts.contract:
            if isinstance(value, date):
                shown = pdf.day(value)
            elif key in ("penalty_rate_per_day", "penalty_cap_rate"):
                shown = f"{pdf.number(value * 100)}%"
            elif isinstance(value, list):
                shown = ", ".join(value) or pdf.t("none")
            else:
                shown = value if isinstance(value, str) else pdf.number(value)
            rows.append([pdf.t(key), shown or absent])
    pdf.grid(rows, (45, 55), False)

    risk = snapshot.inventory
    pdf.heading("inventory")
    pdf.grid(
        [
            [pdf.t("as_of"), pdf.day(snapshot.inventory_as_of)],
            [pdf.t("stock"), pdf.number(snapshot.current_stock)],
            [pdf.t("demand"), pdf.number(snapshot.daily_demand)],
            [pdf.t("safety"), pdf.number(facts.safety_stock)],
            [pdf.t("cover"), pdf.number(risk.days_until_stockout)],
            [pdf.t("at_arrival"), pdf.number(risk.stock_at_arrival)],
            [pdf.t("short"), pdf.number(risk.shortage_units)],
        ],
        (55, 45),
        False,
    )


def _option_name(pdf: _Brief, option: SimulatedOption) -> str:
    corridor = option.corridor
    return OPTION_NAMES_AR[corridor.corridor_id] if pdf.arabic else corridor.name


def _option_figures(pdf: _Brief, option: SimulatedOption) -> list[str]:
    corridor = option.corridor
    exposure, landed = option.contract_exposure, option.landed_cost
    amounts = (
        corridor.shortage_units,
        corridor.extra_cost_aed,
        exposure and exposure.demurrage_aed,
        exposure and exposure.penalty_aed,
        landed and landed.total_aed,
    )
    return [
        pdf.day(corridor.delivered) if corridor.delivered else pdf.t("unknown"),
        *(pdf.t("unknown") if a is None else pdf.number(a) for a in amounts),
    ]


OPTION_COLUMNS = (
    "delivered",
    "units_short",
    "route_cost",
    "demurrage",
    "penalty",
    "landed",
)


def _options(pdf: _Brief, record: DecisionRecord) -> None:
    pdf.heading("options")
    pdf.line_text(pdf.t("ranking"), 9)
    pdf.ln(1)
    rows = [[pdf.t(key) for key in ("route", *OPTION_COLUMNS)]]
    closed = []
    for rank, option in enumerate(record.snapshot.options, 1):
        if option.corridor.available:
            name = _option_name(pdf, option)
            rows.append([f"{rank}. {name}", *_option_figures(pdf, option)])
        else:
            closed.append(f"{_option_name(pdf, option)} - {pdf.t('unavailable')}")
    pdf.grid(rows, (28, 17, 12, 13, 14, 13, 15), True)
    for line in closed:
        pdf.line_text(line, 9)


def _recommendation(
    pdf: _Brief, record: DecisionRecord, rank: int, step: Recommendation
) -> None:
    if pdf.will_page_break(40):
        pdf.add_page()
    pdf.line_text(f"{rank}. {step.action}", 11, "B")
    pdf.line_text(f"{pdf.t('why')}: {step.rationale}")
    for option in record.snapshot.options:
        if option.corridor.corridor_id == step.option_id:
            figures = [
                f"{pdf.t(key)}: {value}"
                for key, value in zip(
                    OPTION_COLUMNS, _option_figures(pdf, option), strict=True
                )
            ]
            pdf.line_text(f"{_option_name(pdf, option)} | {' | '.join(figures)}", 9)
    sources = " ".join(f"[{citation}]" for citation in step.citations)
    pdf.line_text(f"{pdf.t('sources')}: {sources}" if sources else pdf.t("no_source"))
    pdf.line_text(pdf.t("owner"))
    review = record.reviews.get(step.id)
    status = f"{pdf.t('status')}: {pdf.t(review.decision if review else 'pending')}"
    if review:
        status += f" | {_stamp(pdf, review.decided_at)}"
    pdf.line_text(status, 10, "B")
    if review and review.reason:
        pdf.line_text(f"{pdf.t('reason')}: {review.reason}")
    pdf.ln(4)


def _stamp(pdf: _Brief, value: datetime) -> str:
    return (
        f"{pdf.day(value)}، {value:%H:%M} UTC"
        if pdf.arabic
        else (f"{pdf.day(value)}, {value:%H:%M} UTC")
    )


def render_brief(record: DecisionRecord, language: Language) -> bytes:
    """Lay out one stored record. Every figure comes from its snapshot."""
    snapshot, plan = record.snapshot, record.plan
    pdf = _Brief(language)
    pdf.add_page()
    pdf.line_text(pdf.t("title"), 20, "B")
    pdf.ln(1)
    pdf.line_text(pdf.t("synthetic"), 11, "B")
    pdf.line_text(f"{pdf.t('decision')}: {snapshot.id}", 9)
    pdf.line_text(f"{pdf.t('analyzed')}: {_stamp(pdf, snapshot.created_at)}", 9)
    if plan:
        pdf.line_text(f"{pdf.t('draft')}: {_stamp(pdf, plan.created_at)}", 9)

    pdf.ln(3)
    pdf.line_text(snapshot.facts.question)
    pdf.heading("recommendations")
    if plan is None:
        pdf.line_text(pdf.t("no_plan"))
    else:
        pdf.line_text(pdf.t("ai"), 9)
        pdf.ln(2)
        pdf.line_text(plan.summary)
        pdf.ln(3)
        for rank, step in enumerate(plan.recommendations, 1):
            _recommendation(pdf, record, rank, step)

    _options(pdf, record)

    pdf.heading("attention")
    for reason in snapshot.escalation_reasons or ["none"]:
        pdf.line_text(f"- {pdf.t(reason)}")
    pdf.heading("missing")
    for name in snapshot.missing_inputs or ["none"]:
        pdf.line_text(f"- {pdf.t(name)}")

    _scenario(pdf, record)
    pdf.heading("assumptions")
    for assumption in snapshot.assumptions:
        pdf.line_text(f"- {getattr(assumption, language)}")
    pdf.heading("passages")
    if snapshot.passages:
        pdf.line_text(pdf.t("original_language"), 9)
        pdf.ln(1)
    else:
        pdf.line_text(pdf.t("none"))
    for passage in snapshot.passages:
        pdf.line_text(f"[{passage.citation}]", 10, "B")
        pdf.line_text(" ".join(passage.text.split()), 9)
        pdf.ln(3)
    pdf.heading("limits")
    pdf.line_text(pdf.t("limit_text"))
    return bytes(pdf.output())
