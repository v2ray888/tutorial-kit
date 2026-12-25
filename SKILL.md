---
name: app-tutorial-pipeline
description: 做某款 App「怎么下载、怎么设置、怎么避开坑」的图文 + 视频 + 网页教程时使用。自绘界面图 → 竖版长图 → 配音视频 → 静态站 → 部署。触发词：做XX教程、教程视频、图文教程、界面复刻、tk all。
---

# App 教程产线（tutorial-kit）

## 什么时候用

用户要「做某款 App/网站怎么用的教程」、要图文、要视频、要能发给别人照着做的成品时用。**不要**用它做：纯知识问答、产品宣传片、随便配张图。

## 四段产线

```
app.json ──tk screens──▶ 界面图(1053×2279) ──┬──tk guide──▶ 长图(1080 宽)
                                              ├──tk video──▶ 视频(720×1280)
                                              └──tk site ──▶ 静态站 ──tk deploy──▶ 线上
```

一条命令跑完：`python3 tk.py all app.json`

## app.json 结构

```jsonc
{
  "slug": "rocket",                       // 输出目录名
  "app": "Shadowrocket",
  "hero": {
    "kicker": "iOS 实操教程 · 图文 + 视频",
    "title_lines": ["Shadowrocket", "小火箭"],   // 多行标题
    "sub_lines": ["付费买断 · 订阅导入", "13 步走完"],
    "chips": ["13 步", "约 6 分钟", "US$2.99"]
  },
  "prepare": [{"t":"能付款的外区 ID","d":"港区 HK$22"}],   // 00 节，2–3 条
  "screens": { "s1": {屏幕定义}, ... },
  "steps": [{
    "n":"01","screen":"s1","title":"换成外区 ID，把它装下来","tag":"下载","cap":"App Store 搜索结果",
    "lead":"一句话说清这一步为什么必须做",
    "points":["每条一个动作，用 <b> 标关键词","3–4 条"],
    "warn":"可选，放最坑的地方，只在真正必要的时候写",
    "tip":"视频画面底部的一句话，≤30 字，用 <b>/<i> 强调",
    "voice":"口播稿，40–80 字，口语，不要念标点"
  }],
  "reminders": [{"t":"三条以内","d":"每条 20 字说明"}],
  "faq": [{"q":"真实会被问到的","a":"给排查顺序，①②③"}],
  "footer": "合规声明：界面为示意复刻、开发者与价格"
}
```

### 屏幕 DSL

```jsonc
{
  "nav": {"title":"Shadowrocket","left":"gear|back|scan|plus","right":"plus|{\"text\":\"完成\"}"},
  "tab": 0,                       // 0–3 高亮第几个；null 则不出 tabbar
  "body": [
    {"card":[ 行... ]},
    {"ghead":"高级"},
    {"note":"灰色说明，支持 <b>"},
    {"empty":{"t":"暂无节点","s":"点右上角 + 添加"}},
    {"tools":true},               // 右侧 图钉/刷新/更多
    {"html":"<div class='任意'>…</div>"}   // 逃生舱：整屏自定义
  ],
  "alert": {"title":"“X” 想添加 VPN 配置","msg":"…","ok":"允许","cancel":"不允许"}
}
```

行的四种写法：

```jsonc
{"icon":"rocket","label":"未连接","toggle":false}          // 带开关
{"label":"全局路由","value":"配置","chev":true}             // 值 + 箭头
{"label":"延迟测试方法","value":"PING","hl":true}           // 红框高亮
{"icon":"cloud","label":"地址","hint":"必填"}               // 标题+灰字提示
{"node":{"flag":"hk","name":"香港 01","proto":"VLESS / TCP","ms":"61 ms","sel":true}}
{"sub":{"name":"我的订阅","time":"2026-12-25 09:41","open":true}}
{"pick":{"label":"CONNECT","on":true}}                      // 选择列表一行
```

图标名：`scan plus rocket compass timer pin reload more home folder wave gear globe chev chevdown clock cloud check star speed mail key phone`
国旗：`hk uk jp sg us kr de`

**不够用就写 `html` 逃生舱**，别硬凑组件。App Store 页、扫码页这类特殊整屏，直接用 HTML 片段。

## 质量标准（比工具更重要）

1. **步骤 10–14 步**，每步只解决一个动作；标题写「做什么」，不写「关于…」。
2. **必须挖出这个 App 特有的坑**，没有坑就没有价值。例：Shadowsocket 延迟测试默认 PING 会全超时；Karing 新手模式藏了 TUN；Clash 系「优先代理下载」会被服务商判异常。
3. **要点 3–4 条**，每条以动词开头，关键词用 `<b>`。
4. **口播稿别复述画面**，画面写「点哪」，口播说「为什么」。
5. **价格、版本、开发者必须现查**，不许凭记忆写。查完在 footer 标注。
6. **合规**：界面自己画、不搬第三方截图；不写节点/机场；标明「本页不提供任何节点或订阅」。

## 三条硬约束

- **界面 = 代码，不是截图**。要改文案改 JSON，不要 PS。
- **TTS 需要 `PYTHONPATH`** 指向 `~/.config/tourwright-tts`（里面 patch 了证书），tk.py 已自动处理；手工调 edge-tts 时要自己加。
- **部署 token 只走环境变量** `CLOUDFLARE_API_TOKEN` / `CLOUDFLARE_ACCOUNT_ID`，永不写进仓库。

