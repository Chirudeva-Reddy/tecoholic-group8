import type { WorkspaceTranslate } from "./copy";
import type { RouteOption, Snapshot } from "./api";

interface FigureProps {
  option: RouteOption;
  t: WorkspaceTranslate;
  number: Intl.NumberFormat;
  date: Intl.DateTimeFormat;
}

export const figureKeys = [
  "delivered",
  "unitsShort",
  "routeCost",
  "demurrageTotal",
  "penaltyTotal",
  "landedCost",
] as const;

/** Format one route's calculated figures in figureKeys order. */
export function optionFigures({
  option,
  t,
  number,
  date,
}: FigureProps): string[] {
  const { corridor, contract_exposure: exposure, landed_cost: landed } = option;
  return [
    corridor.delivered
      ? date.format(new Date(corridor.delivered))
      : t("needsFacts"),
    ...[
      corridor.shortage_units,
      corridor.extra_cost_aed,
      exposure?.demurrage_aed,
      exposure?.penalty_aed,
      landed?.total_aed,
    ].map((value) =>
      value === null || value === undefined
        ? t("needsFacts")
        : number.format(value),
    ),
  ];
}

interface OptionsTableProps {
  snapshot: Snapshot;
  t: WorkspaceTranslate;
  number: Intl.NumberFormat;
  date: Intl.DateTimeFormat;
}

export function OptionsTable({ snapshot, t, number, date }: OptionsTableProps) {
  return (
    <section>
      <h3 id={"options-" + snapshot.id}>{t("options")}</h3>
      <p className="workspace-subtle">{t("ranking")}</p>
      <div
        className="workspace-options"
        role="region"
        aria-labelledby={"options-" + snapshot.id}
        tabIndex={0}
      >
        <table>
          <thead>
            <tr>
              <th scope="col">{t("route")}</th>
              {figureKeys.map((key) => (
                <th scope="col" key={key}>
                  {t(key)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {snapshot.options.map((option) => (
              <tr key={option.corridor.corridor_id}>
                <th scope="row">{t(option.corridor.corridor_id)}</th>
                {option.corridor.available ? (
                  optionFigures({ option, t, number, date }).map(
                    (value, index) => (
                      <td key={figureKeys[index]}>
                        <bdi>{value}</bdi>
                      </td>
                    ),
                  )
                ) : (
                  <td colSpan={figureKeys.length}>{t("closedRoute")}</td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {snapshot.missing_inputs.length > 0 && (
        <p>
          <strong>{t("missingFacts")}</strong>{" "}
          {snapshot.missing_inputs.map((key) => t(key)).join(" · ")}
        </p>
      )}
    </section>
  );
}
