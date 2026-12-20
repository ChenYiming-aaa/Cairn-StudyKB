# HANDOFF · 进度台账

> **作用域**：只读「当前状态」+ 最后 2 条 + `00-总纲.md` + 当前里程碑文档。**不要读** `archive/*`。
> **冲突时**：本文件的"遗留问题"若与当前里程碑文档矛盾，以本文件为准（它更接近事实），并回头修里程碑文档。
> **用途**：这是唯一能真正扛住上下文压缩的东西。文档会过时，代码会变，"我上次做到哪、卡在哪、下一步做什么"只在这里。
> **规则**：
> 1. **只追加，不修改历史条目**（写错了就在新条目里更正）
> 2. 每次会话结束前必须写一条，哪怕只做了很小的事
> 3. 新会话**只读「当前状态」+ 最后 2 条**，不要从头读
> 4. "遗留问题"必须写成可执行的一句话，不要写"还需优化"
> 5. **归档**：某里程碑**已验收、且不再是下一里程碑的直接前置**时，把它的条目**原样**移入
>    `docs/dev/archive/HANDOFF-<日期区间>.md`（一个字都不改），本文件只留索引；当前里程碑的直接前置
>    （如 M5 之于 M4）先留着，等下一个里程碑验收时再移
>
> **路径变更（2026-11-08）**：本文档与 `contracts/` `milestones/` `00-总纲.md` `会话提示词手册.md`
> 一起从 `docs/` 迁到 `docs/dev/`，`docs/` 顶层只留给用户看的 `images/` 和 `README` 素材。
> 下面**历史条目里写的 `docs/xxx` 路径一律读作 `docs/dev/xxx`**（历史条目按规矩不改）。

---

## 当前状态（2026-12-20 · 每次会话结束更新这一段）

| 项 | 值 |
|---|---|
| 阶段 | **v0.6 界面与账号线**：v0.6.2 已发布（体验走查定向修正：笔记引用定位高亮、返回问答保留回答与来源、搜索/筛选/批量整理反馈、验证码限流倒计时、手机触控与四页签铺满；README 改写成用户向并换 v0.6.1 实拍截图）。v0.6.1 已发布（设置窗口改版：左栏 224 分组导航 + 四页签纸感卡片；「下载」更名「组件」；更新弹窗 460 宽单列 + 检查中 / 发现新版本 / 下载中 / 就绪 / 失败全态实拍；`Ctrl+,` 开设置；手机整屏 + 胶囊页签）。v0.6.0 已发布（64px 左侧导航轨、图标 v3、详情概览抽屉 / 手机贴底抽屉、复习专注舞台、手机端精简、可选账号与阅读记录跨设备）。旧原语 `ui/Button.vue` / `Dialog.vue` / `Tabs.vue` / `Skeleton.vue` 仍零引用、文件仍在 |
| 功能基线 | M11 已完成（v0.3 三层：识别 / 试卷 / 原件呈现）。里程碑台账在 `执行计划-v0.3-M9-M11.md` §9，各里程碑细节在 `milestones/` |
| 版本 | **0.6.2**（**五处**一致：`pyproject` / `app/version.py` / 两个 `package.json` / README 徽标；`tools/bump_version.py --check`） |
| 发布 | 最新 Release **`v0.6.2`**（2026-12-20，`Cairn-0.6.2-setup.exe` 186,796,959 B，sha256 `734f916b…`，tag 指 `02dd13d`，含 from-0.6.1 / from-0.6.0 两个更新包 24,990,830 / 24,992,731 B，`/releases/latest` 指向它）。历史：v0.6.1 / v0.6.0 / v0.5.10 / v0.5.9 / v0.5.8 / v0.5.7 / v0.5.6 / v0.5.5 / v0.5.4 / v0.5.3 / v0.5.2 / v0.5.1 / v0.5.0 / v0.4.0 / v0.3.x / v0.2.x |
| 最近验收 | 2026-12-20（v0.6.2 发版前）：eslint 干净 · build 通过（dist 无 `cairn-demo`）· `pytest -q` 58 passed · `verify_m7` 104/104 · `doc_check --strict` 6 项通过 · `check_motion_tokens` 全过 · `bump_version --check` 五处 0.6.2 · 包内冒烟 `/api/version` = 0.6.2 / `02dd13d`（js `application/javascript`、css `text/css`、mjs `text/javascript`、`cairn-demo` 0 处）· 两份补丁实测装完成 0.6.2 / `02dd13d`（1724 文件，缺 0 / 多 0 / 仅 `Cairn.exe` 不同）· Release 6 附件与 sha256 一致 |
| 下一件事 | 看用户对 v0.6.2 的反馈；待定项：更新弹窗手机档与深色逐张截图、再次打开设置是否保留上次页签、验证码真实 SMTP 投递、账号改密 / 删记录 / 清进度 |
| 在线演示 | <https://chenyiming-aaa.github.io/Cairn-StudyKB/> —— `VITE_DEMO=1` 静态演示，`pages.yml` 随 main 自动重建；**仓库必须 Public**（免费账号私有仓库不支持 Pages） |
| 许可证 | MIT（`LICENSE`） |
| 台账 | 本文件只留「当前状态 + 归档索引 + 2026-11-17 起的条目」。M4–M11 在 `archive/HANDOFF-2026-11-07至11-14.md`，M0–M3 在 `archive/HANDOFF-2026-11-05至11-07.md` |

**改代码前必读的四条**（完整版与解除条件在 `00-总纲.md` §2 / §3）：

- **版本只走工具**：`tools/bump_version.py --to X.Y.Z`（**五处**，含 README 徽标），提交前 `--check`；
  只 bump 不打包时 README 要写「源码 vX / 安装包仍是 vY」。
- **体积只有一个算法**：`utils/format.fileSize(bytes, digits)`，十进制 10⁶。别再手写 `/1024`。
- **动效只走 token**（`--dur-*` / `--ease-*`）；`tokens.css` 是**生成物**，往里加东西必须同步改
  `tools/check_contrast.py`，否则下次生成静默抹掉。
- **改界面文案先读** `docs/dev/文案规范.md`，改完跑 `verify_m7`（它按禁止词逐页扫）。

## 归档索引

| 归档文件 | 内容 | 何时可丢 |
|---|---|---|
| [`archive/HANDOFF-2026-11-05至11-07.md`](archive/HANDOFF-2026-11-05至11-07.md) | M0 文档体系 / M1 后端与前端 / M2 采集 / M3 检索问答，共 26 条会话记录（含全部补丁与复核） | 永久保留（git 之外的第二份可读版本） |
| [`archive/HANDOFF-2026-11-07至11-14.md`](archive/HANDOFF-2026-11-07至11-14.md) | M4 出题判分 / M5 打包安装 / M6 主题引导 / M7 布局文案 / M8 体积更新 / M9 采集识别 / M10 试卷导入 / M11 原件呈现 + v0.3.0 发版与体积口径，共 41 条会话记录； 附录留 v0.3.0 收口与 11-09 四条裁决 | 永久保留（同上） |

> 归档口径：某里程碑**已验收、且不再是下一里程碑的直接前置**时，条目原样移入 `archive/`，本文件只留索引。2026-11-26 已把 M4–M11 全部移走（它们都已验收并发布）。

---

## 条目模板（复制下面这段用）

```markdown
## YYYY-MM-DD HH:mm · M{n} · 会话主题

**完成**
- T1.x 具体做了什么（一句话，能对应到任务编号）

**改动文件**
- `backend/app/services/llm.py`（新增）
- `backend/app/routers/knowledge.py`（改）

**验证**
- `scripts/verify_m1.py` → 7/7 PASS
- 手工验证：粘贴 800 字 → 整理成功

**遗留问题**（每条都要能直接开干）
- [ ] 整理 Agent 对超短文本（<100 字）会返回空 summary，需在 prompt 里加最小长度约束
- [ ] 分类树的空态样式还没做

**待裁决冲突**（没有就写"无"）
- `milestones/M3` 说向量表叫 `chunk_emb`，`数据契约` 写的是 `chunk_vec` → 按 §5.1 以契约为准，已改 M3

**下一会话第一件事**
> 打开 `milestones/M1-*.md` 的 T1.11，写 verify 脚本。
```

---

