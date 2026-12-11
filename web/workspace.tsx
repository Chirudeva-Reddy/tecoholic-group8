import { LazyMotion, MotionConfig } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { copy, type Language } from "./copy";
import {
  workspaceCopy,
  type WorkspaceTranslate,
} from "./components/workspace/copy";
import { ChatComposer } from "./components/workspace/ChatComposer";
import { ChatThread, type Starter } from "./components/workspace/ChatThread";
import { ContextRail } from "./components/workspace/ContextRail";
import { Governance } from "./components/workspace/Governance";
import { governanceStatus } from "./components/workspace/escalation";
import {
  requestJson,
  RequestError,
  sendJson,
  type Decision,
  type DecisionRecord,
  type Product,
} from "./components/workspace/api";
import {
  rememberDecisions,
  rememberedDecisions,
  type Turn,
} from "./components/workspace/conversation";
import {
  emptyParameters,
  exampleParameters,
  exampleProduct,
  incompleteLabels,
  toFacts,
  type Parameters,
} from "./components/workspace/parameters";
import "./components/workspace/workspace.css";

const motionFeatures = () =>
  import("./components/motionFeatures").then(
    ({ default: features }) => features,
  );

export function Workspace({ language }: { language: Language }) {
  return (
    <MotionConfig reducedMotion="user">
      <LazyMotion features={motionFeatures} strict>
        <WorkspaceContent language={language} />
      </LazyMotion>
    </MotionConfig>
  );
}

