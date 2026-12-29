// Shared, dependency-free build for a project subpath and a private static Site.
import {
  copyFileSync,
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  statSync,
  writeFileSync,
} from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';

const revision = (data) => createHash('sha256').update(data).digest('hex').slice(0, 16);

export function build(source, destination) {
  const catalog = JSON.parse(readFileSync(join(source, 'assets/fleet/catalog.json')));
  const book = JSON.parse(readFileSync(join(source, 'assets/logbook.json')));
  if (!book.length || new Set(book).size !== book.length || book.some((id) => !Object.hasOwn(catalog, id)))
    throw Error('Passenger list has unknown or duplicate registrations');
  const files = new Set();
  const generated = new Map();
  const airshow = JSON.parse(readFileSync(join(source, 'assets/airshow/catalog.json')));
  for (const [folder, records] of [['fleet', catalog], ['airshow', airshow]]) {
    const base = 'assets/' + folder + '/';
    for (const [reg, spec] of Object.entries(records)) {
      for (const name of [reg + '.webp', spec.rig, ...Object.values(spec.slots)]) {
        if (!/^[a-zA-Z0-9_.-]+\.(bin|webp)$/.test(name)) throw Error('Invalid asset ' + name);
        files.add(base + name);
      }
      // Fetch the selected livery in one request. Keep individual images for
      // fallback and for clients still using the previous module or catalogue.
      const pack = {};
      for (const file of new Set(Object.values(spec.slots))) {
        const data = readFileSync(join(source, base, file));
        pack[file] = 'data:image/webp;base64,' + data.toString('base64');
      }
      const data = JSON.stringify(pack);
      spec.paintPack = reg + '-' + revision(data) + '.json';
      generated.set(base + spec.paintPack, data);
    }
    generated.set(base + 'catalog.json', JSON.stringify(records));
  }
  for (const folder of ['', 'assets/', 'routes/', 'vendor/']) {
    for (const entry of readdirSync(join(source, folder), { withFileTypes: true })) {
      if (
        entry.isFile() &&
        !entry.name.startsWith('.') &&
        entry.name !== 'desktop.html' &&
        /\.(html|mjs|js|css|png|json|txt)$/.test(entry.name)
      )
        files.add(folder + entry.name);
    }
  }
  // A stale local build directory must never leak unrelated files into the upload.
  const allowed = new Set([...files, ...generated.keys(), 'flight.html']);
  if (existsSync(destination)) {
    for (const f of readdirSync(destination, { recursive: true, withFileTypes: true })) {
      const name = join(f.parentPath, f.name)
        .slice(resolve(destination).length + 1)
        .replaceAll('\\', '/');
      if (!f.isDirectory() && !allowed.has(name))
        throw Error('Use a clean build directory. Extra file: ' + name);
    }
  }
  for (const name of files) {
    const src = join(source, name),
      out = join(destination, name);
    if (!statSync(src).size) throw Error('Empty asset: ' + name);
    mkdirSync(dirname(out), { recursive: true });
    copyFileSync(src, out);
  }
  const read = (file) => readFileSync(join(source, file), 'utf8');
  const write = (file, data) => writeFileSync(join(destination, file), data);
  for (const [file, data] of generated) write(file, data);
  // Refresh the loader even when a previous version remains in the browser cache.
  const prepare = (html) => html.replace(
    '"three": "./vendor/three.module.min.js"',
    '"three": "./vendor/three.module.min.js", "./aircraft.mjs": "./aircraft.mjs?v=' +
      revision(read('aircraft.mjs').replaceAll('\r\n', '\n')) + '"',
  );
  const connect = (file) => read(file).replace('<body>', '<body data-game="./flight.html">');
  write('flight.html', prepare(read('index.html')));
  write('hangar.html', connect('hangar.html'));
  const cover = prepare(connect('logbook.html'));
  write('logbook.html', cover);
  // Preserve old links to /?aircraft=..., including direct route and approach starts.
  const legacy =
    '<script>if (/(?:^|[?&])(?:aircraft|start|pilot)=/.test(location.search)) location.replace("./flight.html"+location.search+location.hash)</script>';
  write('index.html', cover.replace('<head>', '<head>' + legacy));
  return {
    registrations: Object.keys(catalog).length,
    airshow: Object.keys(airshow).length,
    flown: book.length,
    files: allowed.size,
  };
}
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const dest = resolve('dist', process.argv.includes('--site') ? '' : 'StraitWings');
  console.log(dest, build(resolve('web'), dest));
}
