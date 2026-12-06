# v0.5.8 · 历史抽屉收成一份

> **作用域**：v0.5.8 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-06，按 `发版说明规范.md` 写。

## 1. 标题

`v0.5.8 · 历史抽屉收成一份`

## 2. 正文

```text
1. 统一两页的历史抽屉
2. 抽屉每行带摘要与条数
3. 打开抽屉时内容列让位
4. 关闭键与 Esc 都能收
5. 修好抽屉压住自己的按钮

升级：设置 → 关于 → 检查更新

数据：数据目录不动，可装回上一版

安装包：更新包 24.9 MB（from 0.5.6 / 0.5.7 各一个）/ 完整包 186.7 MB，sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 统一两页的历史抽屉 | 新增 `frontend/src/ui/SideDrawer.vue`，只管外壳（`fixed; top: var(--h-topbar)`、`width: min(420px, 92vw)`、140ms 淡入）+ 头部（`#title` 插槽 + 「共 N 条」+ 关闭）+ 一行记录语法（标题 13px/600、`#preview` 两行、`#meta` 11px、右侧删除）+ 骨架三条（66px 同构）+ 空态 / 错误态。检索页与学习页各自那份抽屉（340 宽、400 字重、无条数、无摘要、无淡入、Esc 不管用）删掉，只填内容。 |
| 2 抽屉每行带摘要与条数 | 检索页给标题徽标 + 摘要 + 时间·来源·tokens；学习页给时间·条数·体积。头部统一「共 N 条」，此前只有检索页有。 |
| 3 打开抽屉时内容列让位 | `.ask-page.with-drawer` 与 `.html-page.with-drawer` 加 `padding-right`（问答页 `min(420px, 40vw)`，学习页 `calc(var(--space-6) + min(420px, 92vw))`）；窄窗（<1100 / <720）不加，让抽屉盖上去。 |
| 4 关闭键与 Esc 都能收 | Esc 收进组件内（`onMounted` 挂 `keydown`，`onBeforeUnmount` 摘），两页共用一条路径；`hist-btn.is-on`（抽屉开着变主色底）从 Ask 的 scoped 样式移到 `app-shell-v05.css`。 |
| 5 修好抽屉压住自己的按钮 | 学习页抽屉原来宽 420、右侧没有让位，直接盖住自己的「历史」「下载 HTML」按钮（宽窗下打开后点不到第二次）。 |

### 3.2 顺带清掉的死样式

随抽屉搬走的 scoped 规则一并删净：净减 **281 行**（含学习页那份自绘抽屉的全部样式）。选择器从 `.drawer` / `.hist-panel` 改为 `aside.sd`，截图脚本同步。

### 3.3 口径与文档同步

- `docs/dev/文案规范.md` 未改；新增的界面文案都按它写（「内容」「已整理」「存进知识库」，无禁止词），`verify_m7` 的禁止词扫描通过。
- 抽屉与骨架的写法约定记进 `.workbuddy/memory/MEMORY.md`（「右侧历史抽屉统一走 `ui/SideDrawer.vue`」）。
- 前端没有新增依赖，没有端点、没有表结构变更。

### 3.4 体积变化

主包 `index-BJxD4kkZ.js` **641.18 kB（gzip 223.72 kB）**，v0.5.7 是 640.64 kB；
css `index-DJP75wtK.css` **164.99 kB（gzip 24.85 kB）**，v0.5.7 是 166.37 kB ——
删除量大于新增，样式净减。

### 3.5 数据与回退

`SCHEMA_VERSION` 未变（仍 6），无迁移、无新表、无端点增删。装回 v0.5.6 / v0.5.7 无障碍。

更新包沿用 v0.5.6 起的两条限制：卸载信息里的版本号仍是旧的；只对包名指定的那一版有效
（`-from-<旧版本>-patch.exe`）。本版同时给 **from-0.5.6** 与 **from-0.5.7** 两个包，
停在 v0.5.6 与 v0.5.7 的客户端都能在「检查更新」里自动挑中。

### 3.6 验收

- `verify_m7` **99/99**（禁止词扫描、体积口径、徽标对比度、console 干净）· `verify_m11 --only ui` **16/16** ·
  `check_motion_tokens.py` 全部断言通过 · `npm run lint` 与 `npm run build` 通过 ·
  `bump_version --check` 五处 0.5.8。
- **抽屉实测**（Playwright）：两页 `aside.sd` 均 left 860 / 宽 420 / 头高 61 / 行内边距 12 / 标题 13-600；
  900 窄窗 `document.scrollWidth == innerWidth`；Esc 两页都能关；打开态按钮变主色底。
  截图在 `tmp/shots/drawer/`（含 `-loading` 与 `-narrow`）。
- 本轮**没动后端业务代码**，`verify_m1`–`m6`、`m8`–`m10`、`pool`、`backup` 未重跑。

### 3.7 包内冒烟

`win-unpacked/resources/backend/cairn-backend.exe --port 8806 --data-dir <临时>`（不装 NSIS）：

| 检查 | 结果 |
|---|---|
| `/api/version` | `{"version":"0.5.8","commit":"2787f00","built_at":"2026-12-06T16:46:03+08:00"}` |
| `/` | 200 |
| `/pdf/cmaps/UniGB-UCS2-H.bcmap` | 200（不带扩展名 404，符合预期） |
| `/assets/pdf.worker.min-CIqJB0yW.mjs` | 200 `text/javascript; charset=utf-8` |
| `/assets/index-BJxD4kkZ.js` | 200 |

### 3.8 更新包端到端

复制 `release-v0.5.7/win-unpacked` 当已安装目录，跑
`Cairn-0.5.8-from-0.5.7-patch.exe /S /D=<该目录>`：**6.7 s**，返回码 0。
整树对账 **1723 个文件缺 0 多 0**，其中 1722 个逐字节一致，`Cairn.exe` 是唯一差异（按设计跳过，PE 版本资源）；
装完起包内后端报 `{"version":"0.5.8","commit":"2787f00"}`，`/` 200。

补丁含 6 个文件（`resources/app.asar`、`resources/web/index.html`、两个新前端资源、
`resources/backend/cairn-backend.exe`、`_internal/base_library.zip`），删掉 2 个旧资源。

### 3.9 三个包

| 文件 | 体积 | sha256 |
|---|---|---|
| `Cairn-0.5.8-setup.exe` | **186,723,900 B**（186.7 MB） | `d80a68dfb7da5115272756e167c8eb03cf1e179282fd3cd1bf960034a8dca1fb` |
| `Cairn-0.5.8-from-0.5.7-patch.exe` | **24,924,622 B**（24.9 MB） | `c3d357fd7de5461d7e6c32eb223fb01e9d319aa89a1befbcf5555306663d721a` |
| `Cairn-0.5.8-from-0.5.6-patch.exe` | **24,924,362 B**（24.9 MB） | `31f57a2793050a48f376fecd79b36f2538564e1c75189bc787b31581784ad3c2` |

### 3.10 tag 与源码对应

`v0.5.8` 指 `2787f00`（版本号与 README 那个提交），与包内 `_build_info.COMMIT` 一致 —— 打包在提交之后跑，`_build_info` 随之为 `2787f00`。发版文档（本草稿）的提交在 tag 之后，不平移 tag。

本版相对 v0.5.7 只有一处界面改动：`16cf6a2`（历史抽屉统一），加上 `2787f00`（版本 0.5.8、README 从 386 行压到 187 行）。后端业务代码与数据层一行未改。