## 2026-11-17 · 功能价值审计的两轮收口（含番茄钟下线）

**做了什么**：按 `docs/dev/功能价值审计-2026-11-17.md` 逐条核对「每个按钮声称的事是否真的发生」，
两轮共落地 9 条收敛 + 1 条下线。

**第一轮**（commit `eb21519`）：入库后自动排队整理（`dispatch.organize_if_pending`，条件 UPDATE 抢占，
`note_edited` / `kind=exam` / 无 Key 都不排）、出题优先读整理笔记（`quizzer.material_for_item`）、
首次答对也进复习队列（`FIRST_CORRECT=2`，删 `not_tracked`）、三处「搜标题」共用 `SearchScopeHint`、
导图降为笔记页内折叠块、任务中心按「收内容 / 整理内容 / 安装组件」聚合、导航「学习」改名「导出」。

**第二轮**：**番茄钟与「学习记录」整块下线**（用户裁决）。删 `Pomodoro.vue` / `SessionLog.vue` /
`useTimer.js` / `routers/session.py` / `repo/sessions.py`，移除顶栏迷你计时器、详情页「学习记录」页签、
`startFocus`、`stats/week` 与六个 session 端点。连带：仪表盘 6 块 → 5 块、今日条 4 格 → 3 格、
「连续学习天数」改按「当天有作答或有内容被整理成 ready」算（否则永远是 0）、
`/api/stats/today` 删 `focus_seconds` / `sessions` / `week_focus_seconds` 三个字段。
`study_session` 表与历史数据保留，只是从此没有写入方。版本升到 **0.3.5**（源码，未打包）。

**验收**：`tools/regress.py --keep-going` **m1–m11 全绿 1144 条 / 8.6 分钟**
（m1 56 · m2 118 · m3 61 · m4 78 · **m5 25**（重写）· m6 83 · **m7 99** · m8 106 · **m9 306** · m10 151 · m11 61），
前端 `vite build` 通过（产物里已无被删组件的引用）。

**顺带修掉的既有缺陷**：`verify_m9.py` 的桩函数少 `timeout` 形参（`json_call` 会透传），
`§kind` 这一组 19 条**从来没跑起来过**。加一个默认形参后 `--only kind` 19/19 —— 断言本身都是对的，
只是没被执行。这类「整组静默不跑」比 FAIL 更危险：报告上只少一行数字，看不出少了 19 条检查。

**踩到的坑**：我在后台跑 `regress` 的同时又起了一个 `verify_m9`，两路同时抢识别组件与端口，
那一轮 m9 报了 173/175 两个 FAIL。**同机不要并发跑两个 m9**（`§layout` 会真起 OCR worker）；
顺序重跑 306/306，与单跑一致。别把这种失败当缺陷去改代码。

**下一会话第一件事**
> 「导出」要不要退出主导航仍是待裁决项（审计 §8.8 / §9.6）：它占第 5 个位置但属低频动作，
> 退出去得给「已生成的离线文件」另找入口，目前只有这个页面。**没动**。

---

## 2026-11-17 · v0.3.5 发版（功能收敛 + 番茄钟下线）

**产物**：`Cairn-0.3.5-setup.exe` **184,458,760 B**（184.5 MB），
sha256 `e9c66a2d5d743ada0a9bfcb131a127dba6466c999f7ba61054b55514e5c95376`，
Release <https://github.com/ChenYiming-aaa/Cairn-StudyKB/releases/tag/v0.3.5>
（`make_latest=true`、`prerelease=false`），附件 `exe` + `.sha256`（88 B）。
tag `v0.3.5` 打在 `3d9e1c4`（**被装的那份源码**），发版文档提交在 tag 之后，**不平移 tag**。

**打包链路**（本机实测耗时）：
1. `backend && .venv/Scripts/pyinstaller --noconfirm --distpath build/dist --workpath build/work cairn-backend.spec`
   —— 96 s，落盘 112 MB；spec 顺带写 `app/_build_info.py`（commit=3d9e1c4、built_at=2026-11-17T21:33:10+08:00）。
2. `frontend && npm run build` —— **必须先重建正式包**：先前验演示站跑的 `VITE_DEMO=1` 会把 demo 数据留在 `dist/`，
   直接打包会让所有用户看到演示库。构建后核对 `dist/index.html` 里没有 `cairn-demo` 标记。
3. `desktop && npx electron-builder --win nsis --publish never --config.directories.output=release-v035`
   —— 103 s；输出到**全新目录**，避开 `release/` 里 `app.asar` 被锁的 EBUSY。
4. `uv lock` → `cairn 0.3.4 → 0.3.5`，与 pyproject 一起提交（否则 lock 与 pyproject 版本对不上）。

**包内冒烟**（不装 NSIS，直接跑 `release-v035/win-unpacked/resources/backend/cairn-backend.exe --port 8799 --data-dir <临时>`）：
`/api/health` ok、`/api/version` 报 `0.3.5` + `3d9e1c4` + `2026-11-17T21:33:10+08:00`、
`/` 200 且**不含 demo 标记**、`/pdf/cmaps/78-H.bcmap` 200、
`/assets/pdf.worker.min-CIqJB0yW.mjs` 200 且 MIME **`text/javascript`**（Windows 不认 `.mjs`，这条最容易漏）、
`/pdf/wasm/openjpeg.wasm` 200 且 `application/wasm`。

**更新器验收**：`tools/e2e_update.py --only real` **4/4 PASS** —— 关于页报 `v0.3.5` + `3d9e1c4` +
`2026-11-17 21:33`，真 `api.github.com` 判「已是最新版本」（说明 `/releases/latest` 已正确指过来）。
`--only install / cancel` 两幕这次没跑（没动 `updater.js`），但**手工真装了一遍**：
`/S` 装到 `%LOCALAPPDATA%\Programs\Cairn`，502 MB，桌面与开始菜单快捷方式、卸载器都正常，验完已卸载。

**两个坑**（下次真装还会遇到）：
- 静默安装**装到 `D:\` 根目录会弹 UAC**，没人点就一直挂着（第一轮挂了 14 分钟，进程 37 MB 不动、目标目录空）；
  装到 `%LOCALAPPDATA%` 就没事。
- **装完 setup 进程不退出**：文件、快捷方式、注册项都已就位，进程仍挂着 50 MB 不动 —— 别等它，确认
  `Cairn.exe` 与 `Uninstall Cairn.exe` 都在就可以 `taskkill`，否则一条 `cmd //c` 会一直不返回。

**别忘了**：演示站与正式包用的是同一份 `frontend/src`，但 `VITE_DEMO` 不同 —— 打包前若刚验过演示站，
先确认 `frontend/dist` 是正式包再进 electron-builder。这次差点踩到，靠构建后 grep 标记挡住。

**下一会话第一件事**
> `/releases/latest` 已指向 v0.3.5，已装 v0.3.3 的用户点「检查更新」就会拿到它（全量包，不支持降级）。
> 演示站随 push 自动重建（`pages.yml`），这轮 `frontend/**` 与 fixtures 都动过，
> push 后 3–4 分钟再跑 `python tools/walk_demo.py --url https://chenyiming-aaa.github.io/Cairn-StudyKB/`。

---

## 2026-11-18 · 发版说明统一（10 个 Release 重写）

**做了什么**：新增 `docs/dev/发版说明规范.md`，并把 **v0.1.0 – v0.3.5 与 `components-v1` 全部按它重写**——
标题统一 `vX.Y.Z · 主线`（≤12 字、一条主线），正文统一 3–7 条编号点（每条 ≤15 字）+ 3–4 行固定短句
（升级 / 数据 / 安装包 / 注意）。10 个 Release 的标题与正文已 PATCH 到线上，附件与 `prerelease` 标记没动，
`/releases/latest` 仍是 v0.3.5。十个正文合计 **15,410 → 1,770 字**（编号点正文共 505 字）。

**没丢东西**：原文（理由、代码清单、验收条数、旧的作用域/读者提示块）整段搬进各自底稿的
`§3.1 旧版正文（2026-11-18 统一前）`，一个字没删。改前的线上正文备份在
`tmp/release-bodies-backup-2026-11-18.json`（内含 release id 与附件清单），要回退按它 PATCH。

