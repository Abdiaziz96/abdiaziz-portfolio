/**
 * Sanity schema definitions.
 *
 * Typed against a local structural type rather than importing from the
 * `sanity` package, so this file typechecks and the schemas can be pushed to
 * a Sanity project without the Studio installed locally.
 *
 * To run the embedded Studio:  npx sanity@latest init --env
 * and point it at `schema.types` from `./sanity/schemas/index.ts`.
 */

/** A Sanity validation rule. Chainable — `required()` returns the same rule. */
export type SanityRule = {
  required: () => SanityRule;
  min: (n: number) => SanityRule;
  max: (n: number) => SanityRule;
  error: (message: string) => SanityRule;
};

export type SanityField = {
  name: string;
  title: string;
  type: string;
  description?: string;
  of?: { type: string }[];
  initialValue?: unknown;
  validation?: (rule: SanityRule) => unknown;
  options?: { list?: { title: string; value: string }[] };
};

export type SanitySchemaType = {
  name: string;
  title: string;
  type: 'document' | 'object';
  fields: SanityField[];
  orderings?: {
    title: string;
    name: string;
    by: { field: string; direction: 'asc' | 'desc' }[];
  }[];
  preview?: { select: Record<string, string> };
};

const about: SanitySchemaType = {
  name: 'about',
  title: 'About',
  type: 'document',
  fields: [
    { name: 'heading', title: 'Heading', type: 'string', initialValue: 'About' },
    {
      name: 'paragraphs',
      title: 'Paragraphs',
      type: 'array',
      of: [{ type: 'text' }],
      description: 'One entry per paragraph, rendered in order.',
      validation: (r) => r.required().min(1),
    },
  ],
  preview: { select: { title: 'heading' } },
};

const skillGroup: SanitySchemaType = {
  name: 'skillGroup',
  title: 'Skill group',
  type: 'document',
  fields: [
    { name: 'title', title: 'Group title', type: 'string', validation: (r) => r.required() },
    {
      name: 'items',
      title: 'Skills',
      type: 'array',
      of: [{ type: 'string' }],
      validation: (r) => r.required().min(1),
    },
    {
      name: 'order',
      title: 'Sort order',
      type: 'number',
      description: 'Lower numbers appear first.',
      initialValue: 10,
    },
  ],
  orderings: [
    { title: 'Sort order', name: 'orderAsc', by: [{ field: 'order', direction: 'asc' }] },
  ],
  preview: { select: { title: 'title', subtitle: 'order' } },
};

const project: SanitySchemaType = {
  name: 'project',
  title: 'Project',
  type: 'document',
  fields: [
    { name: 'title', title: 'Title', type: 'string', validation: (r) => r.required() },
    { name: 'summary', title: 'Summary', type: 'text', validation: (r) => r.required() },
    { name: 'detail', title: 'Detail', type: 'text' },
    {
      name: 'proves',
      title: 'What it proves',
      type: 'text',
      description:
        'Rendered under a "Solutions engineering —" label. Say what the project demonstrates about your scoping, documentation or delivery.',
    },
    {
      name: 'tags',
      title: 'Stack tags',
      type: 'array',
      of: [{ type: 'string' }],
      initialValue: [],
    },
    { name: 'link', title: 'Repository or live URL', type: 'url' },
    { name: 'order', title: 'Sort order', type: 'number', initialValue: 10 },
  ],
  orderings: [
    { title: 'Sort order', name: 'orderAsc', by: [{ field: 'order', direction: 'asc' }] },
  ],
  preview: { select: { title: 'title', subtitle: 'order' } },
};

export const schemaTypes: SanitySchemaType[] = [about, skillGroup, project];

export default schemaTypes;
