export type Language = "en" | "ar";
type Message = Record<Language, string>;

export const copy = {
  skip: { en: "Skip to content", ar: "انتقل إلى المحتوى" },
  navigation: { en: "Main navigation", ar: "التنقل الرئيسي" },
  menu: { en: "Menu", ar: "القائمة" },
  home: { en: "Masar home", ar: "الصفحة الرئيسية لمسار" },
  brand: { en: "MASAR", ar: "مسار" },
  skipLaunch: { en: "Skip intro", ar: "تخطَّ المقدّمة" },
  headline: { en: "RESILIENCE", ar: "المرونة" },
  mapTitle: { en: "Gulf supply routes", ar: "مسارات الإمداد في الخليج" },
  mapDescription: {
    en: "Schematic of the inbound route through the Strait of Hormuz to Jebel Ali, with illustrative alternatives via Khalifa Port, Khor Fakkan and DWC sea-air.",
    ar: "مخطط لمسار الشحن الوارد عبر مضيق هرمز إلى جبل علي، مع بدائل توضيحية عبر ميناء خليفة وخورفكان ومسار الشحن البحري الجوي عبر دبي ورلد سنترال.",
  },
  schematic: { en: "Illustrative map", ar: "خريطة توضيحية" },
  gulf: { en: "THE GULF", ar: "الخليج" },
  jebelAli: { en: "Jebel Ali", ar: "جبل علي" },
  khalifa: { en: "Khalifa Port", ar: "ميناء خليفة" },
  khorFakkan: { en: "Khor Fakkan", ar: "خورفكان" },
  dwc: { en: "DWC sea-air", ar: "دبي ورلد سنترال" },
  pauseMap: { en: "Pause animation", ar: "أوقف الحركة" },
  playMap: { en: "Play animation", ar: "شغّل الحركة" },
  inbound: { en: "Inbound corridor", ar: "مسار الشحن الوارد" },
  alternatives: { en: "Recovery routes", ar: "مسارات التعافي" },
  eyebrow: {
    en: "Supply chain planning in Dubai",
    ar: "تخطيط سلاسل الإمداد في دبي",
  },
  subtitle: {
    en: "Assess stockout risk and review cited recovery options when shipments are delayed.",
    ar: "قيّم مخاطر نفاد المخزون وراجع خيارات التعافي المدعومة بالمصادر عند تأخّر الشحنات.",
  },
  telemetry: { en: "Principles", ar: "المبادئ" },
  topology: { en: "Showcase", ar: "استعراض السيناريو" },
  intelligence: { en: "Capabilities", ar: "القدرات" },
  workflow: { en: "Workflow", ar: "سير العمل" },
  demo: { en: "Open copilot", ar: "افتح المساعد" },
  quoteStart: {
    en: "A delay at the port can expose ",
    ar: "قد يكشف التأخير في الميناء عن ",
  },
  quoteAccent: { en: "unseen", ar: "خفية" },
  quoteEnd: {
    en: " dependencies across the supply chain.",
    ar: " في شبكة الإمداد.",
  },
  quoteArabicLead: { en: "", ar: "روابط " },
  context: { en: "Follow the disruption", ar: "تتبّع أثر الاضطراب" },
  visibility: { en: "Inventory exposure", ar: "مخاطر المخزون" },
  visibilityBody: {
    en: "Identify which products could run short when a shipment slips.",
    ar: "حدّد المنتجات المعرّضة لنقص المخزون عند تأخّر الشحنة.",
  },
  evidence: { en: "Policy evidence", ar: "الأدلة من السياسات" },
  evidenceBody: {
    en: "Find the policy and contract passages relevant to a recovery decision.",
    ar: "اعثر على بنود السياسات والعقود ذات الصلة بقرار التعافي.",
  },
  review: { en: "Planner review", ar: "مراجعة المخطّط" },
  reviewBody: {
    en: "Compare recovery options and decide which actions to approve.",
    ar: "قارن خيارات التعافي وحدّد الإجراءات التي ستوافق عليها.",
  },
  port: { en: "Jebel Ali container terminal", ar: "محطة الحاويات في جبل علي" },
  portAlt: {
    en: "Illustrative aerial view of a Gulf container port",
    ar: "مشهد جوي توضيحي لميناء حاويات في الخليج",
  },
  yard: { en: "Container yard", ar: "ساحة الحاويات" },
  yardAlt: {
    en: "Illustrative view between stacked freight containers",
    ar: "مشهد توضيحي بين صفوف حاويات الشحن",
  },
  strait: { en: "Strait of Hormuz", ar: "مضيق هرمز" },
  straitAlt: {
    en: "Illustrative satellite-style view inspired by the Strait of Hormuz",
    ar: "مشهد توضيحي بأسلوب صور الأقمار الصناعية مستوحى من مضيق هرمز",
  },
  imagery: {
    en: "AI-generated illustrations",
    ar: "صور توضيحية مولّدة بالذكاء الاصطناعي",
  },
  scenario: { en: "Jebel Ali delay", ar: "تأخّر شحنة جبل علي" },
  delayStep: { en: "Shipment documents", ar: "مستندات الشحنة" },
  stockStep: { en: "Stock and evidence", ar: "المخزون والأدلة" },
  recoveryStep: { en: "Planner review", ar: "مراجعة المخطّط" },
  delayDescription: {
    en: "A sample bill of lading sets the baseline for a shipment through Jebel Ali. Compare the revised arrival with the delivery terms.",
    ar: "تحدّد بوليصة الشحن النموذجية الموعد الأصلي لشحنة تمرّ عبر جبل علي. قارن موعد الوصول المعدّل بشروط التسليم.",
  },
  stockDescription: {
    en: "At the scenario’s daily demand, inventory runs out before the delayed shipment arrives. The sample contract calls for checking stock cover.",
    ar: "وفق الطلب اليومي في السيناريو، ينفد المخزون قبل وصول الشحنة المتأخرة. ينصّ العقد النموذجي على تقدير مدة تغطية المخزون.",
  },
  recoveryDescription: {
    en: "Review Khalifa Port and DWC sea-air separately. The cyan curve illustrates a possible buffer.",
    ar: "راجع خيارَي ميناء خليفة والشحن البحري الجوي عبر مطار دبي ورلد سنترال كلّاً على حدة. يوضّح المنحنى الفيروزي احتياطياً محتملاً.",
  },
  costEvidence: {
    en: "Sample landed-cost worksheet: verify freight, handling and applicable duties.",
    ar: "كشف نموذجي لتكلفة الوصول: تحقّق من تكاليف الشحن والمناولة والرسوم الجمركية المستحقّة.",
  },
  sourceExcerpt: {
    en: "Section 16.6 asks planners to estimate how long stock will last and assess whether alternative sourcing or temporary procurement is needed.",
    ar: "يدعو البند ١٦٫٦ المخطّطين إلى تقدير مدة كفاية المخزون وتقييم الحاجة إلى مصدر بديل أو شراء مؤقّت.",
  },
  demoApproval: {
    en: "Approve options in this simulation",
    ar: "وافِق على الخيارات في هذه المحاكاة",
  },
  demoApprovalScope: {
    en: "Selections only affect this preview.",
    ar: "تؤثّر اختياراتك في هذه المعاينة فقط.",
  },
  dwcOption: {
    en: "DWC sea-air",
    ar: "الشحن البحري الجوي عبر مطار دبي ورلد سنترال",
  },
  comparisonTitle: {
    en: "How each assistant handles a shortage",
    ar: "كيف يتعامل كل مساعد مع نقص المخزون",
  },
  comparisonScope: { en: "Starting point", ar: "نقطة البداية" },
  masarScope: {
    en: "A shipment disruption and an inventory snapshot. The demo runs independently of Oracle Fusion.",
    ar: "اضطراب في الشحنة وبيانات المخزون وقت التحليل. تعمل النسخة التجريبية بصورة مستقلة عن أوراكل فيوجن.",
  },
  oracleScope: {
    en: "Inventory shortages within Fusion Cloud SCM, including warehouse, PAR and Kanban locations.",
    ar: "نقص المخزون داخل أوراكل فيوجن لإدارة سلاسل الإمداد، بما في ذلك المستودعات ومواقع PAR وكانبان.",
  },
  comparisonEvidence: { en: "Analysis", ar: "التحليل" },
  masarEvidence: {
    en: "Deterministic stockout calculations and cited excerpts from the indexed policy and contract documents.",
    ar: "حسابات محدّدة لنفاد المخزون ومقتطفات موثّقة من السياسات والعقود المفهرسة.",
  },
  oracleEvidence: {
    en: "Evaluates inbound supply, substitutes and transfers, then recommends a requisition if internal options are insufficient.",
    ar: "يقيّم الإمدادات الواردة والبدائل والتحويلات، ثم يقترح طلب شراء إذا لم تكفِ الخيارات الداخلية.",
  },
  comparisonDecision: { en: "Approval", ar: "الموافقة" },
  masarDecision: {
    en: "Drafts a plan for human review. The simulation shows how a planner could approve options individually.",
    ar: "يُعدّ مسودة خطة يراجعها المخطّط. توضّح المحاكاة كيف يمكنه الموافقة على كل خيار على حدة.",
  },
  oracleDecision: {
    en: "Executes the full recommendation list after batch approval in 26B.",
    ar: "ينفّذ قائمة التوصيات كاملة بعد الموافقة عليها دفعةً واحدة في الإصدار 26B.",
  },
  oracleSource: {
    en: "Oracle 26B release note",
    ar: "ملاحظات إصدار أوراكل 26B",
  },
  workspaceLoading: {
    en: "Opening the workspace…",
    ar: "جارٍ فتح مساحة العمل…",
  },
  recoverySource: {
    en: "Sample contract · p. 7, §16.6",
    ar: "العقد النموذجي · ص ٧، البند ١٦٫٦",
  },
  mediaTitle: {
    en: "Along the supply corridor",
    ar: "على امتداد مسار الإمداد",
  },
  daysLate: { en: "days late", ar: "أيام تأخير" },
  stockDays: { en: "days of stock", ar: "أيام تغطية" },
  reviewOptions: { en: "Compare options", ar: "قارن البدائل" },
  chartDescription: {
    en: "Synthetic inventory falls to zero on day three. The delayed shipment is due on day five. The recovery view illustrates a hypothetical buffer.",
    ar: "ينفد المخزون في هذا السيناريو الاصطناعي في اليوم الثالث، ومن المقرر وصول الشحنة المتأخرة في اليوم الخامس. يعرض خيار التعافي احتياطياً افتراضياً.",
  },
  chartInventory: { en: "INVENTORY POSITION", ar: "حالة المخزون" },
  chartUnits: { en: "units", ar: "وحدة" },
  chartStockout: { en: "Stockout", ar: "نفاد المخزون" },
  chartArrival: { en: "DELAYED ARRIVAL", ar: "وصول الشحنة المتأخرة" },
  chartHypothetical: { en: "ILLUSTRATIVE BUFFER", ar: "احتياطي توضيحي" },
  day: { en: "Day", ar: "اليوم" },
  synthetic: { en: "Synthetic scenario", ar: "سيناريو ببيانات اصطناعية" },
  stock: { en: "On hand", ar: "المخزون الحالي" },
  demand: { en: "Daily demand", ar: "الطلب اليومي" },
  cover: { en: "Days of cover", ar: "أيام تغطية المخزون" },
  arrival: { en: "Stock at arrival", ar: "المخزون عند الوصول" },
  shortage: { en: "Units short", ar: "الوحدات الناقصة" },
  modules: { en: "From delay to decision", ar: "من التأخير إلى القرار" },
  compare: { en: "Compare stock exposure", ar: "قارن أثر التأخير" },
  inspect: { en: "Review evidence", ar: "راجع الأدلة" },
  approvals: {
    en: "See what planners review",
    ar: "اطّلع على دور المخطّط في المراجعة",
  },
  footerDescription: {
    en: "A supply chain disruption copilot for Dubai logistics planners.",
    ar: "مساعد لمخطّطي الخدمات اللوجستية في دبي للتعامل مع اضطرابات الإمداد.",
  },
  architecture: { en: "Architecture", ar: "البنية التقنية" },
  tools: { en: "Inventory tool", ar: "أداة المخزون" },
  retrieval: { en: "Document retrieval", ar: "استرجاع المستندات" },
  resources: { en: "Resources", ar: "الموارد" },
  evaluation: { en: "Baseline scenarios", ar: "سيناريوهات المقارنة" },
  project: { en: "Project", ar: "المشروع" },
  capstone: {
    en: "BITS Pilani Dubai × Tecoholic",
    ar: "معهد بيرلا للتكنولوجيا والعلوم في دبي × تيكوهوليك",
  },
  repository: { en: "GitHub repository", ar: "مستودع GitHub" },
} satisfies Record<string, Message>;

export type CopyKey = keyof typeof copy;
export type Translate = (key: CopyKey) => string;
