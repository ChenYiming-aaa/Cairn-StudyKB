# v0.5.9 · 开和关走同一段节奏

> **作用域**：v0.5.9 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-06，按 `发版说明规范.md` 写。

## 1. 标题

`v0.5.9 · 开和关走同一段节奏`

## 2. 正文

```text
1. 关掉抽屉不再一帧消失
2. 设置与采集弹窗淡出收起
3. 校对浮层关掉也有淡出
4. 侧栏收起不再瞬移
5. 学习页抽屉让位跟着一起走
6. 修掉终值压住淡出的问题

升级：设置 → 关于 → 检查更新

数据：数据目录不动，可装回上一版

安装包：更新包 24.9 MB（from 0.5.7 / 0.5.8 各一个）/ 完整包 186.7 MB，sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 关掉抽屉不再一帧消失 | `ui/SideDrawer.vue` 收 `open` prop，组件内 `<Transition>` 管进出场；检索页与学习页去掉外层 `v-if`（不去掉的话节点在退场前就被摘掉，退场根本跑不起来）。关闭现在是 140ms 淡出。 |
| 2 设置与采集弹窗淡出收起 | 新增 `utils/dialogFade.js`：给原生 `<dialog>` 先挂 `.is-closing`（`app.css` 里 `opacity: 0`、遮罩透明），`transitionend` 后再 `close()`。`SettingsDialog`、`IngestPanel`、`ui/Dialog` 三条入口（父组件置 `open=false` / Esc / 点遮罩）都走这一条路径，Esc 改 `@cancel.prevent`。 |
| 3 校对浮层关掉也有淡出 | 试卷「文字校对」`section.sheet` 包一层 `<Transition name="sheet">`，`.sheet-enter-active/.sheet-leave-active` 同为 `var(--dur-overlay)`。 |
| 4 侧栏收起不再瞬移 | 学习页 `.html-body`（选择器栏）与练习页 `.body`（出题配置）的 `grid-template-columns` 补 `transition: … var(--dur-enter) ease`，与知识库三栏同一条；窄窗浮层化的 `.list-panel` 也补；`body.is-resizing` 下一律关掉，否则拖动像拉橡皮筋。 |
| 5 学习页抽屉让位跟着一起走 | `.html-page` 补 `transition: padding-right var(--dur-slow) var(--ease-out)` —— 此前抽屉淡入是对的，但整页 padding 一帧从 24 跳到 444，看起来像「闪出来」而不是「切出来」。 |
| 6 修掉终值压住淡出的问题 | `SettingsDialog` / `IngestPanel` 的入场动画 `animation-fill-mode` 由 `both` 改 `backwards`。`both` 让动画终值一直压着 `opacity`，`.is-closing { opacity: 0 }` 加了也不生效（实测类加上去 opacity 仍是 1）——只看代码会以为已经修好。 |

### 3.2 怎么发现的

逐帧量而不是只看终值：`tmp/panel_anim.py` 记四处浮层开合时的 `opacity` / `transform` 与耗时，
`tmp/rail_anim.py` 记三处侧栏收起时的栅格宽度，`tmp/drawer_anim.py` 记两页抽屉打开时的 `padding-right`。
只看几何终值全部「通过」，是逐帧采样才暴露出关闭是一帧跳过。

### 3.3 口径与文档同步

- 界面文案未改，`docs/dev/文案规范.md` 无需变动；`verify_m7` 的禁止词扫描通过。
- 三条写法约定记进 `.workbuddy/memory/MEMORY.md`：抽屉进出场走 `open` prop、原生 dialog 走 `dialogFade.js`、
  让位与栏宽必须带同一条 transition、入场动画 fill-mode 不能写 `both`。
- 前端没有新增依赖，没有端点、没有表结构变更。

### 3.4 体积变化

主包 `index-BfOI869x.js`、样式 `index-D5yE4Dnu.css`（v0.5.8 是 `index-BJxD4kkZ.js` /
`index-DJP75wtK.css`）。新增 `utils/dialogFade.js` 约 1 kB，删除随抽屉搬走的死样式后样式体积继续持平。

### 3.5 数据与回退

`SCHEMA_VERSION` 未变（仍 6），无迁移、无新表、无端点增删。装回 v0.5.7 / v0.5.8 无障碍。

更新包沿用 v0.5.6 起的两条限制：卸载信息里的版本号仍是旧的；只对包名指定的那一版有效
（`-from-<旧版本>-patch.exe`）。本版同时给 **from-0.5.7** 与 **from-0.5.8** 两个包，
停在 v0.5.7 与 v0.5.8 的客户端都能在「检查更新」里自动挑中。

### 3.6 验收

- `verify_m7` **99/99** · `verify_m11 --only ui` **16/16** · `check_motion_tokens.py` 全部断言通过 ·
  `npm run lint` 与 `npm run build` 通过 · `bump_version --check` 五处 0.5.9 · `doc_check` 通过。
- **逐帧实测**（1279×860）：抽屉 / 设置 / 采集 / 校对浮层开合均 ~120–140ms；三处侧栏收起均 ~180ms 到 44px，
  曲线形状一致。
- 本轮**没动后端业务代码**，`verify_m1`–`m6`、`m8`–`m10`、`pool`、`backup` 未重跑。

### 3.7 包内冒烟

`win-unpacked/resources/backend/cairn-backend.exe --port 8812 --data-dir <临时>`（不装 NSIS）：

| 检查 | 结果 |
|---|---|
| `/api/version` | `{"version":"0.5.9","commit":"69d1b7a","built_at":"2026-12-06T18:51:53+08:00"}` |
| `/` | 200 |
| `/pdf/cmaps/UniGB-UCS2-H.bcmap` | 200（不带扩展名 404，符合预期） |
| `/assets/pdf.worker.min-CIqJB0yW.mjs` | 200 `text/javascript; charset=utf-8` |
| `/assets/index-D5yE4Dnu.css` | 200 `text/css; charset=utf-8` |
| `/assets/index-BfOI869x.js` | 200 |

### 3.8 更新包端到端

两个包各考一次（`tmp/verify_patch059.py`）：复制对应版本的 `win-unpacked` 当已安装目录，跑
`<patch> /S /D=<该目录>`。

| 从 | 装补丁 | 文件数 | 缺 / 多 / 不同 | 装完版本 |
|---|---|---|---|---|
| 0.5.8 | **3.2 s**，rc=0 | 1723 | 0 / 0 / 仅 `Cairn.exe` | `0.5.9 / 69d1b7a` |
| 0.5.7 | **3.1 s**，rc=0 | 1723 | 0 / 0 / 仅 `Cairn.exe` | `0.5.9 / 69d1b7a` |

`Cairn.exe` 是唯一差异，只有 PE 版本资源变了，按设计跳过（带上它等于白下 250 MB）。

补丁各含 6 个文件（`resources/app.asar`、`resources/web/index.html`、两个新前端资源、
`resources/backend/cairn-backend.exe`、`_internal/base_library.zip`），各删 2 个旧前端资源。

### 3.9 三个包

| 文件 | 体积 | sha256 |
|---|---|---|
| `Cairn-0.5.9-setup.exe` | **186,724,904 B**（186.7 MB） | `67ea0c4b2436cc3d0a600cbe5ca0fe199f6445e00e16d3d18d884f2edec8491f` |
| `Cairn-0.5.9-from-0.5.8-patch.exe` | **24,924,523 B**（24.9 MB） | `7acad049c986988b764490df960d0b319eb9415eea1300b5ff1beba0d4012003` |
| `Cairn-0.5.9-from-0.5.7-patch.exe` | **24,922,637 B**（24.9 MB） | `ebc0a07ce9e7887bdc5afc104404c54d8e8efddbbfc18f4adcef2aaee61f90ef` |

### 3.10 tag 与源码对应

`v0.5.9` 指 `69d1b7a`（版本号与 README 那个提交），与包内 `_build_info.COMMIT` 一致 ——
打包在提交之后跑（`SOURCE_DATE_EPOCH` 取它的提交时间），`_build_info` 随之为 `69d1b7a`。
发版文档（本草稿）的提交在 tag 之后，不平移 tag。

本版相对 v0.5.8 两处改动：`632466d`（学习页抽屉让位 350ms）、`7d359d3`（浮层关闭与侧栏收起统一节奏），
加上 `69d1b7a`（版本 0.5.9、README 变更记录）。后端业务代码与数据层一行未改。
