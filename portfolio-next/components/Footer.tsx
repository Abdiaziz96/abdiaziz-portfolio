'use client';

import { motion } from 'framer-motion';
import { FiMail as Mail, FiPhone as Phone, FiGithub as Github } from 'react-icons/fi';

import { revealContainer, revealItem } from '@/components/Section';
import { profile, repos } from '@/lib/fallback-data';

export function Footer() {
  return (
    <footer id="contact" className="bg-surface-dark px-6 pb-24 pt-20 text-white">
      <div className="mx-auto max-w-6xl">
        <motion.div
          variants={revealContainer}
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true, amount: 0.15 }}
        >
          <motion.h2 variants={revealItem} className="mb-6 text-[13px] font-medium uppercase tracking-[0.34em] text-steel">
            Contact
          </motion.h2>

          <motion.p
            variants={revealItem}
            className="mx-auto mb-10 max-w-2xl text-center text-[15px] font-light leading-[1.8] text-[#c8d0da]"
          >
            Looking for a solutions engineering role where scoping, documentation and building are all part of
            the same job. Bristol based, remote first, happy to travel.
          </motion.p>

          <motion.div variants={revealItem} className="mb-16 flex flex-wrap justify-center gap-3">
            <a
              href={`mailto:${profile.email}`}
              className="inline-flex items-center gap-2.5 rounded-full bg-steel px-7 py-3.5 text-[13.5px] font-medium hover-lift hover:bg-steel-deep"
            >
              <Mail className="h-4 w-4" />
              {profile.email}
            </a>
            <a
              href={`tel:${profile.phone.replace(/\s/g, '')}`}
              className="inline-flex items-center gap-2.5 rounded-full border-[1.5px] border-white/25 px-7 py-3.5 text-[13.5px] font-medium hover-lift hover:border-steel hover:bg-steel"
            >
              <Phone className="h-4 w-4" />
              {profile.phone}
            </a>
            <a
              href={profile.github}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-2.5 rounded-full border-[1.5px] border-white/25 px-7 py-3.5 text-[13.5px] font-medium hover-lift hover:border-steel hover:bg-steel"
            >
              <Github className="h-4 w-4" />
              github.com/Abdiaziz96
            </a>
          </motion.div>

          {/* GitHub repositories, all of them */}
          <motion.div variants={revealItem}>
            <h3 className="mb-5 text-[12px] font-medium uppercase tracking-[0.24em] text-steel">Repositories</h3>
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {repos.map((repo) => (
                <a
                  key={repo.name}
                  href={repo.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="flex items-center justify-between gap-4 rounded-xl border border-white/10 bg-surface-card px-5 py-4 hover-lift hover:-translate-y-0.5 hover:border-steel/60"
                >
                  <span className="truncate text-[14px] font-light">{repo.name}</span>
                  <span className="shrink-0 text-[11px] uppercase tracking-[0.09em] text-gray-500">
                    {repo.lang}
                  </span>
                </a>
              ))}
            </div>
          </motion.div>

          <motion.p
            variants={revealItem}
            className="mt-14 text-center text-[11.5px] tracking-[0.08em] text-[#5f6b7d]"
          >
            {profile.name} &middot; {profile.location}
          </motion.p>
        </motion.div>
      </div>
    </footer>
  );
}