**顺手补的**：`release-notes-v0.3.2.md` 与 `release-notes-components-v1.md` 原来**没有底稿**
（只在网页上贴过），这次从备份正文补出来了。

**两个坑**：
- **GitHub 把段内换行折成空格**：固定短句紧挨着写，线上会挤成一整行「升级：… 数据：… 安装包：…」。
  生成时必须**短句之间留空行**（第一版漏了，已重生成并重推）。
- **字数别靠眼睛**：稿子里「试卷识别更准」我标了 7 字实为 6，示范合计标 60 实为 61。
  脚本里加了断言（点数 3–7、主线 ≤12、每点 ≤15），跑一遍就知道哪条超了。

**下一会话第一件事**
> 发版说明按 `发版说明规范.md` 写：底稿三节（标题 / 正文 / 维护者备注），贴 Release 时只取前两节。
> 待裁决仍是「导出」要不要退出主导航。

---

## 2026-11-24 · v0.3.7 发版（状态分色、采集不再弹黑框）

**做了什么**：两件用户报的界面问题 + 一个长期在红的验收组。

**状态徽标四色**：`.badge-ready` 从与 `.badge-pending` 共用的中性变量改为 `success-soft`
淡绿底 + `success-ink` 绿字（`frontend/src/styles/app.css`）。2026-11-22 为避免「一排饱和绿胶囊
压标题」把已整理也压成中性，代价是与「待整理」视觉完全一样 —— 用户扫列表分不出哪些没弄完。
恢复绿色但用淡底，区分状态又不压标题。四态各一色：灰 / 琥珀+脉冲 / 淡绿 / 红。
`verify_m7` 的对比度断言 `badge-ready 4.82:1`、`badge-pending 6.17:1` 过 AA；README 补了四色说明。

**采集视频闪 cmd 框**：根因是后端在安装包里是**无控制台的 windowed exe**，Windows 下
spawn 控制台程序（ffmpeg）会为子进程新建窗口。运行时三处子进程里只有 `component_proc`
加了 `CREATE_NO_WINDOW`；`env_probe._version()`（每次启动/进设置就跑，所以表现为「一进来就弹」）
与 `transcriber._extract_audio()`（真转录时跑）都漏了。新增 `backend/app/subproc.py`
收拢这个常量，三处统一引用。

**verify_m6 第 8 组的长期崩溃**：它手写的 v2 老库桩 `knowledge_item` 缺 `content_hash` 列，
而 v6 迁移要 `UPDATE` 这一列 → 该组必崩，连带第 9 组（严格模式 + `/api/env/check`）永远跑不到。
`git log -S content_hash -- verify_m6.py` 零命中，说明从来没通过过。给桩补列（含 `legacy-hash`
值）+ 两条断言（唯一索引建成、唯一行哈希没被改写成 `hash:id`），85/85。

**验收**：`regress` m1 56 / m2 118 / m3 61 / m4 78 / m5 25 / m6 85 / m7 99 / m8 106 /
m9 306 / m10 151 / m11 61 全绿（共 1146）。m9 首轮 173/175 是已知的假 FAIL（PDFium
后台线程偶发 access violation，顺序重跑 306/306），不是缺陷。

**发版**：源码提交 `b2898ae`、tag `v0.3.7`（附注 tag，指向它）；安装包
`Cairn-0.3.7-setup.exe` **184,465,211 B**（184.5 MB），sha256
`9a85ca48d4d23685afaab91d47108a1eb2d70f68a1b46830445849e9e74123cc`，
`/releases/latest` 已指向 v0.3.7。包内冒烟：`/api/version` 回 `0.3.7 / b2898ae`、
`/pdf/cmaps/*` 200、`assets/*.mjs` 为 `text/javascript`、`/api/health` ok。

**坑**：从 `component_proc.py` 移除局部常量时顺手删了 `import os`，但文件别处还用
`os.environ` → `verify_m8` protocol 组 NameError、76/77。**删 import 前先搜一遍文件里
还有没有第二处使用。**

**顺手校准**：`运行与打包.md` 的验收条数表长期滞后，按本轮实跑改成
m1 56 / m4 78 / m5 25（原写 57，番茄钟下线时删了一批）/ m6 85。

**下一会话第一件事**
> HANDOFF「当前状态」段的版本行还停在 0.3.5（v0.3.6 发版时没更新，这轮也没改）；
> 待裁决仍是「导出」要不要退出主导航。

## 2026-11-26 · 全量复核与优化方案（批 1 已落地：试卷重做 + 文档闸门复位）

**起因**：`Cairn-项目分析-2026-11-26.md` 的逐条复核（`docs/dev/复核-项目分析-2026-11-26.md`：30 条断言
24 条复现、5 处修正），随后做第二轮全量体检，产出 `docs/dev/优化方案-v0.4.md`（P0 五项 / P1 四项 /
P2 七项，分 7 批，每批独立可交付）。

**批 1 做了什么**

1. **试卷「再做一遍」真的重开卷**（`frontend/src/views/Practice.vue` 的 `onRestart`）：原来无条件
   `backToIdle()`，25 题交卷后点它只会退回「还没开始」，看起来像卷子没了。现在 `paperRun` 为真时
   再 `await startPaper()` 重新取题。实测（真实库副本 + Chrome 全流程）：25 题答完、交卷 5/25 →
   点「再做一遍」→ **第 1 / 25 题**，console 无错误。生成的题组仍回配置（题是现出的，要重选题型与题数）。
2. **文档闸门复位**：`tools/doc_check.py --strict` 从 **10 FAIL + 1 WARN** 回到 **0 FAIL / 0 WARN（退出码 0）**。
   - 4 份审计文档补作用域块（`交互断裂清单-v0.4`、`功能价值审计`、`动效审计`、`视觉与动效一致性审计`）；
   - 3 个真实端点补进 `接口契约.md`（`GET`/`POST knowledge/{id}/ocr`、`GET review/pending`、`GET tasks`），
     契约登记端点 66 → **69**；
   - 3 处「不是端点形状」的写法改成可核对的形状（`\d+` / `${id}` / `tasks/*`），**闸门规则一行没改** ——
     以后写模板路径用 `{id}` 或去掉 `/api` 前缀，否则会被判成未登记端点；
   - WARN：`会话提示词手册` 里程碑速查表里的 M1 改成「已完结，文档留在 `milestones/`」，不再被当作现状；
   - `交互断裂清单` 13 条施工单各加一行「状态：已完成」（正文 checkbox 保留施工时原样，阅读入口写进
     作用域块），§9 / §10 的完成记录不动。
3. **回归**：`verify_m10` 151/151（2.5 s）、`verify_m11` 61/61（12 s）、`eslint` 干净、
   `vite build` 5.0 s（主包 412.45 kB / gzip 147.09、pdf 分块 501.34 kB 懒加载）。

**下一会话第一件事**
> 批 2（启动时 `VACUUM INTO` 自动备份 + 设置页「立即备份」，保留 7 份）尚未开工；
> 批 3（已有题池，`做已有题（N）`）要改同一个 `Practice.vue`，按 `优化方案-v0.4.md` §7 的顺序别并成一次提交。

## 2026-11-26 晚 · 批 2：数据备份（三条判据先落、再实现）

**判据先落**：`backend/scripts/verify_backup.py`（33 条，离线，约 6 秒）。三组：
- `§flow` 当天不重复 + 备份真的可用（标准 sqlite3 能打开、`knowledge_item` 行数与源库相同、
  `integrity_check` 为 ok）；
- `§keep` 只留 7 份，删的是最旧的那些，且**只认 `data-YYYYMMDD.db`**（`readme.txt`、`data-notadate.db`
  一个都没动）；
- `§failure` 备份失败不阻塞启动：`run()` 如实抛错 → 启动钩子不抛 → 真起一个服务（坏的数据目录）
  `/api/health` 200、`/api/settings/backup` 200 且 `last` 为空。

**判据逼出来的两处认知修正**（不写下来下次还会踩）：
1. **`already_today` 的优先级高于 `recent`**：同一天里 `recent` 分支**不可达**，原方案把两者写成并列条件。
   要验 `recent` 必须造「跨天 + mtime 23 小时前」；我第一次直接断言「第二次调是 recent」，
   实际返回 `already_today` —— 判据错，不是实现错。
