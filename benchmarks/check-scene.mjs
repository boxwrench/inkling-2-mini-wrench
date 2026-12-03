#!/usr/bin/env node
// check-scene.mjs — headless Three.js scene checker.
//
// Usage: node check-scene.mjs <scene.html> <output-prefix>
// Writes <output-prefix>.png and <output-prefix>.json.
//
// Dependency-free: Node built-ins plus Google Chrome over the DevTools protocol.

import { createServer } from 'node:http';
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import os from 'node:os';
import { spawn } from 'node:child_process';

const DEFAULT_VIEWPORT = Object.freeze({
  width: 1280,
  height: 800,
  deviceScaleFactor: 1,
  mobile: false,
});

const DEFAULTS = Object.freeze({
  navigationTimeoutMs: 30_000,
  settleMs: 1_500,
  chromeStartTimeoutMs: 30_000,
  cdpTimeoutMs: 30_000,
  killTimeoutMs: 5_000,
  maxErrorEntries: 200,
});

const CONTENT_TYPES = Object.freeze({
  '.html': 'text/html; charset=utf-8',
  '.htm': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.cjs': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.map': 'application/json; charset=utf-8',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.gif': 'image/gif',
  '.svg': 'image/svg+xml',
  '.ico': 'image/x-icon',
  '.webp': 'image/webp',
  '.avif': 'image/avif',
  '.wasm': 'application/wasm',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.bin': 'application/octet-stream',
  '.hdr': 'application/octet-stream',
  '.exr': 'application/octet-stream',
  '.ktx2': 'image/ktx2',
  '.mp4': 'video/mp4',
  '.webm': 'video/webm',
  '.wav': 'audio/wav',
  '.mp3': 'audio/mpeg',
  '.ogg': 'audio/ogg',
  '.txt': 'text/plain; charset=utf-8',
  '.xml': 'application/xml; charset=utf-8',
  '.wgsl': 'text/plain; charset=utf-8',
});

const READINESS_CANDIDATES = Object.freeze([
  '__ready',
  '__sceneReady',
  '__renderReady',
  '__rendered',
  '__loaded',
  '__sceneLoaded',
  '__readyToRender',
  '__readyForCapture',
  '__captureReady',
  '__sceneReadyToCapture',
  '__benchmarkReady',
  '__done',
  '__complete',
  '__initialized',
  '__init',
]);

const INSPECT_EXPRESSION = `(() => {
  const candidates = ${JSON.stringify(READINESS_CANDIDATES)};
  const props = {};
  for (const name of candidates) {
    if (Object.prototype.hasOwnProperty.call(window, name)) {
      let value;
      try { value = window[name]; } catch (err) { value = undefined; }
      const type = typeof value;
      props[name] = {
        type: type,
        value: type === 'string' || type === 'number' || type === 'boolean' ? value : type,
        isTrue: value === true,
        isFalse: value === false,
      };
    }
  }
  const canvases = Array.from(document.querySelectorAll('canvas'));
  const items = canvases.map((canvas) => {
    const rect = canvas.getBoundingClientRect();
    let context = null;
    let glVersion = null;
    let glRenderer = null;
    try {
      const gl2 = canvas.getContext('webgl2');
      const gl = gl2 || canvas.getContext('webgl');
      if (gl) {
        context = gl2 ? 'webgl2' : 'webgl';
        try {
          const debugInfo = gl.getExtension('WEBGL_debug_renderer_info');
          glVersion = gl.getParameter(gl.VERSION);
          glRenderer = debugInfo ? gl.getParameter(debugInfo.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
        } catch (err) {}
      }
    } catch (err) {}
    return {
      width: canvas.width,
      height: canvas.height,
      clientWidth: Math.round(rect.width),
      clientHeight: Math.round(rect.height),
      visible: rect.width > 0 && rect.height > 0,
      context: context,
      glVersion: glVersion,
      glRenderer: glRenderer,
    };
  });
  return {
    readyState: document.readyState,
    readinessProps: props,
    canvasCount: canvases.length,
    canvases: items,
  };
})()`;

