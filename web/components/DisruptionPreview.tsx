import { m, useReducedMotion } from "motion/react";
import { ArrowUpRight } from "@phosphor-icons/react";
import { useState } from "react";
import type { CopyKey, Language, Translate } from "../copy";
import scenario from "../scenario.generated.json";

const steps = ["delayStep", "stockStep", "recoveryStep"] as const;
type Step = (typeof steps)[number];
const options = ["khalifa", "dwcOption"] as const;

const delay = scenario.results.find(
  (result) => result.delay === scenario.defaultDelay,
);
if (!delay)
  throw new Error(
    "The synthetic scenario is missing its default arrival delay.",
  );

const stockoutDay: number = delay.days_until_stockout;
const arrivalDay: number = delay.delay;
const dayScale: number = 440 / arrivalDay;
const stockoutX: number = 40 + dayScale * stockoutDay;
const depletion: string = `M40 46 L${stockoutX} 154`;
const shortage: string = `M${stockoutX} 154 H480`;
const buffer: string = `M${stockoutX} 154 Q${stockoutX + 35} 72 480 72`;
const descriptions: Record<Step, CopyKey> = {
  delayStep: "delayDescription",
  stockStep: "stockDescription",
  recoveryStep: "recoveryDescription",
};

export function DisruptionPreview({
  t,
  language,
}: {
  t: Translate;
  language: Language;
}) {
  const [step, setStep] = useState<Step>("delayStep");
  const [approved, setApproved] = useState<
    ReadonlySet<(typeof options)[number]>
  >(() => new Set());
  const reduced = useReducedMotion();
  const number = new Intl.NumberFormat(language);
  const values: Record<Step, string> = {
    delayStep: number.format(scenario.defaultDelay) + " " + t("daysLate"),
    stockStep: number.format(stockoutDay) + " " + t("stockDays"),
    recoveryStep: t("reviewOptions"),
  };
  return (
    <section
      className="simulation workflow-preview"
      id="workflow"
      aria-labelledby="workflow-title"
    >
      <div className="preview-intro">
        <p className="label">{t("synthetic")}</p>
        <h3 id="workflow-title">{t("scenario")}</h3>
      </div>
      <div className="preview-steps" role="group" aria-label={t("workflow")}>
        {steps.map((item) => (
          <button
            key={item}
            type="button"
            aria-pressed={step === item}
            onClick={() => setStep(item)}
          >
            {t(item)}
          </button>
        ))}
      </div>
      <div className="preview-body">
        <div className="preview-story" aria-live="polite">
          {steps.map((item) => (
            <div
              key={item}
              className="preview-state"
              aria-hidden={step !== item}
            >
              <m.strong
                key={item === step ? "active" : "inactive"}
                initial={
                  item === step && !reduced ? { opacity: 0, y: 8 } : false
                }
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: reduced ? 0 : 0.33 }}
              >
                {values[item]}
              </m.strong>
              <p>{t(descriptions[item])}</p>
              {item === "delayStep" && <p>{t("costEvidence")}</p>}
            </div>
          ))}
        </div>
        <svg
          className="preview-chart"
          data-step={step}
          viewBox="0 0 520 235"
          role="img"
          aria-labelledby="stock-chart-title"
        >
          <title id="stock-chart-title">{t("chartDescription")}</title>
          <defs>
            <linearGradient id="inventory-fill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#ffbe72" stopOpacity=".3" />
              <stop offset="100%" stopColor="#ffbe72" stopOpacity=".02" />
            </linearGradient>
          </defs>
          <rect
            className="chart-panel"
            x="1"
            y="1"
            width="518"
            height="233"
            rx="8"
          />
          <rect
            className="chart-shortage-zone"
            x={stockoutX}
            y="55"
            width={480 - stockoutX}
            height="99"
          />
          <path className="chart-area" d={`${depletion} H40 Z`} />
          <path className="chart-grid" d="M40 46H480M40 100H480M40 154H480" />
          <path className="chart-guide" d={`M${stockoutX} 46V154`} />
          <path className="chart-base" d={depletion + shortage} />
          <m.path
            key={step}
            className={
              "chart-draw " +
              (step === "recoveryStep" ? "alternatives" : "inbound")
            }
            initial={reduced ? false : { pathLength: 0 }}
            animate={{ pathLength: 1 }}
            transition={{
              duration: reduced ? 0 : 0.75,
              ease: [0.22, 1, 0.36, 1],
            }}
            d={
              step === "recoveryStep"
                ? depletion + buffer
                : depletion + (step === "delayStep" ? shortage : "")
            }
          />
          <circle className="chart-start" cx="40" cy="46" r="4" />
          <circle
            className="chart-dot"
            cx={step === "recoveryStep" ? 480 : stockoutX}
            cy={step === "recoveryStep" ? 72 : 154}
            r="5"
          />
          <text className="chart-heading" x="24" y="25">
            {t("chartInventory")}
          </text>
          <text className="chart-value" x="50" y="40">
            {number.format(scenario.stock)} {t("chartUnits")}
          </text>
          <text className="chart-event" x={stockoutX + 10} y="143">
            {t("chartStockout")}
          </text>
          <text x="40" y="191" textAnchor="middle">
            {t("day")} {number.format(0)}
          </text>
          <text x={stockoutX} y="191" textAnchor="middle">
            {t("day")} {number.format(stockoutDay)}
          </text>
          <text x="480" y="191" textAnchor="middle">
            {t("day")} {number.format(scenario.defaultDelay)}
          </text>
          <text className="chart-caption" x="480" y="218" textAnchor="end">
            {step === "recoveryStep"
              ? t("chartHypothetical")
              : t("chartArrival")}
          </text>
        </svg>
      </div>
      {step === "stockStep" && (
        <details className="preview-source">
          <summary>{t("recoverySource")}</summary>
          <p>{t("sourceExcerpt")}</p>
        </details>
      )}
      {step === "recoveryStep" && (
        <div className="preview-approval">
          <fieldset>
            <legend>{t("demoApproval")}</legend>
            {options.map((option) => (
              <label key={option}>
                <input
                  type="checkbox"
                  name={option}
                  checked={approved.has(option)}
                  onChange={({ currentTarget }) => {
                    const checked: boolean = currentTarget.checked;
                    setApproved(
                      (previous) =>
                        new Set(
                          checked
                            ? [...previous, option]
                            : [...previous].filter((item) => item !== option),
                        ),
                    );
                  }}
                />
                {t(option)}
              </label>
            ))}
          </fieldset>
          <p>{t("demoApprovalScope")}</p>
        </div>
      )}
      <a className="button" href="/workspace">
        {t("demo")}
        <ArrowUpRight className="directional" aria-hidden="true" size={18} />
      </a>
    </section>
  );
}