function WorkspaceContent({ language }: { language: Language }) {
  const [products, setProducts] = useState<Product[]>([]);
  const [productState, setProductState] = useState<
    "loading" | "ready" | "error"
  >("loading");
  const [productRequest, setProductRequest] = useState<number>(0);
  const [parameters, setParameters] = useState<Parameters>(emptyParameters);
  const [question, setQuestion] = useState<string>("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [contextOpen, setContextOpen] = useState<boolean>(
    () => window.matchMedia("(min-width: 901px)").matches,
  );
  const [announcement, setAnnouncement] = useState<
    keyof typeof workspaceCopy | null
  >(null);
  const nextId = useRef<number>(0);
  const input = useRef<HTMLTextAreaElement>(null);
  const list = useRef<HTMLOListElement>(null);
  const t: WorkspaceTranslate = (key) =>
    workspaceCopy[key][language === "ar" ? 1 : 0];
  const number = new Intl.NumberFormat(language === "ar" ? "ar-AE" : "en-AE", {
    maximumFractionDigits: 2,
  });
  const date = new Intl.DateTimeFormat(language === "ar" ? "ar-AE" : "en-AE", {
    dateStyle: "medium",
    timeZone: "UTC",
  });
  const selectedProduct = products.find(
    (item) => item.id === parameters.product,
  );
  const canLoadExample =
    productState === "ready" &&
    products.some((item) => item.id === exampleProduct);
  const missing = incompleteLabels(parameters, t);

  useEffect(() => {
    const controller = new AbortController();
    requestJson<Product[]>("/api/products", { signal: controller.signal })
      .then((items) => {
        setProducts(items);
        setProductState("ready");
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) {
          console.error(error);
          setProductState("error");
        }
      });
    return () => controller.abort();
  }, [productRequest]);

  useEffect(() => {
    const controller = new AbortController();
    const saved = rememberedDecisions();
    void Promise.allSettled(
      saved.map((id) =>
        requestJson<DecisionRecord>("/api/decisions/" + id, {
          signal: controller.signal,
        }),
      ),
    ).then((results) => {
      if (controller.signal.aborted) return;
      const restored = results.flatMap((result): Turn[] => {
        if (result.status === "rejected") {
          console.error(result.reason);
          return [];
        }
        const { snapshot } = result.value;
        return [
          {
            id: ++nextId.current,
            facts: snapshot.facts,
            productName: snapshot.product.name,
            phase: "ready",
            record: result.value,
            draft: "idle",
          },
        ];
      });
      if (restored.length) setTurns((current) => [...restored, ...current]);
      if (restored.length < saved.length) setAnnouncement("restoreError");
    });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    list.current?.lastElementChild?.scrollIntoView({
      block: "start",
      behavior: "instant",
    });
  }, [turns.length]);

  function loadStarter(starter: Starter): void {
    if (starter === "jebel") {
      if (!canLoadExample) return;
      setParameters(exampleParameters);
      setQuestion(t("exampleQuestion"));
    } else {
      setParameters(emptyParameters);
      setContextOpen(true);
      setQuestion(t(starter === "jafza" ? "jafzaQuestion" : "hormuzQuestion"));
    }
    input.current?.focus();
  }

  function openContext(): void {
    setContextOpen(true);
    document.getElementById("context-toggle")?.focus();
  }

  async function analyze(turn: Turn): Promise<void> {
    setAnnouncement("analyzing");
    try {
      const record = await requestJson<DecisionRecord>(
        "/api/decisions",
        sendJson("POST", turn.facts),
      );
      rememberDecisions([...rememberedDecisions(), record.snapshot.id]);
      setTurns((current) =>
        current.map((item) =>
          item.id === turn.id
            ? { ...item, phase: "ready", record, draft: "idle" }
            : item,
        ),
      );
      setAnnouncement("evidenceReady");
    } catch (error: unknown) {
      console.error(error);
      setTurns((current) =>
        current.map((item) =>
          item.id === turn.id ? { ...item, phase: "error" } : item,
        ),
      );
      setAnnouncement("error");
    }
  }

  function send(): void {
    if (!question.trim()) return;
    if (!selectedProduct || missing.length) {
      openContext();
      return;
    }
    const turn: Turn = {
      id: ++nextId.current,
      facts: toFacts(parameters, question.trim()),
      productName: selectedProduct.name,
      phase: "loading",
    };
    setTurns((current) => [...current, turn]);
    setQuestion("");
    input.current?.focus({ preventScroll: true });
    if (window.matchMedia("(max-width: 900px)").matches) setContextOpen(false);
    void analyze(turn);
  }

  function retry(turn: Turn): void {
    if (turn.phase !== "error") return;
    setTurns((current) =>
      current.map((item) =>
        item.id === turn.id ? { ...item, phase: "loading" } : item,
      ),
    );
    void analyze(turn);
  }

  async function draft(turn: Turn): Promise<void> {
    if (turn.phase !== "ready" || turn.draft === "loading") return;
    const update = (
      change: Partial<Pick<typeof turn, "record" | "draft">>,
    ): void =>
      setTurns((current) =>
        current.map((item) =>
          item.id === turn.id && item.phase === "ready"
            ? { ...item, ...change }
            : item,
        ),
      );
    update({ draft: "loading" });
    setAnnouncement("planPending");
    try {
      const record = await requestJson<DecisionRecord>(
        "/api/decisions/" + turn.record.snapshot.id + "/plan",
        sendJson("POST", { language }),
      );
      update({ record, draft: "idle" });
      setAnnouncement("planReady");
    } catch (error: unknown) {
      const unavailable = error instanceof RequestError && error.status === 503;
      if (!unavailable) console.error(error);
      update({ draft: unavailable ? "unavailable" : "error" });
      setAnnouncement(unavailable ? "missing" : "serviceError");
    }
  }

  async function review(
    turn: Turn,
    recommendation: string,
    decision: Decision,
    reason: string,
  ): Promise<void> {
    if (turn.phase !== "ready") return;
    const record = await requestJson<DecisionRecord>(
      "/api/decisions/" +
        turn.record.snapshot.id +
        "/reviews/" +
        recommendation,
      sendJson("PUT", { decision, reason }),
    );
    setTurns((current) =>
      current.map((item) =>
        item.id === turn.id && item.phase === "ready"
          ? { ...item, record }
          : item,
      ),
    );
  }

  return (
    <main id="main" className="workspace frame" tabIndex={-1}>
      <div className="workspace-heading">
        <h1>{t("title")}</h1>
      </div>
      <div className="workspace-grid">
        <ContextRail
          t={t}
          synthetic={copy.synthetic[language]}
          products={products}
          productState={productState}
          parameters={parameters}
          onParameters={setParameters}
          loadExample={() => loadStarter("jebel")}
          open={contextOpen}
          onOpen={setContextOpen}
          status={governanceStatus(turns.at(-1))}
          retryProducts={() => {
            setProductState("loading");
            setProductRequest((request) => request + 1);
          }}
        />
        <div className="workspace-conversation">
          <ChatThread
            t={t}
            intro={t("intro")}
            synthetic={copy.synthetic[language]}
            turns={turns}
            language={language}
            number={number}
            date={date}
            canLoadExample={canLoadExample}
            list={list}
            onStarter={loadStarter}
            onRetry={retry}
            onDraft={(turn) => void draft(turn)}
            onReview={review}
          />
          <ChatComposer
            t={t}
            input={input}
            question={question}
            onQuestion={setQuestion}
            missing={missing}
            disabled={!question.trim() || productState !== "ready"}
            onContext={openContext}
            onSend={send}
          />
        </div>
      </div>
      <Governance language={language} t={t} />
      <p className="workspace-sr-only" role="status" aria-live="polite">
        {announcement && t(announcement)}
      </p>
    </main>
  );
}
