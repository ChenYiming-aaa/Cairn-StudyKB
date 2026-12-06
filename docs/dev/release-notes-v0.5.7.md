# v0.5.7 · 页头收齐，等待有骨架

> **作用域**：v0.5.7 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-06，按 `发版说明规范.md` 写。

## 1. 标题

`v0.5.7 · 页头收齐，等待有骨架`

## 2. 正文

```text
1. 页头统一成一个组件
2. 统一按钮与悬停节奏
3. 收齐下拉箭头与勾选框
4. 等待一律改成骨架屏
5. 修好复习页签的间距
6. 清空与删除改用图标

升级：设置 → 关于 → 检查更新；v0.5.5 请手动下 from-0.5.5 的那个更新包

数据：数据目录不动，可装回上一版

安装包：更新包 24.9 MB（from 0.5.5 / 0.5.6 各一个）/ 完整包 186.7 MB，sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 页头统一成一个组件 | 新增 `ui/PageHeader.vue`（30px 图标块 + 20px/600 标题 + 13px 说明 + 右侧动作插槽，`padding-bottom: 12px` + 1px 下边线，`.u-enter` 入场 180ms）。问答 / 仪表盘 / 试卷复核 / 学习页 / 练习 / 复习 / 任务中心七页替换，各自那份 `.head` / `.ask-head` / `.tasks-head` / `.html-head` 删掉。**知识库页故意不加**：三栏工作区，TodayBar 就是它的页头。 |
| 2 统一按钮与悬停节奏 | 24 个自写可点行（`.pick-row` / `.card.link` / `.tab-btn` / `.dropzone` 等）统一 150ms 悬停；任务列表 `.rows` 圆角 8 → 12（`--radius-md`），与复习页面板一致；任务中心空态换成统一结构（`Icon` + `state-title` + `Button`）。 |
| 3 收齐下拉箭头与勾选框 | `select.input` 与 `ui/Select` 共用 `app-shell-v05.css` 里一条自绘箭头（`background-image: linear-gradient(45deg…)`，`right 12–18px center`，`padding-right: var(--space-8)`）。3 处裸 `<input type=checkbox>` 统一 `accent-color: var(--c-primary)` + 15px。 |
| 4 等待一律改成骨架屏 | 新增 `ui/SkeletonLines.vue`（一段文字的骨架：行距 / 行宽 / 末行短一截），PDF 页文字、Word、PPT、图片识别结果四处共用。复习三组列表、任务中心、学习页内容栏、练习页材料栏按各自的行网格铺灰条；仪表盘按真实版面铺四数卡 + 热力图 + 八行分类分布；设置·下载三张卡、设置·模型「当前生效」卡、问答命中与历史抽屉同步。 |
| 5 修好复习页签的间距 | `.review-tabs` 是死规则（`AnimatedTabs` 根节点带自己的 scope id，父组件的选择器命不中，`getComputedStyle` 一切正常但 `margin-top` 还是 0），改成 `.review :deep(.review-tabs)`。与 v0.5.5 修的 `.detail-tabs` 同一类坑。 |
| 6 清空与删除改用图标 | 3 处「×」字符（左栏清空筛选、两个历史抽屉的删除）换成 `Icon name="x"`。 |

### 3.2 顺手清掉的一处重复

`app-shell-v05.css` 里原本也定义了一份 `.skeleton`（`background-position` 扫光），它排在 `app.css` 之后 →
盖掉底色与圆角、却留下 `app.css` 的 `::after` 扫光，于是每个骨架同时跑两道动画。这层定义删掉，
全局只留 `app.css` 那一份；界面里的骨架统一走 `ui/Loading.vue`（自带微光与减弱动效分支）。

### 3.3 口径与文档同步

- `docs/dev/文案规范.md` 未改；本轮新增的界面文案都按它写（内容 / 整理 / 学习页，没有禁止词）。
- 页头规格记进 `.workbuddy/memory/MEMORY.md` 的「前端坑」；骨架的用法写进 `SkeletonLines.vue` 顶部注释。
- 前端没有新增依赖，没有端点、没有表结构变更。

### 3.4 体积变化

主包 `index-B3W1sjOD.js` **640.64 kB（gzip 223.33 kB）**，v0.5.6 是 632.83 kB。
css `index-CCfMMf1Y.css` **166.37 kB（gzip 24.97 kB）**，v0.5.6 是 165.50 kB —— 两处增长都是新增组件与骨架的样式，
没有引入第三方包。

### 3.5 数据与回退

`SCHEMA_VERSION` 未变（仍 6），无迁移、无新表、无端点增删。装回 v0.5.6 无障碍。

更新包沿用 v0.5.6 的已知限制（`M8 §4.5`）：卸载信息里的版本号仍是旧的；没有回滚（中途失败重跑完整包即可）；
只对「打包时指定的那一版 → 这一版」有效，包名 `-from-<旧版本>-patch.exe`。

本版同时给了 **`from-0.5.5`** 和 **`from-0.5.6`** 两个更新包（2026-12-06 补）：停在 v0.5.6 的用户
检查更新就能自动挑中；停在 **v0.5.5** 的用户那一版客户端**还没有选包代码**（`patchFor` 从 v0.5.6 起才有），
自动更新只会下完整包 —— 所以 `from-0.5.5` 那个是给手动下载用的，而他们的安装目录可能是自定义的
（本机就是 `D:\知识库\Cairn`），所以补丁包加了自定位：没有 `/D=` 时从卸载项的 `UninstallString`
反推安装目录，找不到才退回默认目录（`make_patch.py` 生成的 `.onInit`）。

### 3.6 验收

- `verify_m7` **99/99**（含禁止词扫描、体积口径、徽标对比度、console 干净）· `verify_m11 --only ui` **16/16**
  （四种格式的引用定位：PDF / Word / PPT / 图片，改了这四处的等待态）· `check_motion_tokens.py` 全部断言通过 ·
  `npm run lint` 与 `npm run build` 通过 · `bump_version --check` 五处 0.5.7。
- **骨架走查**（`tmp/skel_shots.py` + `tmp/skel_settings.py`，把 `/api/**` 响应压后 3.5 s 再放行）：
  知识库左栏 / 仪表盘 / 问答 / 学习页 / 练习 / 复习 / 任务中心 / 试卷复核 / 设置两页共 11 处，
  骨架都长在真实版面的位置上，数据到达后只换内容、不换位置；八页 console 无错误。
- 考试复核页的骨架是在接口返回 404 前的等待窗口里拍到的（预览数据里没有已存的试卷），
  布局与真实版面（左页图 + 翻页条，右侧一列题目卡）一致。
- 本轮**没动后端业务代码**，`verify_m1` / `m2` / `m3` / `m4` / `m6` / `m8` / `m9` / `m10` / `pool` / `backup` 未重跑。
- **更新包端到端**：把 `release-v0.5.6/win-unpacked` 复制成「已安装目录」，跑
  `Cairn-0.5.7-from-0.5.6-patch.exe /S /D=<该目录>` **6.5 s**，然后整棵树对账 ——
  1723 个文件缺 0 多 0，其中 1722 个逐字节一致，`Cairn.exe` 是唯一差异（按设计跳过）；
  装完的后端起在 8805 端口报 `{"version":"0.5.7","commit":"171d6d3"}`，`resources/web/assets/`
  里已经是 `index-B3W1sjOD.js`。
- **`from-0.5.5` 更新包同样端到端跑过**：复制 `release-v0.5.5/win-unpacked` 当已安装目录，
  `/S /D=<该目录>` 装 **3.3 s** → 1723 个文件缺 0 多 0，只有 `Cairn.exe` 不同；
  起包内后端报 `{"version":"0.5.7","commit":"171d6d3"}`，入口就是 `index-B3W1sjOD.js`。
- **补丁包自定位**（不带 `/D=` 双击的情形）单独验过：把生成的 `.onInit` 抽出来编成只写一个文本文件的
  探针 exe，静默运行后它解出 `D:\知识库\Cairn`（本机自定义安装目录），与注册表卸载项一致；
  带 `/D=` 时该段整段跳过（同一个 exe 装进临时目录，文件落在临时目录而不是真实安装目录）。

### 3.7 包内冒烟

`win-unpacked/resources/backend/cairn-backend.exe --port 8802 --data-dir <临时>`（不装 NSIS）：

| 检查 | 结果 |
|---|---|
| `/api/version` | `{"version":"0.5.7","commit":"171d6d3","built_at":"2026-12-06T12:04:06+08:00"}` —— 与 tag 一致 |
| `/` | 200 |
| `/pdf/cmaps/UniGB-UCS2-H.bcmap` | 200 |
| `/assets/pdf.worker.min-CIqJB0yW.mjs` | 200 `text/javascript; charset=utf-8` |
| `/assets/index-B3W1sjOD.js` | 200（且能搜到新代码里的 `sk-cat-row`，确认装进去的是这一版） |

### 3.8 三个包

| 文件 | 体积 | sha256 |
|---|---|---|
| `Cairn-0.5.7-setup.exe` | **186,724,348 B**（186.7 MB） | `3a8dcfbe673d8acb311b53bfdd9d99ed4bc472864125caf744c5190809c6325d` |
| `Cairn-0.5.7-from-0.5.6-patch.exe` | **24,923,845 B**（24.9 MB） | `bc9b2f8dcea8deb1…`（见 `.sha256`） |
| `Cairn-0.5.7-from-0.5.5-patch.exe` | **24,923,134 B**（24.9 MB） | `9652625f6790f550…`（见 `.sha256`） |

两个更新包都只含 6 个文件（`resources/app.asar`、`resources/web/index.html`、两个新前端资源、
`resources/backend/cairn-backend.exe` 与 `_internal/base_library.zip`），删掉 2 个旧资源；
`Cairn.exe` 只差 2/60995 个 4 KB 块（PE 版本资源），按设计跳过。
体积与 `from` 版本几乎无关 —— 差异全在体积大的那两个文件（后端 exe 与 `base_library.zip`）始终在列表里。

### 3.9 tag 与源码对应

`v0.5.7` 指 `171d6d3`，与包内 `_build_info.COMMIT` 一致；发版文档与 README 提交在 tag 之后，不平移 tag。

本版包含三个提交：`aa97d4b`（页头与控制件对齐）、`5fc6b01`（版本号）、`171d6d3`（等待统一成骨架）。
