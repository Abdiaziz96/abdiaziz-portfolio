'use client';

import { motion } from 'framer-motion';
import Typewriter from 'typewriter-effect';
import { FiHome as Home } from 'react-icons/fi';

import { profile } from '@/lib/fallback-data';

/**
 * Hero.
 *
 * Two looping rings, measured off the live site:
 *   650px  animate-pulse  2s   cubic-bezier(0.4, 0, 0.6, 1) infinite
 *   200px  animate-ping   1s   cubic-bezier(0, 0, 0.2, 1)   infinite
 *
 * And a typewriter, which is what produces the blinking cursor:
 *   cursor 0.8s infinite
 */
export function Hero() {
  return (
    <>
      <div className="relative flex min-h-screen w-full flex-col items-center justify-center overflow-hidden pb-40 pt-24">
        {/* ghost name behind everything, barely present in the reference */}
        <span
          aria-hidden
          className="pointer-events-none absolute left-1/2 top-[46%] -translate-x-1/2 -translate-y-1/2 -rotate-[22deg] whitespace-nowrap text-[104px] font-semibold text-steel opacity-[0.022] select-none max-sm:text-[64px]"
        >
          {profile.name.toUpperCase()}
        </span>

        <div className="relative flex items-center justify-center">
          {/* 650px pulsing ring */}
          <div
            aria-hidden
            className="absolute h-[650px] w-[650px] animate-pulse rounded-full border border-ringline/50 max-sm:h-[400px] max-sm:w-[400px]"
          />
          {/* 200px pinging ring */}
          <div
            aria-hidden
            className="absolute h-[200px] w-[200px] animate-ping rounded-full border border-ringline/40 max-sm:h-[130px] max-sm:w-[130px]"
          />
          {/* inner static ring, visible in the reference screenshot */}
          <div
            aria-hidden
            className="absolute h-[370px] w-[370px] rounded-full border border-ringline/40 max-sm:h-[240px] max-sm:w-[240px]"
          />

          <div className="relative z-10 flex flex-col items-center">
            <motion.div
              initial={{ opacity: 0, scale: 0.5 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.8, ease: [0.4, 0, 0.2, 1] }}
              className="flex h-[130px] w-[130px] items-center justify-center overflow-hidden rounded-full bg-gradient-to-br from-surface-dark to-steel text-4xl font-semibold text-white"
            >
              {/* Drop a photo at public/portrait.jpg and swap this for:
                  <Image src="/portrait.jpg" alt="" fill className="object-cover" /> */}
              AA
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.35, ease: [0.4, 0, 0.2, 1] }}
              className="mt-7 w-[420px] text-center text-[13px] font-light uppercase tracking-[0.55em] text-gray-500 dark:text-gray-400 max-sm:w-[300px] max-sm:text-[10.5px] max-sm:tracking-[0.36em]"
            >
              <Typewriter
                options={{
                  strings: profile.rotating,
                  autoStart: true,
                  loop: true,
                  delay: 60,
                  deleteSpeed: 30,
                  cursorClassName: 'typewriter-cursor text-steel',
                }}
              />
            </motion.div>

            <motion.div
              initial={{ opacity: 0, scaleY: 0 }}
              animate={{ opacity: 1, scaleY: 1 }}
              transition={{ duration: 0.6, delay: 0.5, ease: [0.4, 0, 0.2, 1] }}
              className="mt-9 h-[74px] w-1 origin-top bg-steel"
            />

            <motion.nav
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, delay: 0.65, ease: [0.4, 0, 0.2, 1] }}
              className="mt-8 flex items-center gap-14 max-sm:gap-6"
            >
              {[
                { label: 'About', href: '#about' },
                { label: 'Skills', href: '#skills' },
                { label: 'Portfolio', href: '#portfolio' },
              ].map((item) => (
                <a
                  key={item.label}
                  href={item.href}
                  className="hero-button text-[12.5px] uppercase tracking-[0.3em] text-gray-500 hover:text-steel dark:text-gray-400 dark:hover:text-steel max-sm:text-[10.5px] max-sm:tracking-[0.2em]"
                >
                  {item.label}
                </a>
              ))}
            </motion.nav>
          </div>
        </div>
      </div>

      {/* floating home anchor, pinned bottom-centre in the reference */}
      <motion.a
        href="#top"
        aria-label="Back to top"
        initial={{ opacity: 0, scale: 0.5 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.5, delay: 0.9, ease: [0.4, 0, 0.2, 1] }}
        className="fixed bottom-6 left-1/2 z-[60] flex h-10 w-10 -translate-x-1/2 items-center justify-center rounded-full bg-steel shadow-[0_4px_14px_rgba(70,130,180,0.45)] hover-lift hover:bg-steel-deep"
      >
        <Home className="h-[17px] w-[17px] text-white" />
      </motion.a>
    </>
  );
}