function screenshotAnalysisExpression(dataUrl) {
  return `(async () => {
    const src = ${JSON.stringify(dataUrl)};
    const img = new Image();
    await new Promise((resolve, reject) => {
      img.onload = resolve;
      img.onerror = () => reject(new Error('failed to decode screenshot'));
      img.src = src;
    });
    const width = img.naturalWidth;
    const height = img.naturalHeight;
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = height;
    const ctx = canvas.getContext('2d');
    if (!ctx) return { error: '2d context unavailable' };
    ctx.drawImage(img, 0, 0);
    const data = ctx.getImageData(0, 0, width, height).data;
    const colors = new Set();
    const corner = [data[0], data[1], data[2], data[3]];
    let sampled = 0;
    let nonCorner = 0;
    for (let i = 0; i < data.length; i += 28) {
      colors.add(data[i] + ',' + data[i + 1] + ',' + data[i + 2] + ',' + data[i + 3]);
      if (data[i] !== corner[0] || data[i + 1] !== corner[1] || data[i + 2] !== corner[2] || data[i + 3] !== corner[3]) nonCorner++;
      sampled++;
    }
    return {
      width: width,
      height: height,
      uniqueColors: colors.size,
      sampled: sampled,
      nonCorner: nonCorner,
      corner: corner,
      nonBlank: nonCorner > 0,
    };
  })()`;
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function envInt(name, fallback, min, max) {
  const raw = process.env[name];
  if (!raw) return fallback;
  const value = Number(raw);
  if (!Number.isFinite(value)) return fallback;
  return Math.min(max, Math.max(min, Math.trunc(value)));
}

function appendCap(buffer, chunk, cap = 65_536) {
  const next = buffer + chunk.toString('utf8');
  return next.length > cap ? next.slice(-cap) : next;
}

function safeStringify(value) {
  try {
    const text = JSON.stringify(value);
    return text === undefined ? String(value) : text;
  } catch {
    return String(value);
  }
}

function capText(text, cap = 2_000) {
  if (typeof text !== 'string') return text;
  return text.length > cap ? text.slice(0, cap) + `… (${text.length - cap} more chars)` : text;
}

function pushCapped(list, item, cap = DEFAULTS.maxErrorEntries) {
  if (list.length >= cap) return;
  list.push(item);
}

function formatException(details) {
  if (!details) return { text: 'Unknown error' };
  const exception = details.exception || {};
  let text = details.text || 'Unknown error';
  if (exception.description) text = exception.description;
  else if (typeof exception.value === 'string') text = exception.value;
  else if (exception.value !== undefined && exception.value !== null) text = safeStringify(exception.value);

  let stack = null;
  if (details.stackTrace && Array.isArray(details.stackTrace.callFrames)) {
    stack = details.stackTrace.callFrames
      .slice(0, 8)
      .map((frame) => {
        const fn = frame.functionName || '(anonymous)';
        const url = frame.url || '<anonymous>';
        const line = frame.lineNumber != null ? frame.lineNumber + 1 : 0;
        const column = frame.columnNumber != null ? frame.columnNumber + 1 : 0;
        return `    at ${fn} (${url}:${line}:${column})`;
      })
      .join('\n');
  }

  return {
    text: capText(text),
    url: details.url || exception.url || null,
    lineNumber: details.lineNumber != null ? details.lineNumber + 1 : null,
    columnNumber: details.columnNumber != null ? details.columnNumber + 1 : null,
    exceptionId: details.exceptionId ?? null,
    stack: capText(stack, 4_000),
  };
}

function formatConsoleArgs(args) {
  return (args || [])
    .map((arg) => {
      if (!arg) return '';
      if (arg.value !== undefined) {
        return typeof arg.value === 'string' ? arg.value : safeStringify(arg.value);
      }
      if (arg.description) return arg.description;
      if (arg.unserializableValue) return String(arg.unserializableValue);
      if (arg.type === 'undefined') return 'undefined';
      if (arg.type === 'function') return 'function';
      if (arg.type === 'object') return arg.subtype || 'object';
      return String(arg.type);
    })
    .join(' ');
}

function startServer(root, onRequest) {
  return new Promise((resolve, reject) => {
    const server = createServer((req, res) => {
      res.on('finish', () => {
        try {
          onRequest?.({ method: req.method, path: req.url, status: res.statusCode });
        } catch {}
      });

      if (req.method !== 'GET' && req.method !== 'HEAD') {
        res.writeHead(405, { 'Content-Type': 'text/plain; charset=utf-8' });
        res.end('Method Not Allowed');
        return;
      }

      let pathname;
      try {
        pathname = decodeURIComponent(new URL(req.url || '/', 'http://127.0.0.1').pathname);
      } catch {
        res.writeHead(400, { 'Content-Type': 'text/plain; charset=utf-8' });
        res.end('Bad Request');
        return;
      }
      if (pathname.endsWith('/')) pathname += 'index.html';

      const filePath = path.resolve(root, '.' + pathname);
      if (filePath !== root && !filePath.startsWith(root + path.sep)) {
        res.writeHead(403, { 'Content-Type': 'text/plain; charset=utf-8' });
        res.end('Forbidden');
        return;
      }

      fs.stat(filePath, (err, stat) => {
        if (err || !stat.isFile()) {
          res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
          res.end('Not Found');
          return;
        }
        const type = CONTENT_TYPES[path.extname(filePath).toLowerCase()] || 'application/octet-stream';
        res.writeHead(200, {
          'Content-Type': type,
          'Content-Length': stat.size,
          'Cache-Control': 'no-store',
        });
        if (req.method === 'HEAD') {
          res.end();
          return;
        }
        const stream = fs.createReadStream(filePath);
        stream.on('error', () => res.destroy());
        stream.pipe(res);
      });
    });

    server.once('error', reject);
    server.listen(0, '127.0.0.1', () => {
      const address = server.address();
      resolve({ server, port: address.port });
    });
  });
}

function stopServer(handle) {
  return new Promise((resolve) => {
    if (!handle) return resolve();
    const { server } = handle;
    const timer = setTimeout(() => resolve(), 1_000);
    timer.unref?.();
    server.close(() => {
      clearTimeout(timer);
      resolve();
    });
    server.closeAllConnections?.();
  });
}

function isExecutable(file) {
  try {
    fs.accessSync(file, fs.constants.X_OK);
    return true;
  } catch {
    return false;
  }
}

function findChrome() {
  const candidates = [];
  for (const envName of ['CHROME_PATH', 'CHROME_BIN', 'GOOGLE_CHROME_BIN', 'SCENE_CHECK_CHROME']) {
    if (process.env[envName]) candidates.push(process.env[envName]);
  }
  candidates.push(
    '/usr/bin/google-chrome',
    '/usr/bin/google-chrome-stable',
    '/usr/bin/chromium',
    '/usr/bin/chromium-browser',
    '/opt/google/chrome/chrome',
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  );
  for (const dir of (process.env.PATH || '').split(path.delimiter)) {
    if (!dir) continue;
    for (const name of ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser', 'chrome']) {
      candidates.push(path.join(dir, name));
    }
  }
  for (const candidate of candidates) {
    if (!candidate) continue;
    try {
      if (fs.statSync(candidate).isFile() && isExecutable(candidate)) return candidate;
    } catch {}
  }
  throw new Error('Google Chrome executable not found; set CHROME_PATH or add Chrome to PATH');
}

function launchChrome({ executable, profileDir, timeoutMs }) {
  return new Promise((resolve, reject) => {
    const args = [
      '--headless=new',
      '--no-sandbox',
      '--disable-dev-shm-usage',
      '--disable-gpu-sandbox',
      '--no-first-run',
      '--no-default-browser-check',
      '--disable-extensions',
      '--disable-background-networking',
      '--disable-background-timer-throttling',
      '--disable-backgrounding-occluded-windows',
      '--disable-renderer-backgrounding',
      '--disable-sync',
      '--disable-default-apps',
      '--disable-component-update',
      '--disable-client-side-phishing-detection',
      '--disable-breakpad',
      '--metrics-recording-only',
      '--mute-audio',
      '--hide-scrollbars',
      `--window-size=${DEFAULT_VIEWPORT.width},${DEFAULT_VIEWPORT.height}`,
      '--use-gl=angle',
      '--use-angle=swiftshader',
      '--enable-unsafe-swiftshader',
      '--ignore-gpu-blocklist',
      '--remote-allow-origins=*',
      `--user-data-dir=${profileDir}`,
      '--remote-debugging-port=0',
      'about:blank',
    ];

    let child;
    try {
      child = spawn(executable, args, { stdio: ['ignore', 'pipe', 'pipe'], detached: true });
    } catch (err) {
      reject(new Error(`Failed to spawn Chrome: ${err.message}`));
      return;
    }

    let stderr = '';
    let stdout = '';
    let settled = false;

    const timer = setTimeout(() => {
      finish(new Error(`Timed out waiting for Chrome DevTools URL after ${timeoutMs}ms`));
    }, timeoutMs);

    function finish(err, wsUrl) {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      child.stderr.off('data', onStderr);
      child.stdout.off('data', onStdout);
      child.off('exit', onExit);
      child.off('error', onError);
      if (err) {
        try {
          if (child.pid != null) process.kill(-child.pid, 'SIGKILL');
        } catch {}
        reject(err);
      } else {
        resolve({ child, wsUrl, stderr, stdout });
      }
    }

    function onStderr(chunk) {
      stderr = appendCap(stderr, chunk);
      const match = stderr.match(/DevTools listening on (ws:\/\/\S+)/);
      if (match) finish(null, match[1]);
    }

    function onStdout(chunk) {
      stdout = appendCap(stdout, chunk);
    }

    function onExit(code, signal) {
      finish(new Error(`Chrome exited before DevTools URL (code=${code}, signal=${signal})\n${stderr}${stdout}`));
    }

    function onError(err) {
      finish(new Error(`Chrome spawn error: ${err.message}`));
    }

    child.stderr.on('data', onStderr);
    child.stdout.on('data', onStdout);
    child.once('exit', onExit);
    child.once('error', onError);
  });
}

function killChrome(child) {
  return new Promise((resolve) => {
    if (!child || child.pid == null) return resolve();
    let done = false;
    const timer = setTimeout(() => {
      if (done) return;
      done = true;
      try {
        process.kill(-child.pid, 'SIGKILL');
      } catch {}
      resolve();
    }, DEFAULTS.killTimeoutMs);
    timer.unref?.();

    child.once('exit', () => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      resolve();
    });

    try {
      process.kill(-child.pid, 'SIGTERM');
    } catch {
      try {
        child.kill('SIGTERM');
      } catch {}
    }
  });
}

