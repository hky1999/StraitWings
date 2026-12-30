import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from '../tools/build_pages.mjs';
import { filterFleet } from '../web/fleet.mjs';

const source = fileURLToPath(new URL('../web/', import.meta.url));
const root = new URL('https://example.org/StraitWings/');
const output = mkdtempSync(join(tmpdir(), 'sw-pages-'));
const info = build(source, output);
const text = (file) => readFileSync(join(output, file), 'utf8');
const book = JSON.parse(text('assets/logbook.json'));
const fleet = JSON.parse(text('assets/fleet/catalog.json'));
test.after(() => rmSync(output, { recursive: true, force: true }));

test('Confirmed records match the catalogue, with a thumbnail and flyable registration', () => {
  assert.equal(info.flown, 80);
  assert.equal(new Set(book).size, book.length);
  assert.equal(new Set(book.map((k) => fleet[k].operator)).size, 17);
  assert.equal(new Set(book.map((k) => fleet[k].series)).size, 17);
  assert.equal(Object.hasOwn(fleet, 'B-5487'), true);
  for (const reg of book) {
    assert.deepEqual(
      filterFleet(fleet, '', '', reg).map(([id]) => id),
      [reg],
    );
    for (const name of [reg + '.webp', fleet[reg].rig, ...Object.values(fleet[reg].slots)])
      assert(existsSync(join(output, 'assets/fleet', name)), reg + ' / ' + name);
  }
});
test('The airshow hangar has separate models and does not add passenger records', () => {
  const airshow = JSON.parse(text('assets/airshow/catalog.json'));
  assert(info.airshow > 0);
  assert.equal(info.airshow, Object.keys(airshow).length);
  assert.match(text('hangar.html'), /section=airshow/);
  assert(!existsSync(join(output, 'desktop.html')));
  for (const [id, spec] of Object.entries(airshow)) {
    assert(!book.includes(id));
    for (const name of [id + '.webp', spec.rig, ...Object.values(spec.slots)])
      assert(existsSync(join(output, 'assets/airshow', name)), id + ' / ' + name);
  }
});
test('Both home pages open the military hangar in one click, even before WebGL starts', () => {
  for (const page of ['index.html', 'logbook.html', 'flight.html']) {
    assert.match(text(page), /<a id="airshow"[^>]*href="\.\/hangar\.html\?section=airshow"[^>]*>[\s\S]*?军机机库\s*<\/a>/);
  }
  assert.match(text('flight.html'), /href="\.\/hangar\.html\?section=civil"/);
});
test('Each aircraft can fetch its exact paint in a single request on Pages', () => {
  for (const folder of ['fleet', 'airshow']) {
    const base = 'assets/' + folder + '/';
    const catalogue = JSON.parse(text(base + 'catalog.json'));
    for (const spec of Object.values(catalogue)) {
      assert.match(spec.paintPack, /^[A-Za-z0-9_-]+-[0-9a-f]{16}\.json$/);
      const pack = JSON.parse(text(base + spec.paintPack));
      for (const file of new Set(Object.values(spec.slots))) {
        const bytes = readFileSync(join(source, base, file));
        assert.equal(pack[file], 'data:image/webp;base64,' + bytes.toString('base64'));
      }
    }
  }
  for (const page of ['index.html', 'logbook.html', 'flight.html']) {
    const { imports } = JSON.parse(text(page).match(/<script type="importmap">([^<]+)<\/script>/)[1]);
    assert.match(imports['./aircraft.mjs'], /^\.\/aircraft\.mjs\?v=[0-9a-f]{16}$/);
  }
});
test('The web root shows the book, old game links and both game screens stay in the project', () => {
  assert.match(text('index.html'), /我坐过的飞机/);
  assert.match(text('index.html'), /location\.replace\("\.\/flight\.html"/);
  assert.match(text('flight.html'), /\.\/main\.mjs/);
  for (const file of ['index.html', 'logbook.html', 'hangar.html']) {
    assert.match(text(file), /data-game="\.\/flight\.html"/);
    for (const match of text(file).matchAll(/(?:src|href)="([^"]+)"/g)) {
      const u = new URL(match[1], new URL(file, root));
      if (u.protocol === 'data:') continue;
      assert(u.href.startsWith(root.href), u.href);
      const path = u.pathname.slice(root.pathname.length) || 'index.html';
      assert(existsSync(join(output, path)), path);
    }
  }
});
test('Static output only contains the game and its assets, and rejects obsolete files', () => {
  const files = readdirSync(output, { recursive: true, withFileTypes: true }).filter((f) => f.isFile());
  assert.equal(files.length, info.files);
  for (const f of files) assert.match(f.name, /\.(html|mjs|js|png|json|css|txt|bin|webp)$/);
  assert(existsSync(join(output, 'vendor/LICENSE.txt')));
  assert.match(text('flight.html'), /OpenStreetMap/);
  assert.equal(build(source, output).files, info.files);
  writeFileSync(join(output, 'stale.txt'), 'test');
  assert.throws(() => build(source, output), /Extra file/);
});
