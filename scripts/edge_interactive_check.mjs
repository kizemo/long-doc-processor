#!/usr/bin/env node
/**
 * edge_interactive_check.mjs — 目录锚点【交互式】验收（真实浏览器点击）。
 *
 * 用法：
 *   node edge_interactive_check.mjs <html路径> [--out <report.json>]
 *
 * 做什么：
 *   用 Edge（headless=new + --remote-debugging-port）起一个真实浏览器，
 *   通过 CDP（Node ≥22 自带的全局 WebSocket，不引入任何 npm 依赖）连上页面，
 *   在页面里【真实 click】每一个目录锚点，逐个检查：
 *     - 目标元素存在
 *     - location.hash 与锚点 id 一致
 *     - 页面确实滚动了
 *     - 目标标题进入视口（点击后能被看到）
 *   最后输出 JSON 报告 + 控制台可读汇总。
 *
 * 为什么不能只做静态断链检查（规约 ANCHOR-INTERACTIVE-CHECK）：
 *   静态检查只能证明「锚点 id 存在」，证明不了「用户点得动、跳得准」。
 *
 * 坑（已踩）：
 *   1) Edge headless 对【含中文的 file:// URL 与输出路径】会
 *      `Page load failed: net::ERR_FILE_NOT_FOUND`，且【不产出任何文件、退出码仍是 0】。
 *      => 必须先把 HTML 复制到【纯 ASCII 的系统临时目录】再渲染。
 *   2) 平滑滚动不能用固定 sleep 断言（点了锚点后动画还没走完，会误判失败）。
 *      => 必须【轮询 window.scrollY 直到稳定】（连续两次相同或超时）再断言。
 *   2b) 页面开了 scroll-behavior: smooth 后，【复位用的 scrollTo(0,0) 本身也是平滑动画】；
 *      动画没走完就 click 锚点，会被这个未结束的滚动吞掉（表现：点了没反应、scrollY 停在 0）。
 *      => 复位之后也要等 settle，再点。
 *   3) 本机 Python 没有 websocket 库 => 交互脚本用 Node 的全局 WebSocket 写。
 *
 * 退出码：0 = 全部锚点通过；1 = 有锚点不合格；2 = 环境问题（找不到 Edge / 连不上 CDP / 取不到结果）
 *
 * 用户偏好：浏览器调试用 Edge，不用 Chrome。
 */

import { spawn } from 'node:child_process';
import { mkdtempSync, copyFileSync, writeFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const EDGE_CANDIDATES = [
  'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe',
  'C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe',
];

function findEdge() {
  for (const c of EDGE_CANDIDATES) if (existsSync(c)) return c;
  for (const name of ['msedge', 'msedge.exe']) {
    for (const dir of (process.env.PATH || '').split(';')) {
      if (!dir) continue;
      const p = join(dir, name);
      if (existsSync(p)) return p;
    }
  }
  return null;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function waitForTargets(port, tries = 80) {
  for (let i = 0; i < tries; i++) {
    try {
      const res = await fetch(`http://127.0.0.1:${port}/json/list`);
      const list = await res.json();
      const pages = list.filter((t) => t.type === 'page' && t.webSocketDebuggerUrl);
      if (pages.length) return pages;
    } catch { /* CDP not up yet */ }
    await sleep(250);
  }
  throw new Error('Edge CDP /json/list 无响应');
}

class CDP {
  constructor(ws) {
    this.ws = ws;
    this.id = 0;
    this.pending = new Map();
  }

  static async connect(url) {
    const ws = new WebSocket(url);
    await new Promise((res, rej) => {
      ws.addEventListener('open', res, { once: true });
      ws.addEventListener('error', rej, { once: true });
    });
    const cdp = new CDP(ws);
    ws.addEventListener('message', (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && cdp.pending.has(msg.id)) {
        const { resolve: rs, reject: rj } = cdp.pending.get(msg.id);
        cdp.pending.delete(msg.id);
        if (msg.error) rj(new Error(JSON.stringify(msg.error)));
        else rs(msg.result);
      }
    });
    return cdp;
  }

  send(method, params = {}, timeoutMs = 30000) {
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
      setTimeout(() => {
        if (this.pending.has(id)) {
          this.pending.delete(id);
          reject(new Error(`${method} 超时`));
        }
      }, timeoutMs);
    });
  }

  close() {
    try { this.ws.close(); } catch { /* noop */ }
  }
}

/**
 * 页面内脚本：真实 click 每个目录锚点并逐项断言。
 * 关键：点击后【轮询 scrollY 直到稳定】，而不是固定 sleep。
 */
