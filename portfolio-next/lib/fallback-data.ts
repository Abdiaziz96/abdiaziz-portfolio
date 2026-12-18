/**
 * Local fallback content.
 *
 * Used whenever Sanity is not configured. Identical shape to the CMS
 * documents, so swapping to Sanity changes nothing in the components.
 */

export type AboutDoc = {
  heading: string;
  paragraphs: string[];
};

export type SkillDoc = { title: string; items: string[] };

export type ProjectDoc = {
  title: string;
  summary: string;
  detail?: string;
  proves: string;
  tags: string[];
  link?: string;
  order: number;
};

export const fallbackAbout: AboutDoc = {
  heading: 'About',
  paragraphs: [
    "Solutions Engineer. I work between the commercial question and the technical answer — scoping what a customer actually needs, designing something that fits, documenting it so everyone agrees on what was built, and then building it.",
    "At Confused.com I turned requirements raised by product and customer stakeholders into specifications a build team could deliver against. At CeRID in Nairobi I sat with the teams who owned the data until it was reportable. At Tech&City, the consultancy I co-founded, I assessed how organisations actually used their systems and wrote plain-language assessments of where the process was failing.",
    "Nine systems designed and built, in TypeScript, React, Next.js and Python. Every one of them documented as well as built, because a solution nobody can read gets rebuilt by the next person who arrives.",
  ],
};

export const fallbackSkills: SkillDoc[] = [
  { title: 'Solution scoping', items: ['Requirements gathering', 'Solution design', 'Feasibility assessment', 'Onboarding plans'] },
  { title: 'Documentation', items: ['Architecture documents', 'Risk models', 'Roadmaps', 'System workflows'] },
  { title: 'Build and delivery', items: ['TypeScript', 'React', 'Next.js', 'Node.js', 'Tailwind CSS', 'REST APIs'] },
  { title: 'Data and reporting', items: ['SQL Server', 'T-SQL', 'Python', 'Tableau', 'Dashboard design'] },
  { title: 'AI and tooling', items: ['MCP tooling', 'Agentic AI', 'Model routing', 'Tool evaluation'] },
  { title: 'Stakeholders', items: ['Technical and non-technical audiences', 'Discovery', 'Demos and training'] },
];

