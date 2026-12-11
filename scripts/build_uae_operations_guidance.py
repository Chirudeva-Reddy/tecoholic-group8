"""Build the synthetic UAE import-operations guidance PDF for the RAG corpus.

Writes data/policies/uae_import_operations_guidance.pdf. Each topic has its own
page so retrieval cites one topic per page. The document is a synthetic
academic sample in the style of the existing Cedar Basket policies: it
summarises public UAE rules and names the authority whose current publication
must be checked. Requires reportlab (installed with the dev extra).

Run from the repository root: python scripts/build_uae_operations_guidance.py
"""

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

OUTPUT = Path(__file__).resolve().parents[1] / "data" / "policies" / "uae_import_operations_guidance.pdf"

HEADER = (
    "CEDAR BASKET GROCERY LLC",
    "UAE IMPORT, CUSTOMS AND PORT DISRUPTION OPERATING GUIDANCE",
    "Document Type: Internal Operating Guidance (synthetic academic sample). "
    "Version: 1.0. Date: 11 December 2026. Business Location: Dubai, United Arab Emirates.",
)

# One list entry per PDF page: (heading, paragraphs).
PAGES = (
    (
        "1. PURPOSE, STATUS AND CUSTOMS DUTY",
        (
            "1.1. This guidance supplements the Procurement Policies and the Supply Chain "
            "Disruption Policy in the Master Supplier Agreement. It covers imported products "
            "that reach Dubai through Jebel Ali Port, other UAE ports or Al Maktoum "
            "International Airport (DWC).",
            "1.2. Status: this is a synthetic document written for an academic project. It "
            "summarises public UAE rules for planning purposes only. Before any customs, tax or "
            "regulatory decision, staff must confirm the current rule with the authority named "
            "in Section 7 or with a licensed customs broker.",
            "1.3. Customs duty. The UAE applies the GCC Common Customs Law and the GCC Common "
            "Customs Tariff. The general customs duty rate is 5% of the CIF (cost, insurance "
            "and freight) value of imported goods. Many basic foodstuffs are exempt, and some "
            "goods, such as tobacco and alcohol, carry higher rates.",
            "1.4. Import VAT. Import VAT at the standard rate of 5% is due when goods are "
            "imported into the UAE mainland. It is calculated on the customs value plus the "
            "customs duty and any excise tax.",
            "1.5. Duty owed on a consignment depends on the HS code, origin and clearance route "
            "of each item. Masar's tariff sensitivity tool uses World Bank national average "
            "applied tariff rates only to show how landed cost could move; it does not replace "
            "the HS tariff lookup by the customs broker.",
            "1.6. Customs declarations in Dubai are filed electronically through the Dubai Trade "
            "portal to Dubai Customs. The customs broker files declarations on the store's behalf.",
        ),
    ),
    (
        "2. FREE ZONE (JAFZA) VERSUS MAINLAND CLEARANCE",
        (
            "2.1. Goods imported from abroad into the Jebel Ali Free Zone (JAFZA) are held in "
            "the free zone with customs duty suspended. Customs duty and import VAT become due "
            "when the goods leave the free zone for the UAE mainland (local market).",
            "2.2. Moving stock from a JAFZA warehouse to the store therefore requires a customs "
            "declaration for entry to the mainland and payment of duty and VAT before release. "
            "A customs hold in JAFZA delays mainland availability even though the goods are "
            "physically in Dubai.",
            "2.3. Stock held in JAFZA that has not been cleared to the mainland must not be "
            "counted as available for sale. Planners record it as in transit until the mainland "
            "declaration is approved, and calculate stock cover without it.",
            "2.4. During a JAFZA customs hold, the Procurement Manager shall ask the broker for "
            "the reason for the hold, the documents required and the expected release date. "
            "Planners must not assume a release date; the inventory calculation is re-run when "
            "the broker confirms one.",
            "2.5. Cargo discharged at a port in another emirate, such as Khalifa Port in Abu "
            "Dhabi, is either cleared at that port by the local customs authority or moved to "
            "Dubai under a customs transit procedure. The broker confirms the route before a "
            "diversion is approved.",
        ),
    ),
    (
        "3. PORT ALTERNATIVES, SEA-AIR AND DIVERSION APPROVAL",
        (
            "3.1. Jebel Ali Port is the planned discharge port for sea imports. When Jebel Ali is "
            "congested or a vessel is delayed, the alternatives considered are Khalifa Port (Abu "
            "Dhabi), Khor Fakkan Port (Sharjah east coast), the Port of Fujairah, and sea-air "
            "routing with the air leg into Al Maktoum International Airport (DWC).",
            "3.2. Strait of Hormuz. Jebel Ali Port and Khalifa Port lie inside the Arabian Gulf. "
            "Khor Fakkan and Fujairah lie on the Gulf of Oman, outside the Strait of Hormuz. If "
            "the Strait of Hormuz is closed or restricted, only the east-coast ports and air "
            "routes remain available.",
            "3.3. Arrival times and extra costs for each alternative must come from Masar's port "
            "comparison tool and from forwarder quotations, not from estimates made in "
            "conversation. Port comparison parameters are synthetic planning assumptions until "
            "replaced by quotations.",
            "3.4. Any diversion, sea-air conversion or extra freight cost is a recommendation. It "
            "requires approval under Emergency Procurement and Cost Approval (Section 16.11 of "
            "the Supply Chain Disruption Policy) by the store owner or an authorised representative.",
            "3.5. Red Sea diversion. When carriers route vessels around the Cape of Good Hope "
            "instead of through the Red Sea, planners must request a revised arrival date from "
            "the carrier or forwarder and re-run the inventory calculation with it. They must "
            "not assume a fixed number of extra days.",
            "3.6. Cold chain. Frozen poultry, frozen seafood and temperature-controlled "
            "pharmaceuticals must keep reefer temperature records throughout a diversion. A "
            "diversion that breaks the cold chain is not acceptable. Pharmaceutical products may "
            "only be released under the permits required by UAE health authorities; the "
            "Procurement Manager confirms that the permit covers the alternative port or airport.",
        ),
    ),
    (
        "4. WORKING WEEK, WEEKENDS AND SAUDI SUPPLIERS",
        (
            "4.1. Since 1 January 2022 the UAE federal government works Monday to Friday, with a "
            "shorter Friday, and Saturday and Sunday are the weekend. Many private-sector "
            "employers, brokers and transporters follow the same pattern.",
            "4.2. In Saudi Arabia (KSA) the weekend is Friday and Saturday, and the working week "
            "runs from Sunday to Thursday.",
            "4.3. Weekend mismatch. The UAE and KSA share only Monday to Thursday as full common "
            "working days. Friday is a weekend day in KSA, and Sunday is a weekend day in the UAE.",
            "4.4. Saudi supplier failure on a Thursday. If a Saudi supplier reports a failure on "
            "a Thursday, the supplier may not act until Sunday, which is a UAE weekend day, so "
            "the next full common working day is usually Monday. The Procurement Manager shall "
            "escalate the failure the same day and contact alternative UAE suppliers before the "
            "weekend.",
            "4.5. Overland shipments from KSA enter the UAE at the Al Ghuwaifat border crossing "
            "(Al Batha on the Saudi side). Planners confirm border processing time with the "
            "carrier rather than assuming it.",
        ),
    ),
    (
        "5. RAMADAN AND EID OPERATIONS",
        (
            "5.1. During Ramadan, private-sector working hours in the UAE are reduced by two "
            "hours per day. The Ministry of Human Resources and Emiratisation (MoHRE) announces "
            "the arrangement each year. Supplier offices, customs brokers and transporters may "
            "work shorter hours.",
            "5.2. Ramadan follows the Hijri lunar calendar and starts about 11 days earlier each "
            "Gregorian year. Eid al-Fitr and Eid al-Adha public holidays are announced by the UAE "
            "government before each holiday.",
            "5.3. Ramadan demand. Demand for dates, juices, flour, rice, baking ingredients and "
            "dairy rises before and during Ramadan. Planners use the Ramadan demand multiplier "
            "recorded for each product in the inventory data and Masar's inventory tool, rather "
            "than estimating the increase in conversation.",
            "5.4. Orders for Ramadan and Eid must allow for reduced working hours and holiday "
            "closures. Place orders so that deliveries arrive before an Eid closure; port "
            "operations generally continue through holidays, but brokers, suppliers and "
            "transporters may close.",
        ),
    ),
    (
        "6. HUMAN APPROVAL AND RECORDS",
        (
            "6.1. Masar, the store's disruption copilot, prepares recommendations only. It does "
            "not file customs declarations, pay duty, book freight, place orders or contact "
            "suppliers.",
            "6.2. Every recommendation involving customs clearance, diversion, sea-air "
            "conversion, emergency purchases or supplier contact requires approval by the store "
            "owner or an authorised representative before action.",
            "6.3. The Procurement Manager records the approved action, the evidence used and "
            "the person who approved it.",
        ),
    ),
    (
        "7. PUBLIC SOURCES TO VERIFY",
        (
            "7.1. Customs duty and tariff: GCC Common Customs Law and Tariff; Dubai Customs and "
            "the Dubai Trade portal.",
            "7.2. Import VAT and designated zones: Federal Tax Authority (FTA).",
            "7.3. Free zone procedures: Jebel Ali Free Zone Authority (JAFZA) and Dubai Customs.",
            "7.4. Working week, public holidays and Ramadan working hours: the UAE Government "
            "portal (u.ae) and the Ministry of Human Resources and Emiratisation (MoHRE).",
            "7.5. Benchmark statistics: World Bank World Development Indicators, including the "
            "Logistics Performance Index, container port traffic and applied tariff rates.",
            "This document is a fictional academic project sample (synthetic data) and is not a "
            "substitute for advice from a licensed UAE customs broker or a UAE-qualified legal "
            "review.",
        ),
    ),
)


def build(output: Path = OUTPUT) -> None:
    styles = getSampleStyleSheet()
    story = [Paragraph(HEADER[0], styles["Title"]), Paragraph(HEADER[1], styles["Heading2"])]
    story += [Paragraph(HEADER[2], styles["Italic"]), Spacer(1, 0.4 * cm)]
    for index, (heading, paragraphs) in enumerate(PAGES):
        if index:
            story.append(PageBreak())
        story.append(Paragraph(heading, styles["Heading2"]))
        for text in paragraphs:
            story += [Paragraph(text, styles["BodyText"]), Spacer(1, 0.2 * cm)]

    output.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(
        str(output),
        pagesize=A4,
        title="UAE Import Operations Guidance (synthetic)",
        author="Cedar Basket Grocery LLC (fictional)",
        subject="Synthetic academic sample",
        invariant=1,  # reproducible bytes: no timestamps or random document id
    ).build(story)


if __name__ == "__main__":
    build()
    print(f"Wrote {OUTPUT.relative_to(OUTPUT.parents[2])} ({len(PAGES)} pages)")
