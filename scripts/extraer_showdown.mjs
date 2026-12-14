// Extrae de un clon de Pokémon Showdown (commit indicado) los datos que usa el modelo
// y los guarda en data/showdown_champions.json.
// Uso: node scripts/extraer_showdown.mjs <carpeta_con_archivos_ts> <salida.json>
// La carpeta debe tener: pokedex.ts typechart.ts moves.ts items.ts learnsets.ts (base)
// y champ_formats-data.ts champ_learnsets.ts champ_moves.ts champ_items.ts (mod champions).
import fs from 'node:fs';
import path from 'node:path';
const dir = process.argv[2], out = process.argv[3];
const imp = (f) => import(path.resolve(dir, f));
const { TypeChart } = await imp('typechart.ts');
const { Pokedex } = await imp('pokedex.ts');
const { Moves } = await imp('moves.ts');
const { Items } = await imp('items.ts');
const { FormatsData } = await imp('champ_formats-data.ts');
const { Learnsets: ChampLearn } = await imp('champ_learnsets.ts');
const { Moves: ChampMoves } = await imp('champ_moves.ts');
const { Items: ChampItems } = await imp('champ_items.ts');

// --- tabla de tipos: mult[atacante][defensor]
const types = Object.keys(TypeChart).map((t) => t[0].toUpperCase() + t.slice(1)).filter((t) => t !== 'Stellar');
const mult = {};
for (const atk of types) {
  mult[atk] = {};
  for (const def of types) {
    const dt = TypeChart[def.toLowerCase()].damageTaken[atk]; // 0 neutro, 1 débil, 2 resiste, 3 inmune
    mult[atk][def] = dt === 1 ? 2 : dt === 2 ? 0.5 : dt === 3 ? 0 : 1;
  }
}
// --- movimientos (base + cambios del mod)
const moves = {};
for (const [id, m] of Object.entries(Moves)) {
  const mm = { ...m, ...(ChampMoves[id] || {}) };
  if (mm.isNonstandard && mm.isNonstandard !== 'Unobtainable') { /* se conserva, filtrado por learnset */ }
  moves[id] = { name: mm.name, type: mm.type, category: mm.category, basePower: mm.basePower || 0,
                target: mm.target, isZ: !!mm.isZ, isMax: !!mm.isMax };
}
// --- especies legales en el mod champions
const species = {};
for (const [id, fd] of Object.entries(FormatsData)) {
  if (fd.isNonstandard) continue;           // "Past" = no disponible en Champions
  const s = Pokedex[id];
  if (!s) continue;
  const tags = s.tags || [];
  species[id] = {
    id, name: s.name, num: s.num, baseSpecies: s.baseSpecies || s.name, forme: s.forme || '',
    types: s.types, baseStats: s.baseStats, abilities: Object.values(s.abilities),
    isMega: /Mega/.test(s.forme || ''), requiredItem: s.requiredItem || null,
    mythical: tags.includes('Mythical'), restricted: tags.includes('Restricted Legendary'),
    tier: fd.doublesTier || fd.tier || null,
  };
}
// --- learnsets (las megas heredan los de su especie base)
const learn = {};
for (const [id, sp] of Object.entries(species)) {
  const baseId = (sp.baseSpecies || sp.name).toLowerCase().replace(/[^a-z0-9]/g, '');
  const L = ChampLearn[id] || ChampLearn[baseId];
  if (L && L.learnset) learn[id] = Object.keys(L.learnset);
}
const items = {}, itemNames = {};
for (const [id, it] of Object.entries(Items)) {
  const ii = { ...it, ...(ChampItems[id] || {}) };
  itemNames[id] = ii.name;
  if (ii.megaStone) items[id] = { name: ii.name, megaStone: ii.megaStone, megaEvolves: ii.megaEvolves };
}
fs.writeFileSync(out, JSON.stringify({ source: 'smogon/pokemon-showdown', commit: 'c7fa6f1', types, mult, species, learnsets: learn, moves, megaStones: items, itemNames }));
console.log('tipos', types.length, 'especies', Object.keys(species).length,
  'megas', Object.values(species).filter((s) => s.isMega).length,
  'con learnset', Object.keys(learn).length, 'movimientos', Object.keys(moves).length,
  'piedras', Object.keys(items).length);