class CDP {
  constructor(ws) {
    this.ws = ws;
    this.nextId = 1;
    this.pending = new Map();
    this.listeners = new Map();
    this.closed = false;
    ws.addEventListener('message', (event) => this._onMessage(event.data));
    ws.addEventListener('close', () => this._closeAll(new Error('CDP WebSocket closed')));
  }

  static async connect(url, timeoutMs = DEFAULTS.cdpTimeoutMs) {
    const ws = new WebSocket(url);
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error(`Timed out connecting to ${url}`)), timeoutMs);
      ws.addEventListener('open', () => {
        clearTimeout(timer);
        resolve();
      }, { once: true });
      ws.addEventListener('error', (event) => {
        clearTimeout(timer);
        reject(new Error(`WebSocket connection failed: ${event.message || 'unknown error'}`));
      }, { once: true });
    });
    return new CDP(ws);
  }

  _onMessage(data) {
    let message;
    try {
      message = JSON.parse(typeof data === 'string' ? data : Buffer.from(data).toString('utf8'));
    } catch {
      return;
    }
    if (message.id !== undefined && this.pending.has(message.id)) {
      const entry = this.pending.get(message.id);
      this.pending.delete(message.id);
      if (message.error) {
        entry.reject(new Error(`${entry.method}: ${message.error.message}${message.error.data ? ` (${message.error.data})` : ''}`));
      } else {
        entry.resolve(message.result);
      }
      return;
    }
    if (message.method) {
      const handlers = this.listeners.get(message.method);
      if (handlers) {
        for (const handler of handlers) {
          try {
            handler(message.params || {}, message.sessionId);
          } catch (err) {
            console.error(`CDP handler for ${message.method} failed: ${err.message}`);
          }
        }
      }
    }
  }

  _closeAll(err) {
    if (this.closed) return;
    this.closed = true;
    for (const entry of this.pending.values()) entry.reject(err);
    this.pending.clear();
  }

  on(method, handler) {
    if (!this.listeners.has(method)) this.listeners.set(method, new Set());
    this.listeners.get(method).add(handler);
    return () => this.listeners.get(method)?.delete(handler);
  }

  send(method, params = {}, sessionId = undefined, timeoutMs = DEFAULTS.cdpTimeoutMs) {
    if (this.closed || this.ws.readyState !== WebSocket.OPEN) {
      return Promise.reject(new Error(`CDP not connected (readyState=${this.ws.readyState})`));
    }
    const id = this.nextId++;
    const message = { id, method, params };
    if (sessionId) message.sessionId = sessionId;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id);
        reject(new Error(`${method} timed out after ${timeoutMs}ms`));
      }, timeoutMs);
      this.pending.set(id, {
        method,
        resolve: (value) => {
          clearTimeout(timer);
          resolve(value);
        },
        reject: (err) => {
          clearTimeout(timer);
          reject(err);
        },
      });
      try {
        this.ws.send(JSON.stringify(message));
      } catch (err) {
        clearTimeout(timer);
        this.pending.delete(id);
        reject(new Error(`${method} send failed: ${err.message}`));
      }
    });
  }

  close() {
    this._closeAll(new Error('CDP closed'));
    try {
      this.ws.close();
    } catch {}
  }
}

