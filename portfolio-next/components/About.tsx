'use client';

import { motion } from 'framer-motion';

import { Section, revealItem } from '@/components/Section';
import type { AboutDoc } from '@/lib/fallback-data';

export function About({ doc }: { doc: AboutDoc }) {
  return (
    <Section id="about" title={doc.heading}>
      <div className="max-w-3xl space-y-5">
        {doc.paragraphs.map((paragraph, i) => (
          <motion.p
            key={i}
            variants={revealItem}
            className="text-base font-light leading-[1.85] text-gray-700 dark:text-gray-300"
          >
            {paragraph}
          </motion.p>
        ))}
      </div>
    </Section>
  );
}