const PAGE_SCRIPT = `(async () => {
  const out = {
    tocCount: 0, anchors: [],
    scrollBehavior: '', docHeight: 0, hOverflow: false, viewport: {w: 0, h: 0}
  };
  const toc = Array.from(document.querySelectorAll('.toc a[href^="#"]'));
  out.tocCount = toc.length;
  out.scrollBehavior = getComputedStyle(document.documentElement).scrollBehavior || '(unspecified)';
  out.docHeight = document.documentElement.scrollHeight;
  out.viewport = {w: window.innerWidth, h: window.innerHeight};
  out.hOverflow = document.documentElement.scrollWidth > window.innerWidth + 2;

  const scrollSettled = async () => {
    let last = -1, stable = 0;
    for (let t = 0; t < 30; t++) {            // 最多 3s
      await new Promise(r => setTimeout(r, 100));
      const y = Math.round(window.scrollY);
      if (y === last) { stable++; if (stable >= 2) return true; }
      else { stable = 0; last = y; }
    }
    return false;
  };

  // 复位必须【瞬时】完成，不能用平滑动画：
  // 页面开了 scroll-behavior: smooth 后，scrollTo(0,0) 默认也是平滑动画，
  // 动画未结束时 click 锚点会被这个未结束的滚动吞掉（表现为「点了没反应、scrollY 停在 0」）。
  // behavior:'instant' 显式覆盖 CSS 的 scroll-behavior。
  const resetTop = async () => {
    window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
    for (let t = 0; t < 20; t++) {
      await new Promise(r => setTimeout(r, 25));
      if (Math.round(window.scrollY) === 0) return true;
    }
    return false;
  };

  // 点了之后等【目标真的到位】（标题顶端落在视口顶部附近），
  // 而不是只看 scrollY 是否稳定 —— 平滑滚动中途可能短暂停顿，只看稳定会误判。
  const waitTargetArrived = async (target) => {
    for (let t = 0; t < 40; t++) {            // 最多 4s
      await new Promise(r => setTimeout(r, 100));
      if (!target) return false;
      const top = target.getBoundingClientRect().top;
      if (top >= -4 && top <= 64) return true;   // scroll-margin-top: 1rem ≈ 16px
      // 文档末尾的锚点：页面已经滚到底也到不了「顶部位置」，
      // 此时只要目标已进入视口就算到位（否则末尾锚点会被误判为假红）。
      const maxScroll = document.documentElement.scrollHeight - window.innerHeight;
      if (window.scrollY >= maxScroll - 2 && top >= -4 && top < window.innerHeight) return true;
    }
    return false;
  };

  for (const a of toc) {
    const href = a.getAttribute('href') || '';
    const rawId = href.slice(1);
    let id = rawId;
    try { id = decodeURIComponent(rawId); } catch { /* keep raw */ }
    const target = document.getElementById(id);
    const rec = { text: (a.textContent || '').trim(), href, id, exists: !!target };

    rec.resetOk = await resetTop();
    const before = window.scrollY;

    // 坑 4：目标【本就在视口内】时（例如短文档、整页都放得下），
    // 点击后 scrollY 合法地保持 0，脚本却会判「未滚动 / 目标未滚动到位」=> 假红。
    // 所以点击前先记录目标是否已在视口内；已在视口内则「不滚动」视为合格。
    if (target) {
      const r0 = target.getBoundingClientRect();
      rec.alreadyVisible = r0.top >= 0 && r0.bottom <= window.innerHeight;
    } else {
      rec.alreadyVisible = false;
    }

    try { a.click(); } catch (e) { rec.clickError = String(e); }
    const settled = await scrollSettled();      // 等滚动停下来
    // 目标本就在视口内时，页面可能压根不可滚动（短文档），此时「滚动到位」无意义，
    // 跳过等待（到达与否由 targetVisible 兜底），避免每锚点白等 4s。
    const arrived = rec.alreadyVisible ? true : await waitTargetArrived(target);

    rec.settled = settled;
    rec.arrived = arrived;
    rec.hashAfter = decodeURIComponent(location.hash.replace(/^#/, ''));
    rec.hashMatched = rec.hashAfter === id;
    rec.scrolled = window.scrollY > before + 1;
    rec.scrollY = Math.round(window.scrollY);
    if (target) {
      const rect = target.getBoundingClientRect();
      rec.targetTop = Math.round(rect.top);
      rec.targetVisible = rect.top < window.innerHeight && rect.bottom > 0;
      rec.targetInUpperHalf = rect.top >= -4 && rect.top < window.innerHeight * 0.5;
      const cs = getComputedStyle(target);
      rec.scrollMarginTop = cs.scrollMarginTop;
      rec.hasScrollMargin = !!cs.scrollMarginTop && cs.scrollMarginTop !== '0px';
    }
    out.anchors.push(rec);
  }
  window.scrollTo(0, 0);
  return JSON.stringify(out);
})()`;

