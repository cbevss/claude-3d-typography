// Bundle main.js, serve this folder on 127.0.0.1 and save one frame with headless Chrome.
//   npm install && node capture.mjs [out/title.png]
// Uses the installed Chrome (channel "chrome"); set BROWSER_CHANNEL=msedge for Edge.
import {build} from 'esbuild';
import {createServer} from 'node:http';
import {mkdir, readFile} from 'node:fs/promises';
import {dirname, join, resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {chromium} from 'playwright-core';

const here = dirname(fileURLToPath(import.meta.url));
const output = resolve(process.argv[2] ?? join(here, 'out', 'title.png'));

const bundled = await build({
  entryPoints: [join(here, 'main.js')], bundle: true, format: 'esm', write: false,
  nodePaths: [join(here, 'node_modules')],   // lets templates/three resolve "three" from here
});
const files = {
  '/index.html': ['text/html', await readFile(join(here, 'index.html'))],
  '/bundle.js': ['text/javascript', bundled.outputFiles[0].contents],
  '/inter-bold.typeface.json': ['application/json', await readFile(join(here, 'inter-bold.typeface.json'))],
  '/inter-light.ttf': ['font/ttf', await readFile(join(here, 'inter-light.ttf'))],
};
const server = createServer((request, response) => {
  const file = files[new URL(request.url, 'http://127.0.0.1').pathname];
  if (!file) return response.writeHead(404).end();
  response.writeHead(200, {'content-type': file[0]}).end(file[1]);
});
await new Promise((done) => server.listen(0, '127.0.0.1', done));
const origin = `http://127.0.0.1:${server.address().port}`;

const browser = await chromium.launch({
  channel: process.env.BROWSER_CHANNEL ?? 'chrome', headless: true,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
});
try {
  const page = await browser.newPage({viewport: {width: 960, height: 540}});
  const external = [];
  const messages = [];
  await page.route('**/*', (route) => {
    const url = route.request().url();
    if (url.startsWith(origin) || url.startsWith('blob:') || url.startsWith('data:')) return route.continue();
    external.push(url);
    return route.abort();
  });
  page.on('console', (message) => { if (message.type() === 'error') messages.push(message.text()); });
  page.on('pageerror', (error) => messages.push(String(error)));
  await page.goto(`${origin}/index.html`);
  await page.waitForFunction(() => window.__result, null, {timeout: 60000});
  const result = await page.evaluate(() => window.__result);
  if (result.error) throw new Error(result.error);
  await mkdir(dirname(output), {recursive: true});
  await page.locator('canvas').screenshot({path: output});
  console.log(JSON.stringify({...result, externalRequests: external, consoleErrors: messages}));
} finally {
  await browser.close();
  server.close();
}
