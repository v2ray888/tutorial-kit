#!/usr/bin/env node
/**
 * tutorial-kit MCP server —— 零依赖 stdio 实现（JSON-RPC 2.0，行分隔）。
 *
 * 任何支持 MCP 的客户端都能挂：
 *   {"mcpServers":{"tutorial-kit":{"command":"node","args":["/path/to/mcp/server.mjs"]}}}
 *
 * 通过 spawn 调同目录上一级的 tk.py，保持「CLI 是内核、MCP 只是外壳」。
 */
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';
import { createInterface } from 'node:readline';

const HERE = dirname(fileURLToPath(import.meta.url));
const TK = resolve(HERE, '..', 'tk.py');
const PY = process.env.TK_PYTHON || 'python3';

const TOOLS = [
  {
    name: 'tk_doctor',
    description: '检查当前机器是否具备出片条件：playwright-core、chromium、ffmpeg、edge-tts、中文字体。首次使用或换机器时先跑这个。',
    inputSchema: { type: 'object', properties: {}, additionalProperties: false },
  },
  {
    name: 'tk_init',
    description: '在指定目录生成一份 app.json 模板（含示例界面与步骤），作为新教程的起点。',
    inputSchema: {
      type: 'object',
      properties: { path: { type: 'string', description: '输出目录，默认当前目录' } },
      additionalProperties: false,
    },
  },
  {
    name: 'tk_screens',
    description: '按 app.json 里的 screens 定义渲染 iOS 风格界面图（390×844 @2.7x → 1053×2279 PNG）。只出图，不改内容。',
    inputSchema: {
      type: 'object',
      properties: { app: { type: 'string', description: 'app.json 的路径' } },
      required: ['app'], additionalProperties: false,
    },
  },
  {
    name: 'tk_guide',
    description: '把 app.json 的步骤 + 已渲染截图拼成一张 1080 宽的竖版长图（封面/准备/步骤/提醒/FAQ/结尾）。',
    inputSchema: {
      type: 'object',
      properties: { app: { type: 'string', description: 'app.json 的路径' } },
      required: ['app'], additionalProperties: false,
    },
  },
  {
    name: 'tk_video',
    description: '把 app.json 的配音稿用 edge-tts 合成语音，与界面图逐帧合成 720×1280 竖版视频（含淡入淡出）。耗时约 1–3 分钟。',
    inputSchema: {
      type: 'object',
      properties: {
        app: { type: 'string', description: 'app.json 的路径' },
        voice: { type: 'string', description: 'edge-tts 音色，默认 zh-CN-XiaoxiaoNeural' },
        rate: { type: 'string', description: '语速，默认 +4%' },
      },
      required: ['app'], additionalProperties: false,
    },
  },
  {
    name: 'tk_site',
    description: '生成移动端优先的静态教程站：9:16 视频播放器、目录、逐步图、FAQ、长图下载。输出到 out/<slug>/site。',
    inputSchema: {
      type: 'object',
      properties: { app: { type: 'string', description: 'app.json 的路径' } },
      required: ['app'], additionalProperties: false,
    },
  },
  {
    name: 'tk_all',
    description: '一条命令跑完整条产线：渲染界面 → 拼长图 → 合成视频 → 生成站点。新教程首选。',
    inputSchema: {
      type: 'object',
      properties: {
        app: { type: 'string', description: 'app.json 的路径' },
        voice: { type: 'string', description: 'edge-tts 音色' },
        rate: { type: 'string', description: '语速' },
      },
      required: ['app'], additionalProperties: false,
    },
  },
  {
    name: 'tk_deploy',
    description: '把站点目录部署到 Cloudflare Pages（项目不存在会自动创建）。需要环境变量 CLOUDFLARE_API_TOKEN 与 CLOUDFLARE_ACCOUNT_ID。',
    inputSchema: {
      type: 'object',
      properties: {
        dir: { type: 'string', description: '站点目录，如 out/demo/site' },
        project: { type: 'string', description: 'Pages 项目名' },
        branch: { type: 'string', description: '分支，默认 main' },
      },
      required: ['dir', 'project'], additionalProperties: false,
    },
  },
];

function runTk(args) {
  return new Promise((res) => {
    const p = spawn(PY, [TK, ...args], { env: process.env });
    let out = '', err = '';
    p.stdout.on('data', (d) => { out += d; });
    p.stderr.on('data', (d) => { err += d; });
    p.on('close', (code) => res({ code, out, err }));
  });
}

async function callTool(name, a) {
  let args;
  switch (name) {
    case 'tk_doctor': args = ['doctor']; break;
    case 'tk_init': args = ['init', a.path || '.']; break;
    case 'tk_screens': args = ['screens', a.app]; break;
    case 'tk_guide': args = ['guide', a.app]; break;
    case 'tk_site': args = ['site', a.app]; break;
    case 'tk_video':
      args = ['video', a.app];
      if (a.voice) args.push('--voice', a.voice);
      if (a.rate) args.push('--rate', a.rate);
      break;
    case 'tk_all':
      args = ['all', a.app];
      if (a.voice) args.push('--voice', a.voice);
      if (a.rate) args.push('--rate', a.rate);
      break;
    case 'tk_deploy':
      args = ['deploy', a.dir, '--project', a.project];
      if (a.branch) args.push('--branch', a.branch);
      break;
    default:
      return { content: [{ type: 'text', text: `未知工具：${name}` }], isError: true };
  }
  const r = await runTk(args);
  const text = [r.out.trim(), r.err.trim()].filter(Boolean).join('\n');
  return { content: [{ type: 'text', text: text || `(exit ${r.code})` }], isError: r.code !== 0 };
}

const send = (o) => process.stdout.write(JSON.stringify(o) + '\n');

const rl = createInterface({ input: process.stdin });
rl.on('line', async (line) => {
  const s = line.trim();
  if (!s) return;
  let msg;
  try { msg = JSON.parse(s); } catch { return; }
  const { id, method, params } = msg;

  if (method === 'initialize') {
    return send({
      jsonrpc: '2.0', id,
      result: {
        protocolVersion: params?.protocolVersion || '2024-11-05',
        capabilities: { tools: { listChanged: false } },
        serverInfo: { name: 'tutorial-kit', version: '0.1.0' },
      },
    });
  }
  if (method === 'notifications/initialized' || method === 'initialized') return;
  if (method === 'tools/list') return send({ jsonrpc: '2.0', id, result: { tools: TOOLS } });
  if (method === 'tools/call') {
    try {
      const result = await callTool(params?.name, params?.arguments || {});
      return send({ jsonrpc: '2.0', id, result });
    } catch (e) {
      return send({ jsonrpc: '2.0', id, result: { content: [{ type: 'text', text: String(e) }], isError: true } });
    }
  }
  if (method === 'ping') return send({ jsonrpc: '2.0', id, result: {} });
  if (id !== undefined) send({ jsonrpc: '2.0', id, error: { code: -32601, message: `未实现：${method}` } });
});
