import { CaretDown, ShieldCheck } from "@phosphor-icons/react";
import type { KeyboardEvent, ReactNode } from "react";
import type { WorkspaceTranslate } from "./copy";
import type { Product } from "./api";
import type { GovernanceStatus } from "./escalation";
import {
  exampleProduct,
  numberRules,
  type NumberKey,
  type NumberRule,
  type Parameters,
} from "./parameters";

const incoterms = [
  "EXW",
  "FCA",
  "FAS",
  "FOB",
  "CFR",
  "CIF",
  "CPT",
  "CIP",
  "DAP",
  "DPU",
  "DDP",
];

export function dismissDisclosure(
  event: KeyboardEvent<HTMLDetailsElement>,
): void {
  if (
    event.key === "Escape" &&
    event.currentTarget.open &&
    !event.defaultPrevented
  ) {
    event.preventDefault();
    event.currentTarget.open = false;
    event.currentTarget.querySelector("summary")?.focus();
  }
}

interface ContextRailProps {
  t: WorkspaceTranslate;
  synthetic: string;
  products: Product[];
  productState: "loading" | "ready" | "error";
  retryProducts: () => void;
  parameters: Parameters;
  onParameters: (value: Parameters) => void;
  loadExample: () => void;
  open: boolean;
  onOpen: (value: boolean) => void;
  status: GovernanceStatus;
}

export function ContextRail({
  t,
  synthetic,
  products,
  productState,
  retryProducts,
  parameters,
  onParameters,
  loadExample,
  open,
  onOpen,
  status,
}: ContextRailProps) {
  function set(key: keyof Parameters, value: string): void {
    onParameters({ ...parameters, [key]: value });
  }
  function numeric(key: NumberKey): ReactNode {
    const rule: NumberRule = numberRules[key];
    return (
      <label>
        {t(key)}
        <input
          type="number"
          min={rule.min ?? 0}
          max={rule.max}
          step={rule.whole ? 1 : "any"}
          inputMode={rule.whole ? "numeric" : "decimal"}
          value={parameters[key]}
          onChange={(event) => set(key, event.target.value)}
        />
      </label>
    );
  }
  function day(
    key: "decisionDate" | "originalEta" | "requiredDelivery",
  ): ReactNode {
    return (
      <label>
        {t(key)}
        <input
          type="date"
          value={parameters[key]}
          onChange={(event) => set(key, event.target.value)}
        />
      </label>
    );
  }
  function text(
    key: "blNumber" | "cause" | "forceMajeure",
    maxLength: number,
  ): ReactNode {
    return (
      <label>
        {t(key)}
        <input
          type="text"
          dir="auto"
          maxLength={maxLength}
          value={parameters[key]}
          onChange={(event) => set(key, event.target.value)}
        />
      </label>
    );
  }
  function choice(
    key: "product" | "strait" | "clearance" | "incoterm",
    options: [string, string][],
  ): ReactNode {
    return (
      <label>
        {t(key)}
        <select
          id={"scenario-" + key}
          value={parameters[key]}
          onChange={(event) => set(key, event.target.value)}
        >
          <option value="">{t(key === "product" ? "select" : "choose")}</option>
          {options.map(([value, label]) => (
            <option value={value} key={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
    );
  }

  return (
    <aside className="workspace-rail" aria-label={t("context")}>
      <details
        id="scenario-context"
        open={open}
        onToggle={(event) => {
          if (event.target === event.currentTarget)
            onOpen(event.currentTarget.open);
        }}
        onKeyDown={dismissDisclosure}
      >
        <summary id="context-toggle">
          <h2>{t("context")}</h2>
          <CaretDown size={16} aria-hidden="true" />
        </summary>
        <div className="workspace-context-body">
          {productState === "loading" && (
            <div className="workspace-skeleton" role="status">
              <span className="workspace-sr-only">{t("loading")}</span>
              <span />
              <span />
              <span />
            </div>
          )}
          {productState === "error" && (
            <div className="workspace-notice">
              <p role="alert">{t("error")}</p>
              <button
                type="button"
                className="workspace-link"
                onClick={retryProducts}
              >
                {t("retry")}
              </button>
            </div>
          )}
          {productState === "ready" && (
            <div className="workspace-fields">
              <button
                type="button"
                className="workspace-link"
                disabled={!products.some((item) => item.id === exampleProduct)}
                onClick={loadExample}
              >
                {t("example")}
              </button>
              {choice(
                "product",
                products.map((item) => [
                  item.id,
                  item.name + " (" + item.id + ")",
                ]),
              )}
              {day("decisionDate")}
              {day("originalEta")}
              {numeric("delay")}
              {numeric("safety")}
              {choice("strait", [
                ["open", t("hormuzOpen")],
                ["closed", t("hormuzClosed")],
              ])}
              <details
                className="workspace-optional"
                onKeyDown={dismissDisclosure}
              >
                <summary>
                  {t("shipmentFacts")}
                  <CaretDown size={14} aria-hidden="true" />
                </summary>
                <div className="workspace-fields">
                  <p className="workspace-subtle">{t("optionalHint")}</p>
                  {numeric("containers")}
                  {numeric("weight")}
                  {numeric("cif")}
                  {choice("clearance", [
                    ["mainland", t("mainland")],
                    ["free_zone", t("freeZone")],
                  ])}
                </div>
              </details>
              <details
                className="workspace-optional"
                onKeyDown={dismissDisclosure}
              >
                <summary>
                  {t("contractFacts")}
                  <CaretDown size={14} aria-hidden="true" />
                </summary>
                <div className="workspace-fields">
                  <p className="workspace-subtle">{t("contractHint")}</p>
                  {text("blNumber", 100)}
                  {choice(
                    "incoterm",
                    incoterms.map((term) => [term, term]),
                  )}
                  {numeric("freeTime")}
                  {numeric("demurrage")}
                  {numeric("contractValue")}
                  {day("requiredDelivery")}
                  {numeric("graceDays")}
                  {numeric("penaltyRate")}
                  {numeric("penaltyCap")}
                  {text("cause", 200)}
                  {text("forceMajeure", 500)}
                </div>
              </details>
            </div>
          )}
        </div>
      </details>
      <div className="workspace-rail-meta">
        <span
          className={"workspace-status workspace-status--" + status}
          role="status"
        >
          <ShieldCheck size={16} aria-hidden="true" />
          {t(status)}
        </span>
        <span className="label workspace-synthetic">{synthetic}</span>
      </div>
    </aside>
  );
}
