import { CopySimple, WarningCircle } from "@phosphor-icons/react";
import { useState } from "react";
import type { WorkspaceTranslate } from "./copy";
import type { ReadyTurn } from "./conversation";
import { escalationBrief, escalationRules, ruleDetail } from "./escalation";

interface EscalationProps {
  turn: ReadyTurn;
  t: WorkspaceTranslate;
  number: Intl.NumberFormat;
  synthetic: string;
}

export function EscalationPanel({
  turn,
  t,
  number,
  synthetic,
}: EscalationProps) {
  const [copyState, setCopyState] = useState<"idle" | "copied" | "copyError">(
    "idle",
  );
  const rules = escalationRules(turn);
  if (!rules.length) return null;
  const showEscalation = rules.some(
    (rule) =>
      rule === "stockoutRule" ||
      rule === "contractRule" ||
      rule === "policyRule" ||
      rule === "plannerEscalation",
  );

  function brief(): string {
    return escalationBrief(turn, t, number, synthetic);
  }

  async function copyBrief(): Promise<void> {
    try {
      await navigator.clipboard.writeText(brief());
      setCopyState("copied");
    } catch (error: unknown) {
      console.error(error);
      setCopyState("copyError");
    }
  }

  function downloadBrief(): void {
    const url = URL.createObjectURL(
      new Blob([brief()], { type: "text/markdown;charset=utf-8" }),
    );
    const link = document.createElement("a");
    link.href = url;
    link.download =
      "masar-" + turn.record.snapshot.product.id + "-escalation.md";
    link.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  return (
    <section
      className="workspace-escalation"
      aria-label={t(showEscalation ? "escalationRequired" : "rules")}
    >
      {showEscalation && (
        <h3>
          <WarningCircle size={21} aria-hidden="true" />
          {t("escalationRequired")}
        </h3>
      )}
      <ul>
        {rules.map((rule) => (
          <li key={rule}>
            <strong>{t(rule)}</strong>
            {rule === "securityRule" && (
              <>
                {" "}
                · {t("excluded")}{" "}
                <bdi>
                  {number.format(turn.record.snapshot.excluded_passages)}
                </bdi>
              </>
            )}
            {rule !== "plannerEscalation" && (
              <p>{ruleDetail(rule, turn.draft, t)}</p>
            )}
          </li>
        ))}
      </ul>
      <button
        type="button"
        className="workspace-link"
        onClick={() => void copyBrief()}
      >
        <CopySimple size={18} aria-hidden="true" />
        {t("copyBrief")}
      </button>
      {copyState === "copyError" && (
        <button
          type="button"
          className="workspace-link"
          onClick={downloadBrief}
        >
          {t("downloadBrief")}
        </button>
      )}
      <p className="workspace-copy-feedback" role="status">
        {copyState !== "idle" && t(copyState)}
      </p>
    </section>
  );
}
