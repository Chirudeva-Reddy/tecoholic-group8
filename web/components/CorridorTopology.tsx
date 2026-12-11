import { m, useReducedMotion } from "motion/react";
import { useState } from "react";
import type { CopyKey, Translate } from "../copy";

interface Hub {
  name: CopyKey;
  x: number;
  y: number;
  labelX: number;
  labelY: number;
}

const hubs: readonly Hub[] = [
  { name: "strait", x: 548, y: 119, labelX: 538, labelY: 88 },
  { name: "jebelAli", x: 335, y: 275, labelX: 285, labelY: 251 },
  { name: "khalifa", x: 239, y: 341, labelX: 145, labelY: 317 },
  { name: "khorFakkan", x: 548, y: 265, labelX: 544, labelY: 301 },
  { name: "dwc", x: 373, y: 310, labelX: 397, labelY: 354 },
];
const inbound: string = "M655 150 Q605 109 548 119 C444 114 361 189 335 275";
const alternatives: string =
  "M548 119 Q591 173 548 265 M335 275 Q267 267 239 341 M335 275 Q347 304 373 310";

export function CorridorTopology({ t }: { t: Translate }) {
  const [paused, setPaused] = useState<boolean>(false);
  const reduced = useReducedMotion();
  return (
    <figure id="topology" className="route-card" data-paused={paused}>
      <figcaption className="route-heading">
        <strong>{t("mapTitle")}</strong>
        <span className="label">{t("schematic")}</span>
      </figcaption>
      <svg
        className="route-map"
        viewBox="0 0 680 415"
        role="img"
        aria-labelledby="route-title route-desc"
      >
        <title id="route-title">{t("mapTitle")}</title>
        <desc id="route-desc">{t("mapDescription")}</desc>
        <defs>
          <pattern
            id="chart-grid"
            width="34"
            height="34"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M34 0H0V34"
              fill="none"
              stroke="#43626a"
              strokeWidth="1"
              opacity=".42"
            />
          </pattern>
        </defs>
        <rect width="680" height="415" fill="url(#chart-grid)" />
        <g className="map-geography">
          <path d="M0 0H680V78L642 63 614 60 581 77 548 97 520 96 502 85 475 86 438 71 410 67 382 60 354 61 317 51 292 48 257 34 216 23 188 8 155 0Z" />
          <path d="M0 375 64 367 98 353 133 373 169 370 197 352 222 350 239 341 263 316 285 311 307 286 335 275 355 249 380 235 393 213 421 198 444 166 468 165 484 146 515 129 536 138 529 166 517 184 525 205 522 228 538 244 548 265 551 298 582 318 602 344 668 382 680 400V415H0Z" />
          <path d="M466 133l13-5 18 4-14 7-17 2zM287 291l13-11 9 0-8 11zM194 335l13-5 5 4-8 7z" />
        </g>
        <g className="map-rings" aria-hidden="true">
          <circle cx="335" cy="275" r="68" />
          <circle cx="335" cy="275" r="120" />
          <circle cx="335" cy="275" r="173" />
        </g>
        <text className="water-label" x="200" y="173">
          {t("gulf")}
        </text>
        <g className="route-lines">
          <m.path
            className="inbound route-trace"
            d={inbound}
            initial={reduced ? false : { pathLength: 0 }}
            whileInView={{ pathLength: 1 }}
            viewport={{ amount: 0.25 }}
            transition={{ duration: reduced ? 0 : 2.8 }}
          />
          <m.path
            className="alternatives route-trace"
            d={alternatives}
            initial={reduced ? false : { pathLength: 0 }}
            whileInView={{ pathLength: 1 }}
            viewport={{ amount: 0.25 }}
            transition={{
              duration: reduced ? 0 : 2.6,
              delay: reduced ? 0 : 0.5,
            }}
          />
          <path className="inbound route-pulse" d={inbound} />
          <path className="alternatives route-pulse" d={alternatives} />
        </g>
        {hubs.map(({ name, x, y, labelX, labelY }) => (
          <g
            key={name}
            className={
              "hub " + (name === "jebelAli" ? "inbound" : "alternatives")
            }
          >
            <circle className="hub-ripple" cx={x} cy={y} r="10" />
            <circle className="hub-dot" cx={x} cy={y} r="5" />
            <text x={labelX} y={labelY}>
              {t(name)}
            </text>
          </g>
        ))}
      </svg>
      <div className="route-legend">
        <span>
          <i className="inbound" />
          {t("inbound")}
        </span>
        <span>
          <i className="alternatives" />
          {t("alternatives")}
        </span>
        <button
          className="route-motion"
          type="button"
          onClick={() => setPaused(!paused)}
        >
          {t(paused ? "playMap" : "pauseMap")}
        </button>
      </div>
    </figure>
  );
}