## 命令

```bash
tk doctor                                  # 先自检，缺什么补什么
tk init mytut && vi mytut/app.json         # 起一份
tk all mytut/app.json                      # 出全套
tk deploy out/mytut/site --project my-proj # 上线（项目不存在会自动建）
```

## 排错

| 现象 | 原因 |
|---|---|
| 图里中文变方框 | 缺中文字体，装 `fonts-noto-cjk` |
| 截图只有 330 宽 | `.screen` 被 flex 压扁，检查 `flex:none` |
| `strict mode violation` | 同一 HTML 里重复 `id` |
| TTS 报 SSL | 没加 `PYTHONPATH=~/.config/tourwright-tts` |
| 部署报项目不存在 | 用 `tk deploy`，它会自动创建 |

## 多端主题（iOS / Android / Windows / Web）

`app.json` 里加 `"theme": "android"` 即可切换皮肤，其余字段完全不变：

| theme | 画布 | 皮肤文件 | 说明 |
|---|---|---|---|
| ios（默认） | 390×844 | templates/ui.css | 蓝渐变导航、iOS 开关、四 tab |
| android | 412×915 | templates/ui-android.css | Material 3：状态栏时间在左、App Bar、圆角 16 卡片、M3 开关、pill 导航 |
| win | 1280×800 | templates/ui-win.css | Windows 桌面：标题栏（− □ ×）+ 92px 左侧功能栏 + 双列卡片；视频自动转 1280×720 横版 |
| web | 1440×900 | templates/ui-web.css | 浏览器窗口：标签栏 + 前进后退刷新 + 地址栏 + 头像；视频 1280×800「上图下字幕条」横版；长图图宽 1000、站点容器 1120px |

图片、长图宽度、视频尺寸由 `THEMES` 自动换算，长图/视频/站点代码无需改。

### Windows（win）额外字段

```json
{ "theme": "win",
  "screens": { "s1": {
    "tab": { "active": 0, "items": [["home","首页"],["rocket","代理"],["folder","订阅"],["gear","设置"]] },
    "body": [ { "card": [ {"label":"系统代理","icon":"globe","toggle":true} ], "span": 2 } ]
  } }
}
```

- `tab` 传对象即可自定义侧栏（最多 8 项），`active` 是高亮下标
- `card` 加 `"span": 2` 让这张卡横跨两列（节点列表、设置分组用）
- `ghead` 后面的第一张 card 会自动跨列
- 首页那种「四张卡片并排」的布局用 `html` 逃生舱手写，`position:fixed` 的遮罩+弹窗也用 html
- 输出差异：长图图宽 940、视频 1280×720、站点视频 16:9 —— 全部自动，命令不变

可用图标：`scan plus rocket compass timer pin reload more home folder wave gear globe chev chevdown clock cloud check star speed mail key phone shield`

## 内置示例（可直接跑，也是写法参考）

| 文件 | 平台 | 内容 |
|---|---|---|
| `examples/demo/app.json` | ios | AnyNote 同步设置，5 步，回归用 |
| `examples/android/app.json` | android | Clash Meta for Android 导入订阅，8 步（含 html 逃生舱画主界面、alert 做 VPN 弹窗） |
| `examples/desktop/app.json` | win | Clash Verge Rev 导入订阅，7 步（含侧栏自定义、card span、html 画首页四卡） |
| `examples/web/app.json` | web | Gmail 注册，8 步（含浏览器 chrome 自动生成、`.gpage.top` 顶部对齐表单页、html 画登录页与表单） |

### Web（web）写法要点

`nav` 只填 `title`（标签名）与 `url`（地址栏域名），浏览器 chrome 由 `nav_bar()` 自动渲染，不要自己画：

```json
{ "theme": "web",
  "screens": { "s1": { "nav": { "title": "Gmail", "url": "mail.google.com" },
    "body": [ { "html": "<div class='gpage'><div class='gcard'>…</div></div>" } ] } } }
```

- 网页没有 statusbar，`nav` 内部固定占 84px（标签栏 40 + 地址栏 44），`.body` 自动从 84px 起
- `.gpage` 居中（登录页那种单卡片），`.gpage.top` 顶部对齐 54px（Google 账号表单那种）
- 表单件：`.gcard` 容器、`.gtitle/.gsub` 标题、`.gfield`（内含 `.lbl` 浮动标签 + `.val` + `.ph` 占位 + `.tail` 后缀/箭头）、`.gbtn` 主按钮、`.glink` 文字链、`.gfoot` 底部左右按钮、`.gbar`+`i` 进度条、`.gpick` 选项卡、`.gsug` 建议行、`.gterms` 条款框、`.gchk`+`.gbox` 勾选
- 焦点框用 `.gfield.focus`（蓝边 + 蓝标签）
- 全部内容用 `html` 逃生舱写，因为网页布局差异大，走 DSL 卡片反而更慢

安卓/桌面这类「主界面不是标准列表」的 App，主界面用 `{"html": "..."}` 手写内联样式，列表页仍走 DSL。`alert` 必须放在 screen 顶层，不要塞进 `body` 数组（会被忽略）。