2. **Windows 上 `integrity_check` 那条内联连接没关会导致 WinError 32**：验完文件还被占用，后面 rename
   就失败。凡是「开库 → 验 → 改名」的脚本，连接必须 try/finally close。

**实现**：`services/backup.py`（`VACUUM INTO` 快照 / `KEEP=7` / `INTERVAL_HOURS=24` / 只删自己命名的文件 /
失败删掉半份不留残骸）、lifespan 里 `db_backup.maybe_start()`（daemon 线程，内部吞异常只记 warning）、
`GET`/`POST /api/settings/backup`、关于页新增「备份」块（上次备份 / 备份位置 / 立即备份）。
关于页原来那句「备份就是复制这个文件夹」删了 —— 已经有按钮再说这句会自相矛盾。

**实测**：`verify_backup` 33/33；真库副本 + Chrome 走查：「上次备份 11-26 22:22 · 4.1 MB」→ 点「立即备份」→
「今天已经备过了，一天只留一份」（目录仍 1 份）→ 删掉 `backup/` 再点 →「已备份（4.1 MB）」，
console 无错误。真实 4.6 MB 库 VACUUM 后 4.1 MB。
**回归**：`verify_m7` **99/99**（含「设置·关于 没有禁止词」）、`verify_m10` 151/151、`verify_m11` 61/61、
`doc_check --strict` 0 FAIL / 0 WARN、eslint 干净、build 4.8 s。

**下一会话第一件事**
> 批 3（已有题池：`GET knowledge/{id}/questions` + 练习页「做已有题（N）」）—— 要改同一个 `Practice.vue`，
> 与批 1 分开提交。另：批 5 做 CI 时把 `verify_backup.py` 一起挂上（6 秒、离线，比 m4/m10 还便宜）。

## 2026-11-26 深夜 · 批 3：已有题池（做已有题）

**判据先落**：`backend/scripts/verify_pool.py`（23 条，离线，约 2 秒，不调模型）。四组：
- `§count` 没有题回空 / 出 5 题回 5 / 再出 5 题回 10，且**老题 id 一个都没变**（要的是重做同一批，不是换一批）；
- `§order` 导入题在前按题号数值序（1, 2, 10）、模型题在后按入库顺序；
  `origin='imported'` 但题号被摘掉的残留题**不出现**；
- `§shape` payload 是 dict、question/options/answer/explanation 都在、选项已剥自带 `A.` 前缀；
- `§edge` 不存在的 id → 404 `ITEM_NOT_FOUND`；同一份试卷上按卷练 3 道 / 题池 4 道（口径差异是设计）。

**方案没写、实现时补上的一条**：`origin='imported' AND number IS NULL` 必须排除。那是
`exam/commit._drop_unused` 在「用户删了这道题、可它还有作答记录」时摘掉题号的残留，
题池不筛它等于「删了又冒出来」。只筛 `number IS NOT NULL` 又会把模型出的题（题号本来就空）全滤掉，
所以判据写成 `origin <> 'imported' OR number IS NOT NULL`。

**实现**：`repo/questions.list_for_item()`（排序 + 上面那条筛选）/ `GET /api/knowledge/{id}/questions`
（没题回 `total: 0` 而不是 404 —— 否则练习页每次选中一条没出过题的内容都要处理一次异常）/
练习页 `watch(itemId)` 取计数（`poolSeq` 丢弃过期回包，避免快点材料时慢回包盖掉后选的）、
`startPool()`、`poolRun` 与 `paperRun` 分开（题号只有试卷有）。

**一处与方案原文不同**：方案写「点下去 `paperRun = false`」，照做之后交卷页的按钮会变成
「回配置再出一组」——那句话会让人以为要重新花钱出题。改成 `poolRun` 单独记，
`onRestart` 里 `paperRun → startPaper` / `poolRun → startPool`，两种都是「再做一遍」。

**实测**（`verify_pool` 23/23；真库副本 + Chrome）：选「用图书管理系统讲透真实工程架构」（库里 10 题）→
按钮 `做已有题（10）` → 开卷 `第 1 / 10 题`、首题题干与接口一致 → 答完交卷 → 点「再做一遍」→
**回到 `第 1 / 10 题`**；选试卷 → 没有这颗按钮、`按卷练` 仍在（1 颗）。console 无错误。
**回归**：`verify_m10 --only paper` 8/8、`verify_m11` 61/61、`verify_m7` 99/99、
`doc_check --strict` 0 FAIL / 0 WARN（登记端点 69 → 71）、eslint 干净、build 4.0 s（主包 415.36 kB / gzip 148.03）。

**批 3 收尾补修（同日）**：配置栏拖到最窄 240px 时，`出题：<长标题>` 那颗主按钮的
`white-space: nowrap` 会把文字顶出按钮边框、硬切成半个字，既没有省略号也没有 title。
修法：`.cfg-foot` 里三颗按钮的文字统一包进 `.btn-label`（`flex:1 1 auto` + `min-width:0` +
`overflow:hidden` + `text-overflow:ellipsis`），按钮各自带完整文案的 `title`。
判据（真实库副本 + Chrome，`--w-config` 240/300/400 三档）：label 的
`scrollWidth > clientWidth` 只允许出现在窄栏且必须有非空 title；label 左右边界必须落在按钮内容区内；
400px 宽栏不许截断。三档全 OK，console 无错误。

**下一会话第一件事**
> 批 4（`AGENTS.md` 上工手册 + §4.3 版本与台账单一事实源）。另：批 5 做 CI 时把
> `verify_pool.py`（2 秒）与 `verify_backup.py`（6 秒）一起挂上，比 m4/m10 还便宜。

## 2026-11-26 夜 · 批 4：AGENTS 上工手册 + 版本/台账单一事实源

**A. `AGENTS.md` 追加「上工手册」**（AOCI 段**一字未动**，接在 `<!-- aoci:end -->` 之后）
- 五条命令：起后端 / 起前端 / `tools/regress.py` / `doc_check.py --strict` / `npm run lint && build`，
  另列四条秒级离线验收（`verify_pool` 23 · `verify_backup` 33 · `verify_m4` 78 · `verify_m10` 151）；
- 目录地图 8 行（`routers` 18 个 / `services` 按能力 / `db` 无 ORM / `views` 10 页 / `components` 16 + 5 组 /
  `styles` 的 `tokens.css` 是生成物 / `backend/scripts` 按里程碑 / `docs/dev` 各文件）；
- 九条红线各一行，注明完整版与解除条件在 `00-总纲.md` §2、第 3–6 条另见 ADR-020；
- 动代码前四条：总纲 §2/§3、ADR、契约（改端点/改表）、`文案规范.md`（改界面），外加「改版本只走工具」。

**B. 版本单一事实源：`tools/bump_version.py` 加第五处（README 徽标）**
- 之前它只核 pyproject / `app/version.py` / 两个 `package.json`，徽标停在 **0.3.4** 而代码 **0.3.7**，
  `--check` 一路绿 —— 这次纳入后立刻报红，再用 `--to 0.3.7` 统一。
- 徽标正则必须**非贪婪吃到 `-green.svg`**：写成 `\d+\.\d+\.\d+` 的话预发布版 `0.3.0-alpha.1`
  只会抓到 `0.3.0`，每跑一次 `--to` 就把 `-alpha.1` 漏在外面。README 正文里的「当前版本（v0.3.7）」
  是历史叙述，不归工具管（只动 `badge/version-X.Y.Z-green.svg` 一处）。
- **`verify_m8` §5.2 的断言原来等于没验**：`all(line.split()[-1] not in ("", "(未读到)") for line in tail)`
  遍历的是整段输出，README 那一行整个消失也照样过 → 改成**列名单**（五个文件逐个断言行存在且读到了）。
  106 → 110 条。

**C. HANDOFF 归档 + 当前状态重写**
- 原文 **2904 行**，其中 M4–M11 共 **41 条**会话记录（178–2657 行）整段原样移入
  `archive/HANDOFF-2026-11-07至11-14.md`；搬完用 sha256 校验「归档正文 == 原文件切片」、
  「新文件尾部 == 原文件尾部」，一个字都没改。现在 **330 行**。
