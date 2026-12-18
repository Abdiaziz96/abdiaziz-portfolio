# The portfolio site

A static site. No build step, no framework, no dependencies. Open `index.html` in a browser and it runs; upload the folder to any host and it is live.

```
portfolio/
├── index.html          hero, the route strip, the work register, contact
├── cv.html             the full CV, matching the reconciled timeline
├── work/
│   └── freight.html    the flagship case study
├── assets/
│   ├── styles.css      the whole design system, one file
│   └── site.js         ~30 lines: the route strip reveal
└── README.md           this file
```

---

## Why there is no build step

The build specification in `../07-portfolio-spec.md` called for Astro. This is hand-written HTML instead, for three reasons:

1. **It opens right now.** Double-click `index.html`. No `npm install`, no dev server, no terminal. Given how much we have already spent on tooling, that mattered more than the framework.
2. **Nothing to break in six months.** No dependency tree, no major-version upgrade before a job interview, no lockfile.
3. **It is already fast.** No JavaScript framework, no hydration, no bundle. The only script on the site is 30 lines for one animation.

If you later want the Astro version — content collections, MDX write-ups, an automated CV-to-PDF pipeline — `07-portfolio-spec.md` still describes it and this site is a faithful visual reference for it. Nothing here is wasted.

---

## The design

**The traffic census.** The visual language comes from the subject rather than from a template: a published road-traffic census tabulation. Cool grey-green paper like an Ordnance Survey map, one signal green taken from a UK primary route sign, heavy grotesque type, and figures set in a monospace face because numbers in a table have to align.

| Token | Light | Dark | Used for |
|---|---|---|---|
| `--paper` | `#E3E6E1` | `#121614` | Page. Not white, not cream. |
| `--surface` | `#EFF1ED` | `#191F1B` | Callouts and raised blocks |
| `--ink` | `#171B18` | `#E5E9E4` | Headings and body |
| `--muted` | `#57625A` | `#96A29A` | Secondary text |
| `--green` | `#00693C` | `#35B073` | The single accent |
| `--amber` | `#A9660A` | `#D79A2B` | "In progress" status only — semantic, never decorative |

Type: **Archivo** for everything, **JetBrains Mono** for figures and dates. Two families. Both load from Google Fonts with local fallbacks, so the site still reads correctly offline.

**The one bold move is the route strip** — his six career stops on a single measured line, the last node drawn hollow because the timeline has not finished. Everything around it is quiet on purpose. That is the only place the design raises its voice.

### Deliberate decisions

- **No all-caps eyebrow labels, no middle-dot metadata strings, no trailing arrows on links, no rounded equal-weight cards.** These are the current tells of a generated page. The work register is rows, not cards.
- **Whitespace is the design.** The wide empty right-hand column is intentional.
- **Motion is one orchestrated moment.** The route strip draws itself when it scrolls into view, and nothing else animates on scroll. `prefers-reduced-motion` disables it completely.
- **The green is used sparingly.** If two things on a screen are green, they are related.

---

## Adding the four remaining case studies

`work/freight.html` is the template. Copy it, change the title, the metadata table and the five sections — question, data, method, findings, limitations — and link it from the matching row in `index.html`.

Keep the footer line about open data on every project page. It is the thing that separates this from a portfolio of screenshots.

---

## Publishing it

Any of these will host it free. In each case you upload the `portfolio` folder and the site is live at that URL.

| Host | How |
|---|---|
| **Cloudflare Pages** | Connect the repository, leave the build command empty, set the output directory to `portfolio` |
| **GitHub Pages** | Push the folder, then Settings → Pages → deploy from branch, folder `/portfolio` |
| **Netlify** | Drag the `portfolio` folder onto the deploy area |

### Before it goes live, three things need filling in

1. **Email address** — appears in three places: the hero facts table on `index.html`, and the footer of both other pages. Search the files for `to be added`.
2. **Repository links** — the GitHub URL, once the projects are pushed.
3. **The flagship links** — code, dashboard and write-up, on `work/freight.html`.

Also give the site its own `og:image` when you have a screenshot you like.

---

## What must not change

- **Every date on this site matches `../01-timeline-reconciled.md` exactly.** If you correct a date in one place, correct it in both. A recruiter comparing the site against the CV is the single most likely way this portfolio gets read.
- **Do not add Power BI, DAX or pandas to the skills list** until the Power BI project is finished and PL-300 is passed. They are under "Studying now", which is honest and still gets the keyword on the page.
- **Do not add metrics that are not reproducible.** Every number on this site should be produced by a script from a file that can be re-downloaded. No "increased efficiency by 75%".
- **No employer data.** Nothing from DHL systems, routes, customers or rates. Contract clauses 19 and 26 both bite, and the project pages say so explicitly.

---

## Checking it still works

There is no test suite. There does not need to be one for four pages. What is worth a look before you send the link to anyone:

- Open it at a narrow width. There must be no horizontal scrolling.
- Tab through it with the keyboard. Every control should show a visible focus ring.
- Turn on your operating system's dark mode. Every page should still be readable.
- Click every link. Four pages, so this takes a minute.
