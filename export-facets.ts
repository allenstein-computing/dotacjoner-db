// Writes data/facets.json: who may apply, where, for what and in what form, as dotacjoner.pl sorts the calls.
// The sorting code belongs to the private application, so this script runs only next to its checkout:
//   bun export-facets.ts <checkout> > data/facets.json
import { resolve } from "node:path";

const app = resolve(process.argv[2] ?? "");
const { buildTable } = await import(`${app}/src/lib/call-catalog.ts`);
const read = (file: string) => Bun.file(`${app}/data/sources/${file}`).json();
const calls = await read("calls.json");
const newest = calls.map((c: { fetched_at: string }) => c.fetched_at).sort().at(-1);
const day = new Date(newest).toLocaleDateString("sv-SE", { timeZone: "Europe/Warsaw" });
const actions = await read("programme-actions.json");
const byCode = new Map(actions.map((a: { code: string }) => [a.code, a]));
const { open, ended } = buildTable([], calls, day, byCode);

const list = (value: unknown) => (Array.isArray(value) ? value : value ? [value] : []);
const facets = Object.fromEntries(
  [...open, ...ended].map((r: Record<string, unknown>) => [
    r.id,
    {
      who: list(r.who),
      where: r.where === null ? ["polska"] : list(r.where), // null: no region named, the call covers the whole country
      topic: list(r.categories),
      activity: list(r.activities),
      size: list(r.sizes),
      support: list(r.support),
    },
  ]),
);
console.log(JSON.stringify(facets, null, 1));