- 「当前状态」原来 118 行、日期停在 **11-13**，表格里塞着 M9/M10/M11 的完整实现细节与 v0.3.0 收口，
  第一屏看不到「现在是什么版本、下一步做什么」。重写为 9 行现状表（阶段 / 功能基线 / 版本 / 发布 /
  最近验收 / 下一件事 / 演示站 / 许可证 / 台账）+ 四条硬约定；那两段历史（v0.3.0 收口、体积口径来龙去脉、
  v0.3.1 打包、M9 收口、11-09 四条裁决）**原样**移进归档文件的「附录 · 当期状态快照」。
- 顺手纠正两处过期事实：**最新 Release 是 `v0.3.7`**（GitHub API 核实，`Cairn-0.3.7-setup.exe`
  184,465,211 B，`/releases/latest` 指向它），原表写的 v0.3.5 已落后两个版本；标签行补 `v0.3.7`。

**D. `docs/dev/运行与打包.md` 加「发版后要更新的几处」**
- 版本号一个入口（五处）、README 正文三句、HANDOFF 当前状态三行、Release 底稿、GitHub Release、
  打标签指「被装的那份源码」，各配一句「怎么确认」；并写明「只 bump 不打包时两处都要写源码 vX / 安装包 vY」。

**验收**
- `bump_version --check`：徽标改回 0.3.4 → **exit 1**；恢复 0.3.7 → exit 0（五处一致）。
- `verify_m8` **110/110**、`doc_check --strict` **0 FAIL / 0 WARN**（47 份文档，归档文件不计入）。
- 新会话只读 `AGENTS.md` 即可：起服务、跑回归、知道改文案要读 `文案规范.md`、知道版本只能走工具。

**下一会话第一件事**
> 批 5 CI（`.github/workflows/` 三个 job）。注意 `npm run e2e` 写死了 `D:\Anaconda3\python.exe`
> （`frontend/package.json`），上 CI 前先改成 `python`，否则在 runner 上必然找不到。

---

## 2026-11-27 · 批 5 CI + 填掉批 1–4 留下的两个坑

**A. CI：`.github/workflows/ci.yml`，三个 job（PR #1，run `45933146553` 全绿）**
- `front` 16–19 s：`npm ci` → lint → build → 挡「演示数据进了 dist」。
  闸门的判据不是空话：`VITE_DEMO=1` 构建产物里确实有 `cairn-demo` 标记（在 `assets/index-*.js`），
  正式构建里没有 —— 两头都验过。
- `docs` 5–7 s：`doc_check --strict` + `bump_version --check`，纯标准库。
- `backend` 17–24 s：`uv sync --frozen` 跳过 17 个包（torch / triton / `nvidia-*`），
  再跑 `verify_pool` 23 + `verify_backup` 33 + `verify_m4` 78 + `verify_m10` 148（CI 上少 3 条，
  真样本 `samples/` 按 `.gitignore` 不入库、走 SKIP）。
- 方案 §8 那句「CI 冷装耗时未实测」现在有数了：**首次 20–24 s、命中 `setup-uv` 缓存 17 s**。
  torch 在 linux 上约 4 GB，跳过它才是这个数量级的前提；不跳过的话磁盘和时间都吃不消。
- 坑：**CI 里不能 `uv run`** —— 它会先按锁文件 sync 一遍，把跳过的包又装回来。job 里直接调 `.venv/bin/python`。

**B. 坑一：`npm run e2e` 写死 `D:\Anaconda3\python.exe`**
- 换成 `node e2e/run.mjs`：按 `CAIRN_PYTHON` → `backend/.venv` → `python3` / `python` / `py -3` 依次探测，
  **每个候选真起一次浏览器**才认（包在、浏览器版本对不上时 import 成功、launch 才报错，只验 import 等于没验）。
- Windows 下探测不能走 `python -c`：带换行与引号的 `-c` 会被重新切词（实测 `py -3` 报一串乱码），
  改走 stdin（`python -`）。
- 顺带给仓库 venv 装了 chromium（`PLAYWRIGHT_DOWNLOAD_HOST=https://cdn.npmmirror.com/binaries/playwright`；
  直连 `cdn.playwright.dev` 实测 10 分钟停在 0%），本机不再依赖 Anaconda。

**C. 坑二：`tools/regress.py` 只扫 `verify_m*.py`**
- 批 2 / 批 3 新建的 `verify_pool` / `verify_backup` 从来没被「一条命令回归」带上过。
- `discover()` 改为扫全部 `verify_*.py`：里程碑按编号排、`EXTRA` 里的排最后；
  `--only` 同时认 `10` / `m10` / `pool`；`--from` / `--to` 仍只管里程碑（补某一段时不顺带跑补丁套件）。

**D. CI 第一次红就抓到一个真缺陷：`verify_m4` 依赖本机根目录 `.env`**
- 出题接口先判「有没有 Key」，没 Key 直接 400 不抛流 → 事件流是空的 → `events[-1]` IndexError，
  报错离根因很远。本机有真 Key 时永远看不出这件事。
- 修法照 `verify_m10`：往临时数据目录写一份假 Key（模型调用本来就全被打桩）。
- 但假 Key 又让 `organize_if_pending` 多了「有 Key」这一条件 → 建条目时排一条真去调模型的整理任务，
  401 重试三轮、脚本收尾删目录后它还在写 → `llm_call_log 写入失败：OperationalError`。
  断言照样绿、绿里全是噪音 —— 用本来就存在的 `CAIRN_NO_AUTO_ORGANIZE=1`（`verify_m1` 早就在用）关掉。
- 复现方式：`CAIRN_ENV_STRICT=1` 模拟「没有根 `.env`」，本机 78/78。

**E. 红/绿双向验证（方案 §4.1 的验收判据）**
- 故意改坏 `Practice.vue` 一个字符 → `front` 红（lint 拦住）；把 `review.next_interval` 的 ×2 改成 ×3
  → `backend` 红在 `失败：连续答对间隔 1→2→4→7`（77/78）；`docs` 仍绿。回滚后全绿。

**下一会话第一件事**
> 批 6：最小单测（`pytest` ≥30 条）+ 提示词输出 schema。三类边界见 `优化方案-v0.4.md` §4.2。

---

## 2026-11-27 · 批 6 上半（模型输出 schema + pytest）与 v0.3.8 发版

**A. 模型输出 schema（提交 `936a6cf`）**
- 新增 `backend/app/services/schemas.py`：`OrganizeResult` / `QuizItem` / `ExamFix` + 三个 `from_raw()`，
  把三个调用点的手写容错收进模型。动机是「静默 stringify」：原来 `str({"a": 1})` 会变成一个标题、
  `str({"B": true})` 会变成一个答案 —— 不报错、也没痕迹。`text()` 现在对 dict / list / bool 一律返回空。
- 失败口径**沿用各自原有路径**：organizer 的 `ValidationError` → `LLM_BAD_RESPONSE`（走「重试一次再落 failed」）；
  quizzer 计 `bad_shape` 跳过该题；exam 只丢模型给的那个字段。
- 两处刻意的宽松：`ExamFix.type` 用宽松 `str`（做成 `Literal` 会让「type 写成中文」时整次补字段作废，
  连累本来能用的答案）；分类**不设长度上限**（先写了 12 字截断，撤掉 —— 15 字的课程全名是正经分类）。
- `backend/tests/` 38 条；`conftest.py` 钉 `CAIRN_ENV_STRICT=1` + 临时数据目录，本机有没有根 `.env` 都不影响。
  `pyproject` 加 `dependency-groups.test` 与 `[tool.uv] default-groups = ["dev", "test"]`，`uv run` 直接能跑。
- CI backend job 挂上 pytest（Linux 上 38 passed / 0.8 s）。

**B. v0.3.8 发版（tag `v0.3.8` → `e9d23dc`）**
- 版本 0.3.7 → 0.3.8：`bump_version.py --to 0.3.8`（五处）+ `uv lock` 只重写 `uv.lock` 的项目版本行。
- **tag 指被装的那份源码**：`e9d23dc`（版本号提交）。包内 `_build_info.COMMIT` = `e9d23dc`，
  与 `/api/version` 实测一致；底稿与 README / 台账的提交放在 tag 之后，**没平移 tag**。
- 发版前验收：`pytest` 38/38 · `verify_m7` 99/99 · `verify_m8` 110/110 · `verify_m10` 151/151 ·
  `doc_check --strict` 0 FAIL / 0 WARN · `bump_version --check` 五处 0.3.8 · eslint 干净 · build 2.9 s。
