import * as m from "motion/react-m";
import { useReducedMotion } from "motion/react";
import { CaretDown, FileText } from "@phosphor-icons/react";
import type { WorkspaceTranslate } from "./copy";
import type { Language } from "../../copy";
import type { Snapshot } from "./api";
import { dismissDisclosure } from "./ContextRail";
import { OptionsTable } from "./OptionsTable";
import { DepletionGauge } from "./Telemetry";

interface EvidenceCardProps {
  evidence: Snapshot;
  language: Language;
  t: WorkspaceTranslate;
  number: Intl.NumberFormat;
  date: Intl.DateTimeFormat;
  citationTargets: ReadonlyMap<string, string>;
}

export function EvidenceCard({
  evidence,
  language,
  t,
  number,
  date,
  citationTargets,
}: EvidenceCardProps) {
  const reduced = useReducedMotion();
  const { days_until_stockout, stock_at_arrival, shortage_units } =
    evidence.inventory;
  return (
    <m.div
      className="workspace-evidence"
      initial={reduced ? false : { opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.24 }}
    >
      <section>
        <h3>{t("results")}</h3>
        <p className="workspace-subtle">
          {t("snapshot")}{" "}
          <bdi>{date.format(new Date(evidence.inventory_as_of))}</bdi> ·{" "}
          {t("revisedEta")}{" "}
          <bdi>{date.format(new Date(evidence.revised_eta))}</bdi>
        </p>
        <dl className="metrics">
          <div>
            <dt>{t("daysOfCover")}</dt>
            <dd>{number.format(days_until_stockout)}</dd>
          </div>
          <div>
            <dt>{t("stockAtArrival")}</dt>
            <dd>{number.format(stock_at_arrival)}</dd>
          </div>
          <div>
            <dt>{t("unitsShort")}</dt>
            <dd>{number.format(shortage_units)}</dd>
          </div>
        </dl>
        <DepletionGauge
          t={t}
          number={number}
          stockout={days_until_stockout}
          arrival={evidence.days_until_revised_eta}
        />
      </section>
      <OptionsTable snapshot={evidence} t={t} number={number} date={date} />
      {evidence.passages.length > 0 && (
        <section>
          <h3>{t("passages")}</h3>
          <div className="workspace-sources">
            {Array.from(citationTargets, ([citation, id]) => (
              <details key={citation} id={id} onKeyDown={dismissDisclosure}>
                <summary>
                  <FileText size={16} aria-hidden="true" />
                  <bdi>[{citation}]</bdi>
                  <CaretDown size={14} aria-hidden="true" />
                </summary>
                {evidence.passages
                  .filter((passage) => passage.citation === citation)
                  .map((passage, index) => (
                    <blockquote key={index} dir="auto">
                      {passage.text}
                    </blockquote>
                  ))}
              </details>
            ))}
          </div>
        </section>
      )}
      <details className="workspace-disclosure" onKeyDown={dismissDisclosure}>
        <summary>
          {t("suppliers")}{" "}
          <bdi>({number.format(evidence.suppliers.length)})</bdi>
          <CaretDown size={16} aria-hidden="true" />
        </summary>
        {evidence.suppliers.length ? (
          <>
            <ul>
              {evidence.suppliers.map((supplier, index) => (
                <li key={index} dir="auto">
                  {supplier}
                </li>
              ))}
            </ul>
            <p>{t("availability")}</p>
          </>
        ) : (
          <p>{t("noSuppliers")}</p>
        )}
      </details>
      <details className="workspace-disclosure" onKeyDown={dismissDisclosure}>
        <summary>
          {t("assumptions")}
          <CaretDown size={16} aria-hidden="true" />
        </summary>
        <ul>
          {evidence.assumptions.map((assumption) => (
            <li key={assumption.en}>{assumption[language]}</li>
          ))}
        </ul>
      </details>
    </m.div>
  );
}
