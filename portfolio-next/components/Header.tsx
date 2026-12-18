'use client';

import { motion } from 'framer-motion';
import { FiMail as Mail } from 'react-icons/fi';
import { FaGithub, FaLinkedin, FaTwitter } from 'react-icons/fa';

import { profile } from '@/lib/fallback-data';

/**
 * Header motion, measured off the live site:
 *
 *   socials   opacity 0 -> 1, scale 0.5 -> 1, x -50 -> 0   settles ~800ms
 *   contact   opacity 0 -> 1, scale 0.5 -> 1, x +500 -> 0  settles ~800ms
 *
 * Both are framer-motion entrances with a stagger across the icon row.
 */
const socialsContainer = {
  hidden: { opacity: 0, scale: 0.5, x: -50 },
  visible: {
    opacity: 1,
    scale: 1,
    x: 0,
    transition: {
      duration: 0.8,
      ease: [0.4, 0, 0.2, 1] as const,
      staggerChildren: 0.08,
      delayChildren: 0.1,
    },
  },
};

const socialItem = {
  hidden: { opacity: 0, scale: 0.5, y: 8 },
  visible: {
    opacity: 1,
    scale: 1,
    y: 0,
    transition: { duration: 0.5, ease: [0.4, 0, 0.2, 1] as const },
  },
};

const contactBlock = {
  hidden: { opacity: 0, scale: 0.5, x: 500 },
  visible: {
    opacity: 1,
    scale: 1,
    x: 0,
    transition: { duration: 0.8, ease: [0.4, 0, 0.2, 1] as const },
  },
};

const socials = [
  { href: profile.linkedin, label: 'LinkedIn', Icon: FaLinkedin },
  { href: `mailto:${profile.email}`, label: 'Email', Icon: Mail },
  { href: profile.github, label: 'GitHub', Icon: FaGithub },
  { href: 'https://twitter.com/', label: 'Twitter', Icon: FaTwitter },
];

export function Header() {
  return (
    <header className="pointer-events-none absolute top-0 z-50 mx-auto flex w-full max-w-7xl items-start justify-between p-5 xl:items-center">
      <motion.div
        variants={socialsContainer}
        initial="hidden"
        animate="visible"
        className="pointer-events-auto flex flex-row items-center space-x-4"
      >
        {socials.map(({ href, label, Icon }) => (
          <motion.a
            key={label}
            variants={socialItem}
            href={href}
            target={href.startsWith('http') ? '_blank' : undefined}
            rel="noopener noreferrer"
            aria-label={label}
            className="delay-50 group flex h-8 w-8 items-center justify-center rounded-md border-0 bg-white drop-shadow-md hover-lift hover:bg-steel dark:bg-surface-card dark:hover:bg-steel"
          >
            <Icon className="h-4 w-4 text-gray-700 transition-colors duration-300 group-hover:text-white dark:text-steel dark:group-hover:text-white" />
          </motion.a>
        ))}
      </motion.div>

      <motion.div
        variants={contactBlock}
        initial="hidden"
        animate="visible"
        className="pointer-events-auto flex items-center gap-6"
      >
        <a
          href="#contact"
          className="flex items-center gap-2 text-sm tracking-[0.2em] text-gray-400 hover-lift hover:text-steel"
        >
          <Mail className="h-5 w-5" />
          CONTACT
        </a>
      </motion.div>
    </header>
  );
}