- 安装包 `Cairn-0.3.8-setup.exe` **184,483,214 B**（184.5 MB），
  sha256 `c0340cae8b16b413b7c3ee2c0bf73bbee42acf6fd8ab0b10c7497e193869ea65`（附件 `.sha256` 已自校验）。
- 包内冒烟：`/api/version` = `0.3.8 / e9d23dc / 2026-11-27T11:46:43+08:00`、`/` 200 `text/html`、
  `/pdf/cmaps/Adobe-GB1-UCS2.bcmap` 200、`assets/pdf.worker.min-*.mjs` = `text/javascript`、`/api/health` ok。
- **无迁移**：`SCHEMA_VERSION` 仍 6（与 v0.3.7 同），固定短句写「可装回上一版」。
- 正文 5 条（试卷重做 / 做已有题 / 每日备份 / 手动备份 / 按钮截断），底稿 `release-notes-v0.3.8.md`。

**C. 两个坑**
- `doc_check` 的**归档隔离**拦了底稿里那句「M4–M11 移进 `archive/`」—— 文档里连提到这个目录名都不行，
  改成「移进归档文件」。这类 FAIL 报的行号是串首次出现的位置，不是真出处。
- 打包输出目录必须换新的（`--config.directories.output=release-v038`）：同一目录重打会撞 `app.asar` 被占用。

**下一会话第一件事**
> 批 6 剩余三组单测：organizer 三种失败返回对应的错误码、`review.next_interval` 边界、`exam.commit` 事务回滚。

---

## 2026-11-27 下午 · 前端 v0.5 外观重做（批次一 + 批次二）

**A. 装进来的东西（只动表现层）**
- 追加层三件：`tokens-v05.css`（三级表面 / 三级阴影 / 字号补到 32px / 图标几何 / 两级焦点环）、
  `ui.css`（原语公共层）、`app-shell-v05.css`（把 `.btn` `.input` `.badge` `.state` 这批旧类名整体升到新外观，
  `.workspace` / `.pane` / 三栏宽度这些**结构**声明不动）。`tokens.css` 一行没改 —— 它仍是
  `check_contrast.py --write` 的产物，新配色走追加层，等生成器补齐字段再合并。
- `frontend/src/ui/` 12 个原语 + `Icon.vue`；38 枚 symbol 贴在 `index.html` 的 `<body>` 首行（`display:none`，不占布局）。
- 覆盖 `App.vue`（导航带图标、连接状态带文字、任务降为图标 + 角标、一屏只有主操作一颗实心按钮）、
  `RailToggle.vue`、`ItemList.vue`、`list/ItemRow.vue`、`ItemDetail.vue`；新增 `components/detail/` 六件
  （页头 / 概览面板 / 指标块 / 原文概览 / 进度环 / 完善度清单）。**props / emits / 路由 / 后端一个没动。**

**B. 为了不弄红既有闸门做的三处妥协（都是旧钩子，不是放宽判据）**
- `Tabs` / `Badge` 根节点保留旧类名（`.tabs` `.tab` `.on` / `.badge`）；`Checkbox` 加 `inputClass`，
  列表行传 `pick`，让 `verify_m7` 的 `.list-body .pick` 仍落在真正的 checkbox 上。
- 页签是货真价实的 ARIA tabs（`role="tab"`），所以 8 处 `get_by_role("button", name="原文"|"整理笔记")`
  改成 `"tab"`（`verify_m7` 6 处、`verify_m11` 3 处……合计 8 处）；页签右端带计数后 `inner_text` 变成
  「摘要与要点\n2」，两处断言取 `splitlines()[0]`；徽标实测对比度改量 `u-badge-*`（旧的 `.badge-*` 类已不存在）。
- `check_motion_tokens` 的 `.btn` 缓动期望从 UA 默认 `ease` 改成 `ease-out`（v0.5 统一减速收尾），
  仍按精确值比，没有放宽成「有缓动就行」。

**C. 验收（本机实跑）**
- `eslint` 干净 · `npm run build` 3.2–3.5 s · `verify_m7` **99/99** · `verify_m11` 61/61 · `pytest` 38/38 ·
  `verify_pool` 23/23 · `verify_backup` 33/33 · `verify_m4` 78/78 · `verify_m10` 151/151 ·
  `check_motion_tokens` 全过 · `check_contrast` 6 套 × 明暗 12 组全达标 · `doc_check --strict` 0 FAIL / 0 WARN。
- README 的 `01-knowledge` / `02-item-detail` / `10-dark-mode` 三张图重拍（干净种子库，不跑工作区那组用例）。

**D. 两件没做、需要决定**
- 列表行的摘要行读 `item.summary`，但列表接口 `_list_shape()` 没给这个字段 → 摘要行目前**不渲染**
  （不报错，只是退化成原样）。要不要把 `summary` 加进列表返回，是后端口径决定（契约 + 返回体积），没擅自改。
- 贡献热力图与掌握度环缺端点（只有 `GET /api/stats/today` 这一张今日快照），照旧等后端。

**下一会话第一件事**
> 决定列表接口要不要带 `summary`（带了列表行才真正有「为什么点这条」的依据）；然后回批 6 剩余三组单测。

---

## 2026-11-27 傍晚 · 学习记录热力图 + 掌握度（上一条 D 里「等后端」的两项）

**A. 先更正上一条的错误判断**
- 上一条写「没有按条目或按天的作答记录」，**这句话是错的**：`quiz_attempt` 一直有
  `created_at` 与 `question_id`，`question` 也有 `item_id`。数据都在，缺的只是聚合端点，
  不存在「硬做只能编数字」。这次没有倒推、没有随机点亮。

**B. 后端两个只读端点（都落在 `db/repo/stats.py`，路由 `routers/stats.py`）**
- `GET /api/stats/heatmap?days=364`（7–366，越界 422）：回**连续日期**含 0 格。
  一格强度 = 当天 `quiz_attempt` 条数 + 当天 `status='ready'` 的 `knowledge_item` 条数，
  与「连续学习天数」同一对信号；`attempts` / `organized` 分开给，提示框能说清是哪一种。
- `GET /api/stats/mastery/{item_id}`：**最近一次判定的答对题数 / 该内容全部题数**（0–100）。
  分母是全部题，没练过也算没掌握；最近一次是 `is_correct IS NULL` 时单列 `pending`，
  不算对也不算错；没有题时 `mastery` / `accuracy` 都是 `null`（不是 0）；内容不存在 404。
- 待复习数只算这条内容，比较沿用 `review.to_aware` 在 Python 侧做，没重写 `due_at <= now`。

**C. 前端**
- 仪表盘新增 `components/dashboard/ContributionGraph.vue`：52 周 × 7 天，月份/星期标签对齐，
  强度按**绝对次数**分四档（1 次就亮、6 次以上最深）——归一化会把「一天 1 次」压成看不见。
  图例在右上，空库也画格子并给一句「答一次题就会亮一格」；端点挂了只这一张卡提示，不打整页。
- 详情页概览侧栏改成两个环：**完善度**（4 步清单）与**掌握度**（按题），各带标题与一行数字。
  掌握度 80 以上绿、40 以下琥珀；取不到时整块不渲染，不用 0% 冒充「一题都不会」。
- 演示站（`VITE_DEMO=1`）只按 fixture 能确证的部分算：热力图只有快照那天有数字，
  掌握度只用复习/错题里那几道题，不补编历史。

**D. 验收（本机实跑）**
- `eslint` 干净 · build 3.3 s · **`verify_m5` 39/39**（新增热力图逐格 SQL 对账、掌握度语义 8 条）·
  `verify_m7` 99/99 · `verify_m11` 61/61 · `pytest` 38/38 · `verify_pool` 23/23 ·
  `verify_backup` 33/33 · `verify_m4` 78/78 · `verify_m10` 151/151 ·
  `check_motion_tokens` 全过 · `check_contrast` 12 组达标 · `doc_check --strict` 0/0。
- README 的 `02-item-detail` / `07-dashboard` 用干净种子库重拍（7 条内容、一年作答记录）；
  深色仪表盘单独拍过核对层次，没进 README。