function countScriptFailures(report) {
  return report.errors.network.filter(
    (entry) => entry.type === 'Script' && !entry.canceled && entry.errorText && entry.errorText !== 'net::ERR_ABORTED',
  ).length;
}

function isBenignResourceFailure(url) {
  return typeof url === 'string' && /\/favicon\.ico(\?.*)?$/i.test(url);
}

function buildChecks(report) {
  const screenshotOk =
    !!report.screenshot && !report.screenshot.error && !!report.screenshot.bytes;
  return {
    noFatalError: !report.fatal,
    noJavaScriptExceptions: report.errors.exceptions.length === 0,
    noConsoleErrors: report.errors.console.length === 0,
    noScriptLoadFailures: countScriptFailures(report) === 0,
    noFailedResources: report.errors.resources.length === 0,
    canvasPresent: report.canvas.count > 0,
    canvasRendered: !!report.canvas.rendered,
    screenshotCaptured: screenshotOk,
    ready: !report.readiness.hasFalse,
  };
}

function formatReadiness(readiness) {
  const entries = Object.entries(readiness.properties || {});
  if (entries.length === 0) return 'no readiness properties defined';
  return entries
    .map(([name, info]) => `${name}=${String(info.value)} (strictTrue=${info.isTrue}, strictFalse=${info.isFalse})`)
    .join(' ');
}

