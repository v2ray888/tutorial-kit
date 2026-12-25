# tutorial-kit

把一份 `app.json` 变成 **教程长图 + 竖版配音视频 + 静态站**，一条命令。

不是截图拼贴，不是 AI 生图 —— 界面图是从 JSON 描述渲染出来的（HTML/CSS + SVG，playwright 截图），所以改一行文案、重跑一次就出新片。

```
app.json ──▶ 界面图 1053×2279 ──▶ 长图 1080 宽
                            ├──▶ 视频 720×1280（edge-tts 配音 + ffmpeg）
                            └──▶ 静态站 ──▶ Cloudflare Pages
```

## 安装

```bash
git clone <repo> tutorial-kit && cd tutorial-kit
pip install edge-tts pillow
npm i playwright-core            # 或全局：npm i -g playwright-core
sudo apt install ffmpeg chromium fonts-noto-cjk    # 其他系统见下
python3 tk.py doctor             # 自检，全绿才能跑
```

macOS：`brew install ffmpeg` + `npx playwright install chromium`，中文字体自带。
Docker：`docker build -t tk . && docker run --rm -v $PWD:/w tk tk doctor`

## 3 分钟出第一份

```bash
python3 tk.py init demo && cd demo
# 改 app.json：标题、步骤、要点、口播稿
python3 tk.py all app.json
open out/demo/site/index.html
```

产物：

```
out/demo/
├── screens/          # 每屏 PNG，1053×2279
├── demo-guide.png    # 长图
├── demo.mp4          # 竖版视频
└── site/             # 静态站（index.html + video + img/*.webp）
```

## 上线

```bash
export CLOUDFLARE_API_TOKEN=xxx
export CLOUDFLARE_ACCOUNT_ID=yyy
python3 tk.py deploy out/demo/site --project my-tutorial
```

项目不存在会自动创建，返回 `https://<hash>.<project>.pages.dev`。

## 给别的 AI 用（MCP）

零依赖 stdio 服务器，8 个工具：

```json
{
  "mcpServers": {
    "tutorial-kit": { "command": "node", "args": ["/绝对路径/tutorial-kit/mcp/server.mjs"] }
  }
}
```

挂上之后可以直接说「把这个 App 做成教程」，模型会自己调 `tk_init` → 填 `app.json` → `tk_all` → `tk_deploy`。
配合仓库根目录的 `SKILL.md`（把 SKILL.md 放进模型的 skills 目录）效果最好 —— 工具是手，说明书才是手艺。

## 屏幕 DSL 速查

```jsonc
{"nav":{"title":"某App","left":"gear","right":"plus"},"tab":0,
 "body":[
   {"card":[{"icon":"cloud","label":"云同步","toggle":true},
            {"label":"同步间隔","value":"手动","chev":true}]},
   {"ghead":"高级"},
   {"note":"灰色说明"},
   {"empty":{"t":"暂无节点","s":"点右上角 +"}}
 ]}
```

行类型：开关 / 值+箭头 / 红框高亮 / 标题+提示 / 节点行 / 订阅行 / 单选行。
图标与国旗内置；不够用写 `html` 逃生舱，别硬凑。完整字段见 `SKILL.md`。

## 已知边界

- 界面是**近似复刻**，不是像素级还原；要 1:1 得用真机截图。
- 复杂自定义屏（App Store 页、扫码页）走 `html` 逃生舱，这部分由模型现写。
- 视频是「静帧 + 配音 + 淡入淡出」，没有运镜和光标动画。
- 依赖 playwright + chromium，纯 Serverless（CF Workers）跑不了，需要容器或本机。

## 目录

```
tk.py               CLI 全部逻辑（单文件，无外部框架依赖）
templates/ui.css    界面组件样式（390×844 画布）
examples/demo/      可直接跑的示例数据
mcp/server.mjs      零依赖 MCP 服务器
SKILL.md            给模型看的说明书
Dockerfile          含 chromium + ffmpeg + 中文字体
```

## 多端

同一条产线支持 iOS 与 Android：在 `app.json` 写 `"theme": "android"`，会切到 Material 3 皮肤（412×915 画布、App Bar、圆角 16 卡片、M3 开关、pill 导航），长图/视频/站点自动按新比例排版，命令一个字都不用改。

```bash
python3 tk.py all examples/demo/app.json        # iOS
# app.json 加 "theme": "android" 后同一命令即出安卓版
```

Windows 桌面端也已内置（`"theme": "win"`）：

```bash
python3 tk.py all examples/desktop/app.json      # Clash Verge Rev 7 步，1280×800 窗口
python3 tk.py all examples/android/app.json      # Clash Meta for Android 8 步，412×915
```