**E. 还没做**
- 列表接口 `_list_shape()` 仍没给 `summary`，列表行的摘要行依旧不渲染（上一条 D 的第一项，未变）。
- 热力图未加 `quiz_attempt(created_at)` 索引：个人库规模下全表扫足够，等真慢了再走迁移。

**下一会话第一件事**
> 回批 6 剩余三组单测（organizer 失败码 / `review.next_interval` 边界 / `exam.commit` 回滚）。

---

## 2026-11-27 15:30 · 发版 v0.4.0（前端外观重做 + 热力图 + 掌握度）

**A. 打包装了什么**
- 被装的源码是 `1fe683d`（只有版本号一个提交），包内 `_build_info.COMMIT` 与之逐字一致；
  `git tag v0.4.0` 就指这个提交，本文与 README 的提交在 tag **之后**，没有平移 tag。
- 顺序：`bump_version --to 0.4.0` → 提交 → 前端 `npm run build`（确认 `grep -r cairn-demo dist` 为空）→
  `PyInstaller --distpath build/dist --workpath build/work cairn-backend.spec`（约 53 s）→
  `cd desktop && npm run dist -- --config.directories.output=release-v040`（约 80 s）。
  **换新输出目录**这一步不能省，同目录重打会撞 `app.asar` 被占用。

**B. 数字（都是实跑，写进 README 与底稿的是同一组）**
- `Cairn-0.4.0-setup.exe` **184,499,129 B**（184.5 MB），
  sha256 `1eae68b099c45eff7bd90ee17b6bf2f37862cecc825ccbd39df5106237b3cd35`。
- 包内冒烟 `/api/version` → `0.4.0 / 1fe683d / 2026-11-27T15:23:46+08:00`；
  `/` 200 `text/html`、`/pdf/cmaps/Adobe-GB1-UCS2.bcmap` 200（33,974 B）、
  `assets/pdf.worker.min-*.mjs` 为 `text/javascript`、`assets/index-*.css` 为 `text/css`；
  `/api/stats/heatmap?days=7` 回连续 7 格、`/api/stats/mastery/99999` 404。
- 真起浏览器加载包内页面：外壳 1、导航 5 项、图标 `<use>` 17 处、热力图 364 格 + 13 个月份标签，
  **控制台零报错**（空库下空态文案正常显示）。

**C. 发版说明**
底稿 `docs/dev/release-notes-v0.4.0.md`：标题「界面重做，多了学习记录」（10 字），正文 6 条
（最长 12 字），固定三行按规范留空行。§3 维护者备注写了两次口径决定（热力图绝对分档 / 掌握度看最近一次）
与「`SCHEMA_VERSION` 仍 6、没有迁移」，所以固定短句敢写「可装回上一版」。

**D. 顺带记住的两件事**
- `xargs -n1 basename` 在本机 Git Bash 会把 `bc_ctl.arg_max >= LINE_MAX` 断言崩掉（exit 134），
  列文件名别用 `ls | xargs`，直接 `for` 循环或 `basename` 循环。
- 包内页面的根节点是 `.shell`（不是 `.app-shell`），脚本里等外壳时按这个写。

**下一会话第一件事**
> 回批 6 剩余三组单测（organizer 失败码 / `review.next_interval` 边界 / `exam.commit` 回滚），然后批 7 P2。

## 2026-12-16 · v0.5.10 发版（批量处理、手机端、设置与更新外观）

**完成**
- 版本五处 0.5.10 在 `6565df3` 已同步；发版前提交 `1fc520f` 收口 README（下载链接 `Cairn-0.5.10-setup.exe`、变更记录合并为正式发布口径、升级路径改为「设置 → 关于与更新 → 检查与更新」）。
- 打包：`frontend` build（dist 无 `cairn-demo`）→ `PyInstaller`（`SOURCE_DATE_EPOCH=1797397929`，输出 `backend/build/dist`，`_build_info.COMMIT=1fc520f`）→ `desktop npm run dist -- --config.directories.output=release-v0.5.10`。
- 三件产物：`Cairn-0.5.10-setup.exe` 186,748,693 B（186.7 MB，sha256 `23a4f52a…`）；`from-0.5.8` 24,950,452 B（25.0 MB）；`from-0.5.9` 24,949,670 B（24.9 MB）。各带 `.sha256`。
- 补丁实测：分别装进 0.5.8 / 0.5.9 的 `win-unpacked` 临时副本，3.2 s / 3.0 s，文件 1723，缺 0 / 多 0 / 不同仅 `Cairn.exe`，起包内后端 `/api/version` = 0.5.10 / `1fc520f`。
- 发版前验收：lint/build、`verify_m7` 99/99、`doc_check --strict`、`bump_version --check`、包内冒烟（`/api/version`、`/`、cmap、mjs MIME 为 `text/javascript`、css 为 `text/css`）。
- tag `v0.5.10`（annotated）指 `1fc520f` 并已推送；GitHub Release `v0.5.10 · 批量处理，手机端成形` 已 `--latest`，6 个附件齐全；底稿 `docs/dev/release-notes-v0.5.10.md` 在本提交（tag 之后）。

**口径**
- Release 正文 7 条（≤13 字），顺序改→新增；「页面转场重叠淡化」不单列，留在维护者备注。
- 接口新增 4 条批量端点（复习批量判对错、任务批量重试、学习页批量打包下载/删除），接口契约登记 77 → 81；无表结构变更、无迁移。

## 2026-12-19 15:50 · v0.6.0 发版（界面重做、手机精简、账号与阅读记录）

**完成**
- 发版前把 v0.6–v0.9 改动分提交入库：`c038b80` 后端接口补齐与账号阅读记录（迁移 v7、8 端点、2 个测试文件）、`6941f80` 前端导航轨 / 阅读舞台 / 手机精简 / 账号阅读记录、`3dc5f28` 四份设计与实施底稿 + 20 张截图、`0cbe2da` 版本五处 0.6.0 与 README、`100059f` README 体积收口（tag 指向）。
- 打包：`frontend` build（dist 无 `cairn-demo`）→ `PyInstaller`（`SOURCE_DATE_EPOCH=1797665826`，输出 `backend/build/dist`，`_build_info.COMMIT=100059f`）→ `desktop npm run dist -- --config.directories.output=release-v0.6.0`。
- 三件产物：`Cairn-0.6.0-setup.exe` 185,684,886 B（185.7 MB，sha256 `33e3741e…`）；`from-0.5.9` 24,993,210 B（25.0 MB）；`from-0.5.10` 24,991,905 B（25.0 MB）。各带 `.sha256`（`hash *文件名\r\n` 格式）。
- 补丁实测（`tmp/verify_patch060.py`）：0.5.10 → 6.1 s、0.5.9 → 6.9 s，1724 文件，缺 0 / 多 0 / 不同仅 `Cairn.exe`，包内 `/api/version` = 0.6.0 / `100059f`。
- 发版前验收：lint/build、pytest 58、`verify_m7` 104/104（本轮之前实跑）、`doc_check --strict`、`bump_version --check`、包内冒烟（`/api/version`、`/`、cmap、mjs MIME `text/javascript`、css `text/css`、`cairn-demo` 0 处）。
- tag `v0.6.0`（annotated）指 `100059f` 并已推送；GitHub Release `v0.6.0 · 界面重做，阅读能跨设备` 已 `--latest`，6 个附件齐全；底稿 `docs/dev/release-notes-v0.6.0.md` 在本提交（tag 之后）。

**口径**
- Release 正文 7 条（≤13 字），顺序 删改→新增；固定句加一行注意（跨设备验证码要配 SMTP）。
- 接口契约 81 → 89 条（账号 / 阅读 8 个端点）；迁移 v7 只追加四张表，可装回上一版。
- 打包时 README 体积先写约值，实测 185.7 MB 后单独提交 `100059f` 收口再打包，保证 `_build_info.COMMIT` 与 tag 一致。

**遗留**
- 账号跨设备需配 SMTP + HTTPS 反代，真实 SMTP 投递未实跑；账号改密 / 删记录 / 清进度未做。

**下一会话第一件事**
> 看用户对新版界面与账号阅读记录的反馈；若要继续，先补真实 SMTP 投递验收与手机窄屏截图。

## 2026-12-19 21:35 · v0.6.1 发版（设置窗口改版与更新弹窗四态）

