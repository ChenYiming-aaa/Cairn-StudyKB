# v0.5.2 · 左栏与设置重排

> **作用域**：v0.5.2 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-04，按 `发版说明规范.md` 写。

## 1. 标题

`v0.5.2 · 左栏与设置重排`

## 2. 正文

```text
1. 去掉界面上多余的说明字
2. 导图回到独立页签
3. 旧模型名自动换成现名
4. 左栏三段对齐同一条边
5. 检索与详情页留白加大
6. 工作区新建改用窗口
7. 设置齿轮图形修好

升级：设置 → 关于 → 检查更新

数据：数据目录不动，可装回上一版

安装包：Cairn-0.5.2-setup.exe（184.6 MB），sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 去掉界面上多余的说明字 | 删的是**复述控件本身**的句子：设置里的服务说明、接口地址与 Key 下的两行提示、每个模型的用途小字、「改完下一次调用就生效」（两处，`ModelTab` 与 `TaskMatrix` 各一）、工作区弹窗的「最多 20 个字」「可选」「左栏会点一个小圆点」、左栏 0 工作区时的引导句、笔记两栏表头的「标题用 #」「写完左边这里就有排版」、导图页的「按笔记的标题层级画」、热力图下的「颜色越深…」。**保留**数据、状态、空态与行为后果（「关掉窗口也会继续下载」「内容只存在本机」「今天没有待复习的题」「约 10–20 秒」）。全站按 `font-size ≤ 12.5px` + `checkVisibility()` 扫过一遍才定的名单（`tmp/scan_gray.py`）。 |
| 2 导图回到独立页签 | `ItemDetail.vue` 撤掉 2026-11-17 的「降为笔记页折叠块」：折叠块时代两块内容抢一个滚动容器，编辑器只剩几行、导图被压成窄缝。现在普通资料四个页签（摘要与要点 / 整理笔记 / 思维导图 / 原文），试卷三个。`verify_m7` 四处断言同步改回。 |
| 3 旧模型名自动换成现名 | 按 DeepSeek 官网 2026-12 的文档：现役 `deepseek-flash`（V4.1-Flash）与 `deepseek-v4-pro`（V4-Pro），1M 上下文、最大 384K 输出、默认思考；`deepseek-chat` / `deepseek-reasoner` 2026-07-24 已弃用。`prefs.py` 加 `LEGACY_MODEL_ALIASES` 与 `_migrate_models()`，只动 `deepseek` 这一格，`custom` 不猜。说明文案独立在 `components/settings/providerFacts.js`，默认值仍在后端。 |
| 4 左栏三段对齐同一条边 | 量出来的问题是三段各走各的：搜索框/状态行 16、工作区行 20、分类行 30（右边只有 13）。现在 `.side-scroll` 左右统一 16，`.ws` 与 `.status-filter` 水平内边距归零 → 块 16 / 子级 34 / 右边一律 16。分组标题的折角箭头从标题左侧挪到右侧：放左边要占 12+4，标题字头被顶到 36，比「工作区」标题（24）深一档；现在三个标题同 24。 |
| 5 检索与详情页留白加大 | 检索内容列 860 → 920、上下 24/32 → 32/48；详情页左右 32 → 40（窄窗回落 24）；设置窗口 880×620 → 960×680。 |
| 6 工作区新建改用窗口 | 新增 `components/filters/WorkspaceDialog.vue`：名字（20 字上限）+ 7 色识别点 + 删除。232px 的左栏放不下一行 12px 输入框以外的任何东西。颜色存**令牌名**（`ws-1..ws-7`）不是色值，明暗两套在 `tokens.css`，由 `tools/check_contrast.py` 生成（`WS_COLORS` + 深色 `mix(#FFFFFF, 0.22)`）。后端早就支持 `color`，这一版补的是入口。 |
| 7 设置齿轮图形修好 | `frontend/index.html` 的 `i-settings` 原来是「圆 + 八道放射线」（太阳），换成标准齿轮 path。 |

### 3.2 体积变化

主包 `index-*.js` **629.34 kB（gzip 219.81 kB）**，v0.5.1 是 624.64 kB（gzip 218.40 kB），
+4.7 kB —— 工作区窗口与模型卡的新代码。css **162.93 kB（gzip 24.28 kB）**，v0.5.1 是 154.80 kB，
涨的是 `tokens.css` 里 7 个 `--c-ws-*` 的明暗两份。

### 3.3 数据与回退

`SCHEMA_VERSION` 未变，无迁移、无新表、无端点改动。`prefs.py` 的迁移只改
`settings.json` 里 `deepseek` 的模型名与四个任务的 `model` 字段，不改数据库。
装回 v0.5.1 完全没问题（旧版会把新模型名当成未知名字，仍可手动改回）。

### 3.4 验收

- 2026-12-04：`npm run lint` 干净 · `npm run build` 4.73 s · `verify_m7` **99/99** ·
  `pytest` **38/38** · `verify_m1`–`m5` 全绿 · `doc_check --strict` 6 项 0 FAIL ·
  `check_contrast` 6 套 × 明暗 × 13 组全达标 · `bump_version --check` 五处 0.5.2。
- 构建后 `grep -rl cairn-demo dist` 为 0、`grep -rl motion-lab dist` 为 0。
- **已知 FAIL（非本次引入）**：`verify_m6` 的「组件/样式里没有写死颜色」仍红，40 处全部在
  HEAD 就存在（`tokens-v05.css` 36、`app-shell-v05.css` 2、`Button.vue` / `SpringButton.vue` 各 1），
  按项目约定只报不修。

### 3.5 tag 与源码对应

`v0.5.2` 指 `9a07363`（版本号那一个提交），与包内 `_build_info.COMMIT` 一致；
发版文档与 README 提交在 tag 之后，不平移 tag。

### 3.6 包内冒烟

`win-unpacked/resources/backend/cairn-backend.exe --port 8811 --data-dir <临时>`（不装 NSIS）：

| 检查 | 结果 |
|---|---|
| `/api/version` | `{"version":"0.5.2","commit":"9a07363","built_at":"2026-12-04T23:59:56+08:00"}` —— 与 tag 一致 |
| `/api/health` | `{"status":"ok","version":"0.5.2"}` |
| `/` | 200 `text/html; charset=utf-8` |
| `/pdf/cmaps/Adobe-GB1-UCS2.bcmap` | 200，33,974 B |
| `/assets/pdf.worker.min-*.mjs` | 200 `text/javascript; charset=utf-8` |
| `/assets/index-CfEh9gEo.js` | 200，629,336 B，与本地 build 同一 hash |
| 新代码在包里 | `grep -c 新建工作区` = 1、`grep -c deepseek-v4-pro` = 1、`grep -c ws-1` = 1 |
| 演示数据残留 | `grep -c cairn-demo` 全为 0 |
| 预览页是否被摇掉 | `grep -c motion-lab` = 0 |

### 3.7 安装包

`Cairn-0.5.2-setup.exe` **184,556,968 B**（184.6 MB），
sha256 `5526a9e1f2a5d859c330179ca5cead65974a8650071fc95d0738d00101025dc8`
（同 Release 附件的 `.sha256`）。