窗口皮肤含标题栏（− □ ×）、92px 左侧功能栏、双列卡片；长图图宽 940、视频自动转 1280×720 横版、站点视频 16:9。三套皮肤共用同一份 app.json 字段，切 `theme` 即可。

网页也有（`"theme": "web"`），画布是 1440×900 的浏览器窗口，带标签栏、前进后退、地址栏：

```bash
python3 tk.py all examples/web/app.json          # Gmail 注册 8 步，1440×900 浏览器
```

网页信息密度高，视频用 1280×800「上图下字幕条」横版（左右分栏会把字压糊），长图图宽 940，站点容器放宽到 1120px。

| theme | 画布 | 视频 | 长图图宽 |
|---|---|---|---|
| ios | 390×844 | 720×1280 | 600 |
| android | 412×915 | 720×1280 | 600 |
| win | 1280×800 | 1280×720 | 940 |
| web | 1440×900 | 1280×800 | 1000 |

网页皮肤常用件：`.tabs/.tab/.omni/.nb` 浏览器 chrome，`.gpage/.gcard/.gtitle/.gsub/.gfield/.gbtn/.gfoot/.glink/.gbar/.gsug/.gterms/.gchk/.gbox` 表单件；`.gpage.top` 顶部对齐（账号页），`.gpage` 居中（登录页）。

## 与 vistaro 互通

同一份 `app.json` 可以再导出一份给 [vistaro](https://www.npmjs.com/package/vistaro) 的时间轴（它是给 agent 用的 demo 视频 CLI）：

```bash
python3 tk.py vistaro examples/web/app.json
npx vistaro check  out/gmail/vistaro
npx vistaro export out/gmail/vistaro -o demo.mp4 -w 1440 -H 900 --guide
```

它会拿到 `index.html`（8 屏 mockup + 适配层）和 `vistaro.config.json`（15 条动作）。差别：

- 我们出的是「图 + 字幕条」的幻灯片视频，它出的是全屏原生 UI + 光标飞行 + 点击涟漪 + 转场
- 它的旁白只能用 OpenAI TTS 或 macOS `say`；Linux 上就用它出静音画面，再拿 edge-tts 的音轨按同一时间轴贴上去
- 它另外给 `guide.html`（每步一张裁剪图），不是我们的 1080 长图和静态站

`steps[].hit` 是给它的选择器：这一屏的教学动作发生在**上一屏**的哪个元素上，转换时会自动插一条 `click`。

### 有声演示片（vistaro 画面 + 我们的中文旁白）

```bash
python3 tk.py narrated examples/web/app.json
# → out/gmail/gmail-narrated.mp4  1440×900，全屏原生 UI + 光标 + 中文配音
```

缝合方式：**先跑 edge-tts 拿到每段真实时长，再拿这些时长去写 vistaro 的时间轴**。所以音画不是估出来的，是同一组数字算出来的，长片也不漂。

- 每屏的口播起点 = 前面所有语音的累加；点击动作自动提前 0.9 秒，让光标飞到按钮上、点下去、再切屏，声音正好落在新一屏的第一句
- 开场/结尾用 vistaro 的 title card，标题、准备事项、结语都取自 `app.json` 的 `hero` / `prepare` / `end_*`
- 语音按 `文本哈希` 缓存到 `out/<slug>/voice/`，改一句口播只重生成那一句
- 四端都支持，只有两个参数按端变：录制倍率 `NARR_SCALE`（ios/android 3 倍、win/web 1 倍，即 1170×2532 / 1236×2745 / 1280×800 / 1440×900）和字幕缩放（手机 0.45，否则 4% 帧高在 9:19.5 画幅里会糊满屏）
- 已知瑕疵：手机端字幕会压到底部 tab bar 上，vistaro 只避让 target 和光标，不认你那根 tab bar
- 需要本机有 vistaro：`TK_VISTARO=/path/to/vistaro`（不给就走 `npx -y vistaro`）；自备 chromium 时设 `VISTARO_BROWSER=/usr/local/bin/chromium`

### 一份 app.json 出四种产物

| 命令 | 产物 | 用途 |
|---|---|---|
| `tk guide` | 1080 长图 | 小红书、公众号、图文教程站 |
| `tk video` | 720×1280 竖版配音 | 抖音、快手、视频号 |
| `tk narrated` | 有声演示片（尺寸随 theme 变） | 官网、B 站、YouTube、软件落地页 |
| `tk site` | 静态站 | Cloudflare Pages |
