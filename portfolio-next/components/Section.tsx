'use client';

import { motion } from 'framer-motion';
import type { ReactNode } from 'react';

/**
 * Section shell.
 *
 * Scroll reveal on every section: the reference animates content in as it
 * enters the viewport, on the same easing as the header entrance.
 */
export const revealContainer = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.12, delayChildren: 0.05 },
  },
};

export const revealItem = {
  hidden: { opacity: 0, y: 40 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.6, ease: [0.4, 0, 0.2, 1] as const },
  },
};

export function Section({
  id,
  title,
  children,
  className = '',
}: {
  id: string;
  title: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section id={id} className={`mx-auto w-full max-w-6xl border-t border-gray-200 px-6 py-24 dark:border-white/10 ${className}`}>
      <motion.div
        variants={revealContainer}
        initial="hidden"
        whileInView="visible"
        viewport={{ once: true, amount: 0.15 }}
      >
        <motion.h2
          variants={revealItem}
          className="mb-10 text-[13px] font-medium uppercase tracking-[0.34em] text-steel"
        >
          {title}
        </motion.h2>
        {children}
      </motion.div>
    </section>
  );
}