function printSummary(report, jsonPath) {
  const checks = report.checks || {};
  const lines = [
    `scene-check: ${report.ok ? 'OK' : 'FAILED'}`,
    `  html:             ${report.html}`,
    `  url:              ${report.navigation?.url || 'n/a'}`,
    `  server:           http://127.0.0.1:${report.server?.port ?? 'n/a'} (root ${report.root})`,
    `  chrome:           ${report.chrome?.version || 'unknown'}`,
    `  viewport:         ${report.viewport.width}x${report.viewport.height} @${report.viewport.deviceScaleFactor}x mobile=${report.viewport.mobile}`,
    `  navigation:       loaded=${report.navigation?.loaded ?? 'n/a'} error=${report.navigation?.errorText || 'none'}`,
    `  js exceptions:    ${report.errors.exceptions.length}`,
    `  console errors:   ${report.errors.console.length}`,
    `  script failures:  ${countScriptFailures(report)}`,
    `  failed resources: ${report.errors.resources.length}`,
    `  canvas:           count=${report.canvas.count} rendered=${report.canvas.rendered}`,
    `  readiness:        ${formatReadiness(report.readiness)}`,
    `  screenshot:       ${report.screenshot?.file || 'none'} nonBlank=${report.screenshot?.nonBlank ?? 'n/a'} uniqueColors=${report.screenshot?.uniqueColors ?? 'n/a'}`,
    `  checks:           ${Object.entries(checks).map(([name, value]) => `${name}=${value}`).join(' ')}`,
    `  report:           ${jsonPath}`,
  ];
  if (report.fatal) lines.push(`  fatal:            ${String(report.fatal).split('\n')[0]}`);
  console.log(lines.join('\n'));
}

