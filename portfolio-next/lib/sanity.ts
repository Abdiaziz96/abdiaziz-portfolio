/**
 * Sanity fetch layer.
 *
 * The site renders from `lib/fallback-data.ts` whenever Sanity is not
 * configured, so a fresh clone runs with zero setup. Add the three values in
 * `.env.local` and the same queries start returning CMS content instead —
 * no component changes needed.
 */
import { createClient, type SanityClient } from '@sanity/client';

export const sanityConfig = {
  projectId: process.env.NEXT_PUBLIC_SANITY_PROJECT_ID ?? '',
  dataset: process.env.NEXT_PUBLIC_SANITY_DATASET ?? 'production',
  apiVersion: process.env.NEXT_PUBLIC_SANITY_API_VERSION ?? '2024-10-01',
  useCdn: process.env.NODE_ENV === 'production',
};

export const isSanityConfigured = Boolean(sanityConfig.projectId);

let client: SanityClient | null = null;

export function getSanityClient(): SanityClient | null {
  if (!isSanityConfigured) return null;
  if (!client) {
    client = createClient({
      ...sanityConfig,
      token: process.env.SANITY_API_READ_TOKEN || undefined,
    });
  }
  return client;
}

/** Run a GROQ query, or return null when Sanity is not configured or fails. */
export async function safeFetch<T>(query: string, params: Record<string, unknown> = {}): Promise<T | null> {
  const c = getSanityClient();
  if (!c) return null;
  try {
    return await c.fetch<T>(query, params);
  } catch (error) {
    console.warn('[sanity] query failed, falling back to local data:', (error as Error).message);
    return null;
  }
}
