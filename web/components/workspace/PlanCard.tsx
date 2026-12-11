import { ArrowRight, FilePdf } from "@phosphor-icons/react";
import { useState } from "react";
import type { Language } from "../../copy";
import {
  downloadBrief,
  RequestError,
  type Decision,
  type Recommendation,
} from "./api";
import type { ReadyTurn } from "./conversation";
import type { WorkspaceTranslate } from "./copy";
import { reviewLabel } from "./escalation";
import { figureKeys, optionFigures } from "./OptionsTable";
import { SignOffDialog } from "./SignOffDialog";

const decisions: readonly Decision[] = ["approve", "hold", "escalate"];

interface PlanCardProps {
  turn: ReadyTurn;
  t: WorkspaceTranslate;
  language: Language;
  number: Intl.NumberFormat;
  date: Intl.DateTimeFormat;
  onDraft: () => void;
  onReview: (
    recommendation: string,
    decision: Decision,
    reason: string,
  ) => Promise<void>;
  citationTargets: ReadonlyMap<string, string>;
}

export function PlanCard({
  turn,
  t,
  language,
  number,
  date,
  onDraft,
  onReview,
  citationTargets,
}: PlanCardProps) {
  const { record, draft } = turn;
  const { plan, snapshot } = record;
  const [exportState, setExportState] = useState<
    "idle" | "exporting" | "exported" | "exportError" | "staleRecord"
  >("idle");

  async function exportPdf(): Promise<void> {
    setExportState("exporting");
    try {
      await downloadBrief(record, language);
      setExportState("exported");
    } catch (error: unknown) {
      console.error(error);
      setExportState(
        error instanceof RequestError && error.status === 409
          ? "staleRecord"
          : "exportError",
      );
    }
  }

  return (
    <section className="workspace-plan">
      <h3>{t("planTitle")}</h3>
      <p className="workspace-subtle">{t("approval")}</p>
      {snapshot.passages.length > 0 ? (
        <button
          type="button"
          className="button workspace-secondary"
          disabled={draft === "loading"}
          onClick={onDraft}
        >
          {t(draft === "loading" ? "planPending" : plan ? "planAgain" : "plan")}
          <ArrowRight className="directional" size={16} aria-hidden="true" />
        </button>
      ) : (
        <p>{t("policyRuleDetail")}</p>
      )}
      {plan && (
        <>
          <p className="workspace-subtle">
            {t("planAgainHint")} {t("savedReview")}
          </p>
          <div className="workspace-draft">
            <p dir="auto" lang={plan.language}>
              {plan.summary}
            </p>
            <ol className="workspace-recommendations">
              {plan.recommendations.map((step) => (
                <RecommendationItem
                  key={step.id}
                  step={step}
                  turn={turn}
                  t={t}
                  number={number}
                  date={date}
                  language={plan.language}
                  onReview={onReview}
                  citationTargets={citationTargets}
                />
              ))}
            </ol>
          </div>
        </>
      )}
      <button
        type="button"
        className="button workspace-secondary"
        disabled={exportState === "exporting" || draft === "loading"}
        onClick={() => void exportPdf()}
      >
        <FilePdf size={18} aria-hidden="true" />
        {t(exportState === "exporting" ? "exporting" : "exportPdf")}
      </button>
      <p className="workspace-copy-feedback" role="status">
        {exportState !== "idle" &&
          exportState !== "exporting" &&
          t(exportState)}
      </p>
    </section>
  );
}

interface RecommendationProps extends Omit<PlanCardProps, "onDraft"> {
  step: Recommendation;
}

function RecommendationItem({
  step,
  turn,
  t,
  number,
  date,
  language,
  onReview,
  citationTargets,
}: RecommendationProps) {
  const [signingOff, setSigningOff] = useState<boolean>(false);
  const [state, setState] = useState<
    "idle" | "saving" | "reviewError" | "staleRecord"
  >("idle");
  const review = turn.record.reviews[step.id];
  const [reason, setReason] = useState<string>(review?.reason ?? "");
  const option = turn.record.snapshot.options.find(
    ({ corridor }) => corridor.corridor_id === step.option_id,
  );
  const busy = state === "saving" || turn.draft === "loading";

  async function save(decision: Decision): Promise<void> {
    setState("saving");
    try {
      await onReview(step.id, decision, reason.trim());
      setState("idle");
    } catch (error: unknown) {
      console.error(error);
      setState(
        error instanceof RequestError && error.status === 409
          ? "staleRecord"
          : "reviewError",
      );
    }
  }

  return (
    <li className="workspace-action">
      <p id={step.id} dir="auto" lang={language}>
        <strong>{step.action}</strong>
      </p>
      <p dir="auto" lang={language}>
        {step.rationale}
      </p>
      {option && (
        <div className="workspace-figures">
          <p className="workspace-subtle">
            {t("calculatedFor")} {t(option.corridor.corridor_id)}
          </p>
          <dl>
            {optionFigures({ option, t, number, date }).map((value, index) => (
              <div key={figureKeys[index]}>
                <dt>{t(figureKeys[index])}</dt>
                <dd>
                  <bdi>{value}</bdi>
                </dd>
              </div>
            ))}
          </dl>
        </div>
      )}
      <p className="workspace-subtle">
        {step.citations.length ? (
          <>
            {t("sources")}{" "}
            {step.citations.map((citation) => (
              <CitationLink
                key={citation}
                citation={citation}
                target={citationTargets.get(citation)}
              />
            ))}
          </>
        ) : (
          t("noSource")
        )}
      </p>
      <p className="workspace-subtle">{t("ownerPending")}</p>
      <label className="workspace-reason">
        {t("reason")}
        <input
          type="text"
          dir="auto"
          maxLength={500}
          value={reason}
          onChange={(event) => setReason(event.target.value)}
        />
      </label>
      <div
        role="group"
        aria-labelledby={step.id}
        className="workspace-decisions"
      >
        {decisions.map((decision) => (
          <button
            key={decision}
            type="button"
            disabled={busy}
            aria-pressed={review?.decision === decision}
            onClick={() => {
              if (decision === "approve") setSigningOff(true);
              else void save(decision);
            }}
          >
            {t(decision)}
          </button>
        ))}
      </div>
      <p role="status">
        <strong>
          {t(
            review?.decision === "approve"
              ? "readyForExecution"
              : reviewLabel(review?.decision),
          )}
        </strong>
        {review?.reason && (
          <>
            {" "}
            · <span dir="auto">{review.reason}</span>
          </>
        )}
        {(state === "reviewError" || state === "staleRecord") && (
          <> · {t(state)}</>
        )}
      </p>
      {signingOff && (
        <SignOffDialog
          action={step.action}
          language={language}
          t={t}
          onConfirm={() => void save("approve")}
          onClose={() => setSigningOff(false)}
        />
      )}
    </li>
  );
}

function CitationLink({
  citation,
  target,
}: {
  citation: string;
  target: string | undefined;
}) {
  return (
    <>
      <a
        href={"#" + (target ?? "")}
        className="workspace-inline-citation"
        onClick={(event) => {
          const drawer = document.getElementById(target ?? "");
          if (drawer instanceof HTMLDetailsElement) {
            event.preventDefault();
            drawer.open = true;
            drawer.querySelector("summary")?.focus();
            drawer.scrollIntoView({ block: "nearest" });
          }
        }}
      >
        <bdi>[{citation}]</bdi>
      </a>{" "}
    </>
  );
}