async function main() {
  const args = process.argv.slice(2);
  const htmlArg = args.find((a) => !a.startsWith('--'));
  const outIdx = args.indexOf('--out');
  const outPath = outIdx >= 0 && args[outIdx + 1] ? args[outIdx + 1] : null;

  if (!htmlArg) {
    console.error('Usage: node edge_interactive_check.mjs <html路径> [--out <report.json>]');
    process.exit(2);
  }
  const htmlPath = resolve(htmlArg);
  if (!existsSync(htmlPath)) {
    console.error(`ERROR: input not found: ${htmlPath}`);
    process.exit(2);
  }

  const edge = findEdge();
  if (!edge) {
    console.error('[edge] 找不到 msedge.exe ✗（交互式验收必须用 Edge）');
    process.exit(2);
  }

  // 坑 1：中文路径 ⇒ 复制到纯 ASCII 临时目录再渲染
  const work = mkdtempSync(join(tmpdir(), 'ldp_edge_int_'));
  const localHtml = join(work, 'doc.html');
  copyFileSync(htmlPath, localHtml);
  const url = pathToFileURL(localHtml).href;
  const port = 9200 + Math.floor(Math.random() * 700);
  const prof = join(work, 'prof');

  console.log(`[edge] 浏览器：${edge}`);
  console.log(`[edge] 渲染副本(ASCII)：${localHtml}`);
  console.log(`[edge] CDP 端口：${port}`);

  const proc = spawn(edge, [
    '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
    '--no-first-run', '--no-default-browser-check', '--disable-extensions',
    `--remote-debugging-port=${port}`, `--user-data-dir=${prof}`,
    '--window-size=1440,2000', url,
  ], { stdio: ['ignore', 'pipe', 'pipe'] });

  let stderrBuf = '';
  proc.stderr.on('data', (d) => { stderrBuf += d.toString(); });
  proc.stdout.on('data', () => {});

  let report = null;
  try {
    const pages = await waitForTargets(port);
    const cdp = await CDP.connect(pages[0].webSocketDebuggerUrl);
    await cdp.send('Page.enable');
    await cdp.send('Runtime.enable');
    await sleep(900); // 等页面完成排版

    const res = await cdp.send('Runtime.evaluate', {
      expression: PAGE_SCRIPT,
      awaitPromise: true,
      returnByValue: true,
      // 锚点越多，页面内脚本跑得越久（每个锚点都要等滚动稳定 + 到位），
      // 30s 默认超时对长文档不够 —— 这里给到 10 分钟。
    }, 600000);
    if (res.exceptionDetails) {
      console.error('[edge] 页面脚本异常：' + JSON.stringify(res.exceptionDetails).slice(0, 600));
    } else {
      const raw = res.result && res.result.value;
      report = typeof raw === 'string' ? JSON.parse(raw) : raw;
    }
    cdp.close();
  } catch (e) {
    console.error('[edge] 失败：' + e.message);
  } finally {
    try { proc.kill(); } catch { /* noop */ }
  }

  if (!report) {
    console.error('[edge] 未取到交互结果 ✗');
    stderrBuf.split('\n')
      .filter((l) => /ERR_FILE|failed/i.test(l))
      .slice(0, 3)
      .forEach((l) => console.error('      | ' + l.slice(0, 200)));
    process.exit(2);
  }

  if (outPath) {
    const p = resolve(outPath);
    writeFileSync(p, JSON.stringify(report, null, 2), 'utf8');
  }

  console.log('\n=== Edge 交互式验收（真实 click 目录锚点）===');
  console.log(`目录锚点数：${report.tocCount}`);
  console.log(`scroll-behavior：${report.scrollBehavior}`);
  console.log(`文档高度：${report.docHeight}px  横向溢出：${report.hOverflow ? '有 ✗' : '无 ✓'}`);
  console.log('');

  let bad = 0;
  for (const a of report.anchors) {
    const problems = [];
    // 目标本来就在视口内 => 不要求发生滚动（见 PAGE_SCRIPT 里的「坑 4」）
    const needsScroll = !a.alreadyVisible;
    if (!a.exists) problems.push('目标元素不存在');
    if (!a.hashMatched) problems.push(`hash 不匹配(${a.hashAfter})`);
    if (needsScroll && !a.scrolled) problems.push('未滚动');
    if (!a.targetVisible) problems.push('目标不在视口内');
    if (needsScroll && !a.arrived) problems.push('目标未滚动到位');
    if (!a.settled) problems.push('滚动未在 3s 内稳定');
    if (problems.length) bad++;
    console.log(`${problems.length ? '✗' : '✓'} ${a.text}`);
    console.log(`    scrollY=${a.scrollY} targetTop=${a.targetTop} visible=${a.targetVisible} alreadyVisible=${a.alreadyVisible} ${problems.join(' / ')}`);
  }

  console.log('');
  console.log(`结果：锚点 ${report.anchors.length} 个，通过 ${report.anchors.length - bad}，异常 ${bad}`);
  if (outPath) console.log(`报告：${resolve(outPath)}`);
  process.exit(bad ? 1 : 0);
}

main();
