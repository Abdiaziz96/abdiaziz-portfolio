# Abdirahman Abdiaziz — portfolio

Next.js 14 · TypeScript · Tailwind · framer-motion · Sanity

A replication of the reference portfolio at
`https://next-portfolio-alpha-pearl.vercel.app`, rebuilt from measurements taken
off the live site rather than from a screenshot.

---

## Quick start

```bash
npm install
npm run dev          # http://localhost:3000
```

It runs with **no configuration**. Every section renders from
`lib/fallback-data.ts` until you add Sanity keys.

---

## What was measured, not guessed

The tokens and motion below were extracted from the reference's compiled
stylesheet and from its live computed styles, sampled every 100ms across the
first 2.6 seconds of load.

### Palette

| Token | Value | Where it came from |
|---|---|---|
| Accent | `#4682B4` | appears 15× in their CSS |
| Light surface | `#fafafa` | `bg-[#fafafa]` on `#main` |
| Dark surface | `#0B111E` | `dark:bg-[#0B111E]` |
| Dark card | `#111A2E` | `dark:bg-[#111A2E]` |
| Ring stroke | `#93c5fd` | ring borders |
| Font | Poppins | self-hosted at `/fonts/Poppins-Regular.ttf` |

### Motion

| Effect | Measured value | Implemented in |
|---|---|---|
| Socials entrance | `opacity 0→1`, `scale 0.5→1`, `x −50→0`, settles ~800ms | `components/Header.tsx` |
| Contact entrance | `opacity 0→1`, `scale 0.5→1`, `x +500→0`, settles ~800ms | `components/Header.tsx` |
| Hover (icons) | `color, background-color, border-color` 300ms `cubic-bezier(0.4, 0, 0.2, 1)` | `.hover-lift` in `app/globals.css` |
| Hover (nav) | 150ms `cubic-bezier(0.4, 0, 0.2, 1)` | `.hero-button` in `app/globals.css` |
| Pulse ring | 650px, 2s `cubic-bezier(0.4, 0, 0.6, 1)` infinite | `components/Hero.tsx` |
| Ping ring | 200px, 1s `cubic-bezier(0, 0, 0.2, 1)` infinite | `components/Hero.tsx` |
| Typewriter cursor | 0.8s infinite | `typewriter-cursor` in `app/globals.css` |

The reference uses **framer-motion** — the tell is the inline
`style="opacity: 1; transform: none;"` it leaves on elements once an entrance
finishes. It also ships `animate-ping`, `animate-pulse` and a blinking-cursor
class, which is where the looping effects come from.

---

## Trace log — every file created

| File | Purpose |
|---|---|
| `package.json` | Next 14, React 18, framer-motion, lucide-react, react-icons, typewriter-effect, @sanity/client, tailwind-scrollbar |
| `tsconfig.json` | strict mode, `@/*` path alias |
| `next.config.mjs` | allows `cdn.sanity.io` images |
| `postcss.config.mjs` | Tailwind + autoprefixer |
| `tailwind.config.ts` | palette, Poppins, easing/duration tokens, `blink` keyframes |
| `.gitignore` | node_modules, `.next`, `.env.local` |
| `.env.local.example` | Sanity template with instructions |
| `.env.local` | blank copy so the app runs immediately |
| `app/globals.css` | Tailwind layers, `.hover-lift`, `.hero-button`, `.typewriter-cursor`, reduced-motion guard |
| `app/layout.tsx` | metadata, Poppins, scroll-smooth |
| `app/page.tsx` | server component — Sanity with fallback per section |
| `lib/sanity.ts` | client factory, `isSanityConfigured`, `safeFetch` |
| `lib/fallback-data.ts` | all content, typed, same shape as the CMS docs |
| `components/Header.tsx` | staggered framer-motion socials (left) + contact (right) |
| `components/Hero.tsx` | pulse ring, ping ring, portrait, typewriter, nav, floating home anchor |
| `components/Section.tsx` | shared scroll-reveal wrapper and variants |
| `components/About.tsx` | paragraphs, staggered |
| `components/Skills.tsx` | grouped tiles, lift on hover |
| `components/Portfolio.tsx` | project cards with "Solutions engineering —" line |
| `components/Footer.tsx` | dark contact section + all 7 repositories |
| `sanity/schemas/index.ts` | `about`, `skillGroup`, `project` document schemas |

---

## Sanity

The schemas live in `sanity/schemas/index.ts`. They are typed against a local
structural type, so they compile without the Studio installed.

To switch the site to the CMS:

1. Create a project at **sanity.io/manage**
2. Copy `.env.local.example` to `.env.local` and fill in the three values
3. Restart `npm run dev`

`lib/sanity.ts` uses `safeFetch`, so a Sanity outage falls back to local data
rather than producing an error page.

To run the embedded Studio instead:

```bash
npx sanity@latest init --env
```

and point it at `schemaTypes` from `sanity/schemas/index.ts`.

---

## Not replicated

- **The portrait photo.** The hero renders a monogram. Drop an image at
  `public/portrait.jpg` and swap it in `components/Hero.tsx`.
- **Dark-mode toggle.** The dark palette is implemented and applies via
  `prefers-color-scheme`, but there is no manual switch in the header.
- **Pixel-level hero spacing.** Section and ring sizes match the measured
  values; individual margins are close rather than exact.

---

## Deploy

```bash
npm run build
```

Then push to GitHub and import the repo at **vercel.com/new**. Set the three
Sanity variables under Project → Settings → Environment Variables if you are
using the CMS.
