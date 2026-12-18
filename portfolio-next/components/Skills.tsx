'use client';

import { motion } from 'framer-motion';

import { Section, revealContainer, revealItem } from '@/components/Section';
import type { SkillDoc } from '@/lib/fallback-data';

/**
 * Skill tiles.
 *
 * The reference renders these as a flat responsive grid of white rounded
 * tiles with a lift on hover. Staggered in on scroll.
 */
export function Skills({ groups }: { groups: SkillDoc[] }) {
  return (
    <Section id="skills" title="Skills">
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {groups.map((group) => (
          <motion.div
            key={group.title}
            variants={revealItem}
            className="rounded-2xl border border-gray-200/70 bg-white p-6 shadow-[0_1px_3px_rgba(0,0,0,0.06)] hover-lift hover:-translate-y-1 hover:shadow-[0_12px_28px_rgba(70,130,180,0.16)] dark:border-white/10 dark:bg-surface-card"
          >
            <h3 className="mb-3 text-[12px] font-semibold uppercase tracking-[0.18em] text-steel">
              {group.title}
            </h3>
            <ul className="flex flex-wrap gap-2">
              {group.items.map((item) => (
                <li
                  key={item}
                  className="rounded-full bg-steel-wash px-3 py-1 text-[12.5px] font-light text-[#46617a] dark:bg-white/5 dark:text-gray-300"
                >
                  {item}
                </li>
              ))}
            </ul>
          </motion.div>
        ))}
      </div>
    </Section>
  );
}