**完成**
- 设置页改版按 Ardot 设计稿落地并提交：`3385876`（前端组件 / 4 个新图标 / verify_m7 页签改名 / README 入口文案 / `设置页改版方案-v0.10.md` §8 / 12 张设计稿 + 16 张实现截图）。桌面 1060×720 纸感（左栏 224 分组导航），手机整屏 + 胶囊页签；「下载」页签改名「组件」；`Ctrl+,` 开设置；`main.js` 不再引入 `tactical.css`。
- 更新弹窗四态补齐（`tmp/shot-update-states.py`，浏览器注入假 `window.cairn.update` 走真组件）：`checking / available / downloading 42% / ready / error-check / error-download`，460 宽、宽高 scroll=client、无 pageerror；截图归档 `docs/dev/images/settings-v10-update-*.png`。顺手修本稿三处回归：步骤当前步类名 `.run`→`.now`、就绪句 `readyLine` 去标点后空格、底注改「内容、设置和复习记录都会保留。」（原 18 字孤一个「留。」）。
- 版本：`3151a80` 五处 0.6.1 + README 变更记录；预打包测体积 186.8 MB → `62e0b6d` README 体积收口（tag 指向）。
- 打包：`frontend` build（dist 无 `cairn-demo`）→ PyInstaller（`SOURCE_DATE_EPOCH=1797686896`，输出 `backend/build/dist`，`_build_info.COMMIT=62e0b6d`）→ `desktop npm run dist -- --config.directories.output=release-v0.6.1`；`tools/make_patch.py` 出 from-0.6.0 / from-0.5.10 两个补丁。
- 三件产物：`Cairn-0.6.1-setup.exe` 186,792,036 B（186.8 MB，sha256 `8ceee92b…`）；`from-0.6.0` 24,988,929 B（25.0 MB，sha256 `3b590609…`）；`from-0.5.10` 24,992,371 B（25.0 MB，sha256 `50c62c2a…`）；`.sha256` 为 `hash *文件名
` 格式。
- 包内冒烟（`tmp/smoke061.py`）：`/api/version` = 0.6.1 / `62e0b6d`，`/` 200、js `application/javascript`、css `text/css`、mjs `text/javascript`、cmap 200、`cairn-demo` 0 处。
- 补丁实测（`tmp/verify_patch061.py`）：from 0.6.0 3.0 s、from 0.5.10 2.9 s，1724 文件，缺 0 / 多 0 / 仅 `Cairn.exe` 不同，装完 `/api/version` = 0.6.1 / `62e0b6d`。
- tag `v0.6.1`（annotated）指 `62e0b6d` 并已推送；GitHub Release `v0.6.1 · 设置窗口重做，左栏分组` 已 `--latest`，6 个附件齐全；底稿 `docs/dev/release-notes-v0.6.1.md` 在本提交（tag 之后）。

**口径**
- Release 正文 6 条（≤12 字，改→新增）：左栏分组 / 组件页签改名 / 组件卡两列 / 更新弹窗 460 / 手机胶囊页签 / Ctrl+,；固定句升级、数据、安装包（更新包 25.0 MB ×2 + 完整包 186.8 MB）。
- 未改后端、接口契约（89 条）与数据模型（SCHEMA_VERSION 7）；只前端样式 / 组件 + `verify_m7.py` + 文档。

**遗留**
- 更新弹窗手机档与深色未逐张截图；再次打开设置是否保留上次页签仍待确认；账号真实 SMTP 投递与改密 / 删记录未做。

**下一会话第一件事**
> 看用户对设置页改版与更新弹窗的反馈；要补的话先拍更新弹窗 390 宽与深色两态。

## 2026-12-20 11:30 · README 重写为用户向说明并换当前界面截图

**完成**
- README 重写（约 19.5 KB → 6.2 KB 字符）：按「这是什么 → 界面（知识库 / 内容详情 / 检索问答 / 学习页 / 复习 / 今日 / 设置与外观 / 手机）→ 开始使用 → 它能做什么 → 支持格式 → 可选组件 → 你的数据 → 常见问题 → 在线试用 → 更新说明 → 许可」重排；删掉开发内容（实现细节、控件尺寸、CI 徽标、`docs/dev` 链接、`--host`/部署/源码运行说明、已知限制技术条目），语气改为用户向；徽标保留 version 0.6.1。
- 截图更新为 v0.6.1 界面：01/02/03/04/05/06/07（`tmp/shot-readme.py`，种子库数据 + 真 Key 问答 + 阅读进度）、08/09/10（`verify_m7 --shots`）、`11-settings-components`（v0.10 组件页）、`12-mobile-detail`（390×844）；删除旧 `11-settings-downloads.png`。README 实际引用 8 张（01/02/04/05/06/07/09/12）。
- 提交 `645c806` 并 push。

**验证**
- `bump_version --check` 五处 0.6.1；`doc_check --strict` 6 项通过；README 本地图片全部存在、无 `docs/dev` 链接、文案规范 §6 禁用词 0 命中。

**备注 / 遗留**
- `04-ask.png` 保留「语义检索不可用，已按关键词搜」小字（种子库未装向量组件），是真实界面。
- `tools/shots_settings.py` 仍输出旧名 `11-settings-downloads.png`（旧工具未改）。
- 6 个 `.miora` 仍 untracked。

## 2026-12-20 13:10 · v0.6.2 发版（体验走查修正与 README 用户向）

**完成**
- 版本 `0.6.1 → 0.6.2`：`2614276` 五处版本 + README 下载文件名 / v0.6.2 更新说明；预打包测体积 186.8 MB → `02dd13d` README 体积收口（tag `v0.6.2` 指向）。
- 打包：`frontend` lint/build（dist 无 `cairn-demo`）→ PyInstaller（`SOURCE_DATE_EPOCH=1797742961`，`_build_info.COMMIT=02dd13d`，输出 `backend/build/dist`）→ `desktop npm run dist -- --config.directories.output=release-v0.6.2`；`tools/make_patch.py` 出 from-0.6.1 / from-0.6.0 两个补丁。
- 三件产物：`Cairn-0.6.2-setup.exe` 186,796,959 B（186.8 MB，sha256 `734f916b…`）；`from-0.6.1` 24,990,830 B（25.0 MB，sha256 `cf98f6ee…`）；`from-0.6.0` 24,992,731 B（25.0 MB，sha256 `66f2ebe1…`）；各带 `.sha256`（`hash *文件名\r\n`）。
- 包内冒烟（`tmp/smoke062.py`，端口 8877）：`/api/version` = 0.6.2 / `02dd13d`，`/` 200、css `text/css`、js `application/javascript`、mjs `text/javascript`、cmap 200、`cairn-demo` 0 处。
- 补丁实测（`tmp/verify_patch062.py`）：from 0.6.1 3.2 s、from 0.6.0 3.2 s，1724 文件，缺 0 / 多 0 / 仅 `Cairn.exe` 不同，装完 `/api/version` = 0.6.2 / `02dd13d`。
- tag `v0.6.2`（annotated）指 `02dd13d` 并已推送；GitHub Release `v0.6.2 · 引用定位，返回不丢回答` 已 `--latest`，6 个附件齐全；底稿 `docs/dev/release-notes-v0.6.2.md` 在本提交（tag 之后）。

**口径**
- Release 正文 7 条（≤15 字，删改→修复）：删掉组件卡重复的体积提示 / 「导出」统一改叫「学习页」 / 点笔记引用会定位并高亮原句 / 返回问答后回答和来源都在 / 批量整理前先确认条数 / 复习结算页不再显示剩余题数 / 手机改标题按钮更好点；固定句升级、数据、安装包（完整包 186.8 MB + 更新包 25.0 MB ×2）。
- 未改接口契约（89 条）与数据模型（SCHEMA_VERSION 7）；后端仅占位标题逻辑；含 README 改写与 v0.6.1 实拍截图。

**遗留**
- 更新弹窗手机档与深色未逐张截图；再次打开设置是否保留上次页签待确认；验证码真实 SMTP 投递与改密 / 删记录未做；6 个 `.miora` 仍未跟踪。

**下一会话第一件事**
> 看用户对 v0.6.2 的反馈；要补的话先拍更新弹窗 390 宽与深色两态。
