import { Header } from '@/components/Header';
import { Hero } from '@/components/Hero';
import { About } from '@/components/About';
import { Skills } from '@/components/Skills';
import { Portfolio } from '@/components/Portfolio';
import { Footer } from '@/components/Footer';

import { safeFetch } from '@/lib/sanity';
import {
  fallbackAbout,
  fallbackProjects,
  fallbackSkills,
  type AboutDoc,
  type ProjectDoc,
  type SkillDoc,
} from '@/lib/fallback-data';

/**
 * Every section renders from Sanity when it is configured, and from
 * `lib/fallback-data.ts` when it is not. A fresh clone with no environment
 * variables therefore runs immediately, and adding the three keys in
 * `.env.local` switches it to the CMS with no component changes.
 */
const ABOUT_QUERY = `*[_type == "about"][0]{ heading, paragraphs }`;
const SKILLS_QUERY = `*[_type == "skillGroup"] | order(order asc){ title, items }`;
const PROJECTS_QUERY = `*[_type == "project"] | order(order asc){ title, summary, detail, proves, tags, "link": link }`;

export const revalidate = 60;

export default async function Page() {
  const [about, skills, projects] = await Promise.all([
    safeFetch<AboutDoc>(ABOUT_QUERY),
    safeFetch<SkillDoc[]>(SKILLS_QUERY),
    safeFetch<ProjectDoc[]>(PROJECTS_QUERY),
  ]);

  return (
    <main id="top" className="relative scroll-smooth">
      <Header />
      <Hero />
      <About doc={about ?? fallbackAbout} />
      <Skills groups={skills && skills.length ? skills : fallbackSkills} />
      <Portfolio projects={projects && projects.length ? projects : fallbackProjects} />
      <Footer />
    </main>
  );
}