async function main() {
  const args = process.argv.slice(2);
  if (args.length !== 2 || args.includes('-h') || args.includes('--help')) {
    console.error('Usage: node check-scene.mjs <scene.html> <output-prefix>');
    console.error('Writes <output-prefix>.png and <output-prefix>.json');
    return 2;
  }

  const htmlPath = path.resolve(args[0]);
  const outPrefix = path.resolve(args[1]);
  const root = path.dirname(htmlPath);
  const fileName = path.basename(htmlPath);

  let htmlStat;
  try {
    htmlStat = await fsp.stat(htmlPath);
  } catch (err) {
    console.error(`check-scene: cannot read ${htmlPath}: ${err.message}`);
    return 2;
  }
  if (!htmlStat.isFile()) {
    console.error(`check-scene: not a file: ${htmlPath}`);
    return 2;
  }

  const viewport = {
    width: envInt('SCENE_CHECK_WIDTH', DEFAULT_VIEWPORT.width, 1, 8192),
    height: envInt('SCENE_CHECK_HEIGHT', DEFAULT_VIEWPORT.height, 1, 8192),
    deviceScaleFactor: envInt('SCENE_CHECK_DEVICE_SCALE_FACTOR', DEFAULT_VIEWPORT.deviceScaleFactor, 1, 4),
    mobile: process.env.SCENE_CHECK_MOBILE === '1',
  };
  const navigationTimeoutMs = envInt('SCENE_CHECK_NAV_TIMEOUT_MS', DEFAULTS.navigationTimeoutMs, 1_000, 300_000);
  const settleMs = envInt('SCENE_CHECK_SETTLE_MS', DEFAULTS.settleMs, 0, 120_000);

  const tempDir = await fsp.mkdtemp(path.join(os.tmpdir(), 'scene-check-'));
  const profileDir = path.join(tempDir, 'profile');
  await fsp.mkdir(profileDir, { recursive: true });

  const report = {
    tool: 'check-scene.mjs',
    generatedAt: new Date().toISOString(),
    html: htmlPath,
    root,
    outputPrefix: outPrefix,
    viewport,
    server: null,
    chrome: null,
    navigation: null,
    errors: { exceptions: [], console: [], log: [], network: [], resources: [] },
    canvas: { count: 0, items: [], rendered: false },
    readiness: { readyState: null, properties: {}, anyTrue: false, allPresentTrue: true, hasFalse: false },
    screenshot: null,
    checks: {},
    timings: {},
    requests: [],
    fatal: null,
    ok: false,
    files: { json: null, png: null },
  };

  const requests = [];
  const cleanupTasks = [];
  const registerCleanup = (fn) => cleanupTasks.push(fn);
  const runCleanup = async () => {
    const tasks = cleanupTasks.splice(0).reverse();
    for (const task of tasks) {
      try {
        await task();
      } catch {}
    }
  };

  let serverHandle = null;
  let chromeHandle = null;
  let cdp = null;
  let pngBase64 = null;
  const startedAt = Date.now();

  registerCleanup(async () => {
    if (cdp) cdp.close();
  });
  registerCleanup(async () => {
    if (chromeHandle) await killChrome(chromeHandle.child);
  });
  registerCleanup(async () => {
    if (serverHandle) await stopServer(serverHandle);
  });
  registerCleanup(async () => {
    await fsp.rm(tempDir, { recursive: true, force: true });
  });

  const onSignal = (signal) => {
    runCleanup().finally(() => process.exit(signal === 'SIGINT' ? 130 : 143));
  };
  process.once('SIGINT', () => onSignal('SIGINT'));
  process.once('SIGTERM', () => onSignal('SIGTERM'));

  try {
    serverHandle = await startServer(root, (entry) => {
      requests.push(entry);
      if (requests.length > 100) requests.shift();
    });
    report.server = { address: '127.0.0.1', port: serverHandle.port, root };
    const url = `http://127.0.0.1:${serverHandle.port}/${encodeURI(fileName)}`;

    const executable = findChrome();
    const chromeStart = Date.now();
    chromeHandle = await launchChrome({ executable, profileDir, timeoutMs: DEFAULTS.chromeStartTimeoutMs });
    report.timings.chromeStartMs = Date.now() - chromeStart;
    report.chrome = { executable, version: null, userAgent: null, protocolVersion: null };

    const cdpStart = Date.now();
    cdp = await CDP.connect(chromeHandle.wsUrl, DEFAULTS.cdpTimeoutMs);
    report.timings.cdpConnectMs = Date.now() - cdpStart;

    const version = await cdp.send('Browser.getVersion');
    report.chrome.version = version.product || null;
    report.chrome.userAgent = version.userAgent || null;
    report.chrome.protocolVersion = version.protocolVersion || null;

    const { targetId } = await cdp.send('Target.createTarget', { url: 'about:blank' });
    const { sessionId } = await cdp.send('Target.attachToTarget', { targetId, flatten: true });
    report.targetId = targetId;

    cdp.on('Runtime.exceptionThrown', (params) => {
      pushCapped(report.errors.exceptions, formatException(params.exceptionDetails));
    });
    cdp.on('Runtime.consoleAPICalled', (params) => {
      if (params.type === 'error' || params.type === 'assert') {
        pushCapped(report.errors.console, {
          type: params.type,
          text: capText(formatConsoleArgs(params.args || [])),
          url: params.url || null,
          lineNumber: params.lineNumber != null ? params.lineNumber + 1 : null,
        });
      }
    });
    cdp.on('Log.entryAdded', (params) => {
      const entry = params.entry || {};
      if (entry.level === 'error' || entry.level === 'warning') {
        pushCapped(report.errors.log, {
          level: entry.level,
          source: entry.source || null,
          text: capText(entry.text || null),
          url: entry.url || null,
          lineNumber: entry.lineNumber != null ? entry.lineNumber + 1 : null,
        });
      }
    });
    cdp.on('Network.loadingFailed', (params) => {
      pushCapped(report.errors.network, {
        requestId: params.requestId || null,
        type: params.type || null,
        errorText: params.errorText || null,
        canceled: !!params.canceled,
      });
    });
    cdp.on('Network.responseReceived', (params) => {
      const response = params.response || {};
      if (response.status >= 400 && !isBenignResourceFailure(response.url)) {
        pushCapped(report.errors.resources, {
          url: response.url || null,
          status: response.status,
          mimeType: response.mimeType || null,
        });
      }
    });
    cdp.on('Inspector.targetCrashed', () => {
      report.pageCrashed = true;
    });
    cdp.on('Page.javascriptDialogOpening', async (params, sid) => {
      try {
        await cdp.send('Page.handleJavaScriptDialog', { accept: true }, sid);
      } catch {}
    });

    await cdp.send('Page.enable', {}, sessionId);
    await cdp.send('Runtime.enable', {}, sessionId);
    await cdp.send('Network.enable', {}, sessionId);
    await cdp.send('Log.enable', {}, sessionId);
    await cdp.send(
      'Emulation.setDeviceMetricsOverride',
      {
        width: viewport.width,
        height: viewport.height,
        deviceScaleFactor: viewport.deviceScaleFactor,
        mobile: viewport.mobile,
      },
      sessionId,
    );

    const navigationStart = Date.now();
    const loadFired = new Promise((resolve) => {
      const off = cdp.on('Page.loadEventFired', (params, sid) => {
        if (sid !== sessionId) return;
        off();
        resolve(true);
      });
    });

    let navError = null;
    let navResult = null;
    try {
      navResult = await cdp.send('Page.navigate', { url }, sessionId, navigationTimeoutMs);
    } catch (err) {
      navError = err.message;
    }

    let loaded = false;
    if (navResult && navResult.errorText) {
      navError = navResult.errorText;
    } else {
      loaded = await Promise.race([loadFired, sleep(navigationTimeoutMs).then(() => false)]);
    }
    report.timings.navigationMs = Date.now() - navigationStart;
    report.navigation = {
      url,
      loaded,
      errorText: navError,
      frameId: navResult?.frameId || null,
      loaderId: navResult?.loaderId || null,
    };

    await sleep(settleMs);
    report.timings.settleMs = settleMs;

    const inspectStart = Date.now();
    let inspection = null;
    try {
      const evalResult = await cdp.send(
        'Runtime.evaluate',
        { expression: INSPECT_EXPRESSION, returnByValue: true, awaitPromise: false },
        sessionId,
        DEFAULTS.cdpTimeoutMs,
      );
      if (evalResult.exceptionDetails) {
        inspection = { error: formatException(evalResult.exceptionDetails) };
      } else {
        inspection = evalResult.result?.value ?? null;
      }
    } catch (err) {
      inspection = { error: err.message };
    }
    report.timings.inspectMs = Date.now() - inspectStart;

    if (inspection && !inspection.error) {
      report.readiness.readyState = inspection.readyState ?? null;
      report.readiness.properties = inspection.readinessProps || {};
      const entries = Object.entries(report.readiness.properties);
      report.readiness.anyTrue = entries.some(([, info]) => info.isTrue);
      report.readiness.hasFalse = entries.some(([, info]) => info.isFalse);
      report.readiness.allPresentTrue = entries.every(([, info]) => info.isTrue);
      report.canvas.count = inspection.canvasCount || 0;
      report.canvas.items = inspection.canvases || [];
      report.canvas.rendered = report.canvas.items.some(
        (item) =>
          item.visible &&
          item.width > 0 &&
          item.height > 0 &&
          (item.context === 'webgl' || item.context === 'webgl2'),
      );
    } else if (inspection && inspection.error) {
      report.inspectionError = inspection.error;
    }

    const screenshotStart = Date.now();
    try {
      const shot = await cdp.send(
        'Page.captureScreenshot',
        { format: 'png', fromSurface: true, captureBeyondViewport: false },
        sessionId,
        DEFAULTS.cdpTimeoutMs,
      );
      pngBase64 = shot.data;
      report.timings.screenshotMs = Date.now() - screenshotStart;
      report.screenshot = {
        width: viewport.width,
        height: viewport.height,
        bytes: Buffer.byteLength(pngBase64, 'base64'),
        nonBlank: null,
        uniqueColors: null,
      };

      try {
        const analysisResult = await cdp.send(
          'Runtime.evaluate',
          {
            expression: screenshotAnalysisExpression(`data:image/png;base64,${pngBase64}`),
            returnByValue: true,
            awaitPromise: true,
          },
          sessionId,
          DEFAULTS.cdpTimeoutMs,
        );
        if (analysisResult.exceptionDetails) {
          report.screenshot.analysis = { error: formatException(analysisResult.exceptionDetails) };
        } else {
          const analysis = analysisResult.result?.value ?? null;
          report.screenshot.analysis = analysis;
          if (analysis && !analysis.error) {
            report.screenshot.width = analysis.width ?? report.screenshot.width;
            report.screenshot.height = analysis.height ?? report.screenshot.height;
            report.screenshot.nonBlank = !!analysis.nonBlank;
            report.screenshot.uniqueColors = analysis.uniqueColors ?? null;
          }
        }
      } catch (err) {
        report.screenshot.analysis = { error: err.message };
      }
    } catch (err) {
      report.screenshot = { error: err.message };
    }
  } catch (err) {
    report.fatal = err && err.stack ? err.stack : String(err);
  } finally {
    report.timings.totalMs = Date.now() - startedAt;
    report.requests = requests.slice(-50);
    report.checks = buildChecks(report);
    await runCleanup();
  }

  const jsonPath = `${outPrefix}.json`;
  const pngPath = `${outPrefix}.png`;
  try {
    await fsp.mkdir(path.dirname(outPrefix), { recursive: true });
    if (pngBase64) {
      await fsp.writeFile(pngPath, Buffer.from(pngBase64, 'base64'));
      if (report.screenshot) report.screenshot.file = pngPath;
    }
    report.ok = Object.values(report.checks).every(Boolean);
    report.files = { json: jsonPath, png: pngBase64 ? pngPath : null };
    await fsp.writeFile(jsonPath, JSON.stringify(report, null, 2) + '\n');
  } catch (err) {
    console.error(`check-scene: failed to write output files: ${err.message}`);
    return 2;
  }

  printSummary(report, jsonPath);
  return report.ok ? 0 : 1;
}

main()
  .then((code) => {
    process.exitCode = code;
  })
  .catch((err) => {
    console.error(`check-scene: ${err && err.stack ? err.stack : err}`);
    process.exitCode = 2;
  });