export const fallbackProjects: ProjectDoc[] = [
  {
    title: 'Gatehouse — site access and vehicle movements',
    summary:
      'A phone-first system that records who comes onto an industrial distribution site and what vehicle they move, replacing the paper brief and debrief at the transport desk. Seven role flows, writing one Excel row per movement with a risk score attached.',
    detail:
      'The risk model is a weighted assessment — driver basis, route familiarity over 90 days, running height against signed bridge restrictions, prior incidents and delay — with every weight and threshold documented so the office can argue with it.',
    proves: 'Requirements taken from real operational users, a documented design, and an offline-first constraint designed for the environment rather than the demo.',
    tags: ['Next.js', 'React', 'TypeScript', 'Tailwind', 'Service Worker'],
    order: 1,
  },
  {
    title: 'ReadAlong — live lesson comprehension',
    summary:
      'Students mark where they lose the thread during a lesson and the teacher sees it while the lesson is still running. Separate teacher and student views, a document canvas, and an installable offline-first build.',
    detail: 'At its core it is a capture-design problem: what is the smallest signal a student will actually give you in the moment.',
    proves: 'Data model designed before the interface, with an offline-first architecture chosen because the deployment environment demanded it.',
    tags: ['Vite', 'React', 'PWA', 'Gemini API', 'Express'],
    order: 2,
  },
  {
    title: 'Lung histopathology triage',
    summary:
      'A full path from raw sample data to a reviewable decision: dataset pipeline, triage model, backend API and a dashboard built for a reviewer who is not a data scientist.',
    detail: 'Built to prove the whole chain — ingestion, validation, sampling, inference, storage and presentation, each with its own module.',
    proves: 'The same shape as any reporting integration: raw data in, validated output out, presented to someone whose job is to decide from it.',
    tags: ['Python', 'API', 'Dashboard', 'TypeScript'],
    order: 3,
  },
  {
    title: 'Agentic AI environment',
    summary:
      'A locally-configured agentic AI environment rather than a subscription. Four models routed through OpenRouter, two MCP tool servers wired in over stdio, a shell guard plugin written in JavaScript, and a system-prompt patch layer.',
    detail: 'Routing is decided task by task — cheapest capable model for routine work, a coder model for code, a long-context model for large documents — with cost controls so running four providers stays affordable.',
    proves: 'Tool evaluation, architecture, integration debugging and cost governance.',
    tags: ['OpenRouter', 'MCP', 'Node.js', 'Plugin authoring'],
    order: 4,
  },
  {
    title: 'Harness learning workspace',
    summary:
      'A workspace where the agent itself accumulates knowledge. Every lesson is distilled into a durable note and, where repeatable, a packaged invocable skill.',
    detail: 'A lesson that only lives in a conversation is lost.',
    proves: 'Turning repeatable delivery work into tooling, so the next person does not solve it again.',
    tags: ['Markdown', 'Obsidian', 'Skills'],
    order: 5,
  },
  {
    title: 'Reece Plumbing — client delivery',
    summary:
      'A delivered website for a plumbing business, taken from brief to launch and handed over with the client able to update it themselves.',
    proves: 'Scoping a small commercial brief, agreeing the boundary of the work, and delivering handover rather than a dependency.',
    tags: ['TypeScript', 'Responsive', 'Handover'],
    link: 'https://github.com/Abdiaziz96/Reece-plumbing',
    order: 6,
  },
  {
    title: 'MM Kebab — client delivery',
    summary:
      'A second delivered client site. Same pattern: brief, build, launch, and a client who can run it afterwards without support.',
    proves: 'Repeatable delivery — the second was faster than the first because the process was written down.',
    tags: ['TypeScript', 'Responsive', 'Handover'],
    link: 'https://github.com/Abdiaziz96/MM-Kebab',
    order: 7,
  },
  {
    title: 'Interview assistant',
    summary:
      'An AI-assisted interview tool. The first time a model went into something actually used rather than something being tested.',
    proves: 'Getting a model into a real workflow, which is where most AI conversations fail and most integrations succeed.',
    tags: ['JavaScript', 'LLM API'],
    link: 'https://github.com/Abdiaziz96/interview-assisstant',
    order: 8,
  },
  {
    title: 'The Career workspace',
    summary:
      'A claims register holding every fact about my history with its source and verification status, CV variants generated from HTML to print-perfect PDF, and a deterministic check that runs on every document before it goes out.',
    proves: 'An automated pre-ship gate instead of a manual review.',
    tags: ['Python', 'Playwright', 'HTML/CSS'],
    order: 9,
  },
];

export const repos = [
  { name: 'DHLForms', lang: 'TypeScript', url: 'https://github.com/Abdiaziz96/DHLForms' },
  { name: 'LungCancer', lang: 'TypeScript', url: 'https://github.com/Abdiaziz96/LungCancer' },
  { name: 'ReadAlong', lang: 'TypeScript', url: 'https://github.com/Abdiaziz96/ReadAlong' },
  { name: 'Reece-plumbing', lang: 'TypeScript', url: 'https://github.com/Abdiaziz96/Reece-plumbing' },
  { name: 'MM-Kebab', lang: 'TypeScript', url: 'https://github.com/Abdiaziz96/MM-Kebab' },
  { name: 'interview-assisstant', lang: 'JavaScript', url: 'https://github.com/Abdiaziz96/interview-assisstant' },
  { name: 'RealtimeAI', lang: 'JavaScript', url: 'https://github.com/Abdiaziz96/RealtimeAI' },
];

export const profile = {
  name: 'Abdirahman Abdiaziz',
  role: 'Solutions Engineer',
  rotating: ['Solutions Engineer', 'I solve complex problems', 'I document as well as build'],
  email: 'abdiaziz141024@gmail.com',
  phone: '+44 7576 749072',
  github: 'https://github.com/Abdiaziz96',
  linkedin: 'https://www.linkedin.com/',
  location: 'Bristol, United Kingdom',
};
