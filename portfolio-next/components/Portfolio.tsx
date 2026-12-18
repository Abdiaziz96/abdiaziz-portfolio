'use client';

import { motion } from 'framer-motion';
import { FiArrowUpRight as ArrowUpRight } from 'react-icons/fi';

import { Section, revealItem } from '@/components/Section';
import type { ProjectDoc } from '@/lib/fallback-data';

/**
 * Portfolio cards.
 *
 * White rounded cards, a steel rule along the top, and a lift on hover —
 * matching the reference's card treatment. Staggered in on scroll.
 */
export function Portfolio({ projects }: { projects: ProjectDoc[] }) {
  return (
    <Section id="portfolio" title="Portfolio">
      <div className="grid gap-6 md:grid-cols-2">
        {projects.map((project) => (
          <motion.article
            key={project.title}
            variants={revealItem}
            className="group flex flex-col overflow-hidden rounded-3xl border border-gray-200/70 bg-white shadow-[0_1px_4px_rgba(0,0,0,0.06)] hover-lift hover:-translate-y-1 hover:shadow-[0_18px_44px_rgba(70,130,180,0.18)] dark:border-white/10 dark:bg-surface-card"
          >
            <div className="h-1 w-full bg-steel opacity-85" />
            <div className="flex flex-1 flex-col p-7">
              <h3 className="mb-3 text-[19px] font-semibold leading-snug tracking-[-0.015em] text-black dark:text-white">
                {project.title}
              </h3>
              <p className="mb-3 text-[14px] font-light leading-[1.72] text-gray-600 dark:text-gray-300">
                {project.summary}
              </p>
              {project.detail && (
                <p className="mb-4 text-[14px] font-light leading-[1.72] text-gray-500 dark:text-gray-400">
                  {project.detail}
                </p>
              )}

              <p className="mt-auto border-t border-gray-100 pt-4 text-[13px] font-light leading-snug text-gray-500 dark:border-white/10 dark:text-gray-400">
                <span className="font-medium text-steel">Solutions engineering — </span>
                {project.proves}
              </p>

              <div className="mt-4 flex flex-wrap gap-2">
                {project.tags.map((tag) => (
                  <span
                    key={tag}
                    className="rounded-full bg-steel-wash px-3 py-1 text-[11px] font-light text-[#46617a] dark:bg-white/5 dark:text-gray-300"
                  >
                    {tag}
                  </span>
                ))}
              </div>

              {project.link && (
                <a
                  href={project.link}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="mt-5 inline-flex items-center gap-1.5 text-[12px] font-medium uppercase tracking-[0.1em] text-steel hover:text-steel-deep"
                >
                  Repository
                  <ArrowUpRight className="h-3.5 w-3.5 transition-transform duration-300 group-hover:translate-x-0.5 group-hover:-translate-y-0.5" />
                </a>
              )}
            </div>
          </motion.article>
        ))}
      </div>
    </Section>
  );
}
