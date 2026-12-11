import { ComparisonStrip } from "./ComparisonStrip";
import { AnimatePresence, useReducedMotion } from "motion/react";
import { useCallback, useRef, useState } from "react";
import { gsap } from "gsap";
import { useGSAP } from "@gsap/react";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { HeroSection } from "./HeroSection";
import { LaunchScreen, launchSessionKey } from "./LaunchScreen";
import type { Language, Translate } from "../copy";
import { ShowcaseSection } from "./ShowcaseSection";
import { CorridorTopology } from "./CorridorTopology";
import { CapabilityGrid } from "./CapabilityGrid";

const modules = [
  {
    title: "visibility",
    body: "visibilityBody",
    cta: "compare",
    href: "/workspace",
  },
  {
    title: "evidence",
    body: "evidenceBody",
    cta: "inspect",
    href: "/workspace",
  },
  {
    title: "review",
    body: "reviewBody",
    cta: "approvals",
    href: "#planner-review",
  },
] as const;

gsap.registerPlugin(useGSAP, ScrollTrigger);

export function Landing({ t, language }: { t: Translate; language: Language }) {
  const main = useRef<HTMLElement>(null);
  const reduced = useReducedMotion();
  const [launch, setLaunch] = useState<boolean>(
    () =>
      !window.location.hash && sessionStorage.getItem(launchSessionKey) !== "1",
  );
  const dismissLaunch = useCallback(() => setLaunch(false), []);
  const showLaunch: boolean = launch && !reduced;
  useGSAP(
    () => {
      if (!main.current) return;
      const media = gsap.matchMedia();
      media.add(
        "(prefers-reduced-motion: no-preference)",
        () => {
          if (language === "en") {
            const letters: number = t("headline").length;
            const headline = gsap.timeline();
            for (let index: number = 0; index < letters; index += 1) {
              headline.fromTo(
                `.echo-letter[data-letter-index="${index}"]`,
                { opacity: 0 },
                { opacity: 1, duration: 0.3 },
                Math.min(index, letters - 1 - index) * 0.35,
              );
            }
          } else {
            gsap.fromTo(".echo", { opacity: 0 }, { opacity: 1, duration: 1.8 });
          }
          gsap.to(".hero-contour-lines", {
            x: 42,
            y: -24,
            duration: 7,
            ease: "sine.inOut",
            repeat: -1,
            yoyo: true,
          });
          gsap.to(".hero-content", {
            y: -75,
            opacity: 0.35,
            ease: "none",
            scrollTrigger: {
              trigger: ".hero",
              start: "top top",
              end: "bottom top",
              scrub: true,
            },
          });
          const targets: readonly string[] = [
            ".showcase-heading",
            ".comparison-note",
            ".capabilities > h2",
          ];
          targets.forEach((selector: string) => {
            gsap.utils
              .toArray<HTMLElement>(selector, main.current)
              .forEach((element: HTMLElement) => {
                gsap.fromTo(
                  element,
                  { y: 42, opacity: 0.55 },
                  {
                    y: 0,
                    opacity: 1,
                    ease: "none",
                    scrollTrigger: {
                      trigger: element,
                      start: "top 95%",
                      end: "top 65%",
                      scrub: true,
                    },
                  },
                );
              });
          });
          gsap.fromTo(
            ".comparison .section-heading",
            { x: -100, opacity: 0.25, scale: 0.94 },
            {
              x: 0,
              opacity: 1,
              scale: 1,
              ease: "power3.out",
              scrollTrigger: {
                trigger: ".comparison",
                start: "top 90%",
                end: "top 40%",
                scrub: true,
              },
            },
          );
          gsap.utils
            .toArray<HTMLElement>(".comparison-table tr", main.current)
            .forEach((row: HTMLElement) => {
              const cells: HTMLElement[] = gsap.utils.toArray<HTMLElement>(
                "th, td",
                row,
              );
              gsap.fromTo(
                cells,
                { y: 55, opacity: 0.15, rotationX: -12 },
                {
                  y: 0,
                  opacity: 1,
                  rotationX: 0,
                  stagger: 0.13,
                  ease: "power3.out",
                  scrollTrigger: {
                    trigger: row,
                    start: "top 95%",
                    end: "bottom 70%",
                    scrub: true,
                  },
                },
              );
            });
          gsap.fromTo(
            ".thesis",
            { y: 100, opacity: 0.2, scale: 0.96 },
            {
              y: 0,
              opacity: 1,
              scale: 1,
              duration: 2.2,
              ease: "back.out(1.2)",
              scrollTrigger: {
                trigger: ".narrative",
                start: "top 85%",
                toggleActions: "play none none reverse",
              },
            },
          );
          const mapEntrance = gsap.timeline({
            scrollTrigger: {
              trigger: ".route-card",
              start: "top 85%",
              toggleActions: "play none none reverse",
            },
          });
          mapEntrance
            .fromTo(
              ".route-card",
              { y: 65, opacity: 0.5 },
              { y: 0, opacity: 1, duration: 1.8, ease: "power2.out" },
            )
            .fromTo(
              ".map-geography, .map-rings",
              { opacity: 0.25, scale: 0.96, transformOrigin: "center center" },
              {
                opacity: 1,
                scale: 1,
                duration: 2.1,
                stagger: 0.18,
                ease: "power2.out",
              },
              0,
            )
            .fromTo(
              ".route-map .hub",
              { opacity: 0, scale: 0.8, transformOrigin: "center center" },
              {
                opacity: 1,
                scale: 1,
                duration: 1.2,
                stagger: 0.18,
                ease: "back.out(1.2)",
              },
              0.45,
            );
          gsap.fromTo(
            ".showcase .section-heading",
            { x: language === "ar" ? 100 : -100, opacity: 0.25 },
            {
              x: 0,
              opacity: 1,
              duration: 2,
              ease: "power3.out",
              scrollTrigger: {
                trigger: ".showcase .section-heading",
                start: "top 90%",
                toggleActions: "play none none reverse",
              },
            },
          );
          const workflowEntrance = gsap.timeline({
            scrollTrigger: {
              trigger: ".workflow-preview",
              start: "top 90%",
              toggleActions: "play none none reverse",
            },
          });
          workflowEntrance
            .fromTo(
              ".workflow-preview",
              { y: 70, opacity: 0.5 },
              { y: 0, opacity: 1, duration: 1.8, ease: "power2.out" },
            )
            .fromTo(
              ".preview-intro, .preview-steps, .preview-body, .workflow-preview > .button",
              { y: 30, opacity: 0.45 },
              {
                y: 0,
                opacity: 1,
                duration: 1.25,
                stagger: 0.2,
                ease: "power2.out",
              },
              0.2,
            );
          gsap.utils
            .toArray<HTMLElement>(".principles article", main.current)
            .forEach((element: HTMLElement, index: number) => {
              gsap.fromTo(
                element,
                { x: 180, opacity: 0 },
                {
                  x: 0,
                  opacity: 1,
                  duration: 2.4,
                  delay: index * 0.2,
                  ease: "power2.out",
                  scrollTrigger: {
                    trigger: element,
                    start: "top 95%",
                    toggleActions: "play none none reverse",
                  },
                },
              );
            });
          gsap.fromTo(
            ".showcase-media",
            { y: 45, opacity: 0.5 },
            {
              y: 0,
              opacity: 1,
              duration: 1.2,
              stagger: 0.15,
              ease: "back.out(1.4)",
              scrollTrigger: {
                trigger: ".showcase-grid",
                start: "top 90%",
                toggleActions: "play none none reverse",
                invalidateOnRefresh: true,
              },
            },
          );
          gsap.fromTo(
            ".module",
            {
              xPercent: (index: number) => (index === 0 ? -16 : 16),
              yPercent: (index: number) => (index === 2 ? 18 : -18),
              opacity: 0.35,
            },
            {
              xPercent: 0,
              yPercent: 0,
              opacity: 1,
              duration: 1.7,
              stagger: 0.12,
              ease: "power3.inOut",
              scrollTrigger: {
                trigger: ".modules",
                start: "top 90%",
                toggleActions: "play none none reverse",
              },
            },
          );
        },
        main,
      );
      return () => media.revert();
    },
    { scope: main, dependencies: [language], revertOnUpdate: true },
  );
  return (
    <main id="main" tabIndex={-1} ref={main}>
      <AnimatePresence>
        {showLaunch && <LaunchScreen t={t} onFinish={dismissLaunch} />}
      </AnimatePresence>
      <HeroSection t={t} language={language} />
      <section
        id="telemetry"
        className="narrative frame"
        aria-labelledby="narrative-title"
      >
        <h2 className="thesis" id="narrative-title">
          {t("quoteStart")}
          {t("quoteArabicLead")}
          <em>{t("quoteAccent")}</em>
          {t("quoteEnd")}
        </h2>
        <div className="principles">
          {modules.map(({ title, body }) => (
            <article
              key={title}
              id={title === "review" ? "planner-review" : undefined}
            >
              <h3>{t(title)}</h3>
              <p>{t(body)}</p>
            </article>
          ))}
        </div>
      </section>
      <CorridorTopology t={t} />
      <ShowcaseSection t={t} language={language} />
      <ComparisonStrip t={t} />
      <CapabilityGrid t={t} modules={modules} />
    </main>
  );
}
