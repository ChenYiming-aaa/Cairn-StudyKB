# v0.5.0 · 界面降密度，立焦点

> **作用域**：v0.5.0 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-03，按 `发版说明规范.md` 写。

## 1. 标题

`v0.5.0 · 界面降密度，立焦点`

## 2. 正文

```text
1. 去掉列表常驻徽标
2. 今日条只留一行数字
3. 左栏标签改纯文字
4. 详情概览按状态折叠
5. 列表增删带过渡
6. 修好工作区重复高亮

升级：设置 → 关于 → 检查更新

数据：数据目录不动，可装回上一版

安装包：Cairn-0.5.0-setup.exe（184.5 MB），sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 去掉列表常驻徽标 | `components/list/ItemRow.vue` 只渲染三种需要动手的状态（待整理 / 整理中 / 失败），`ready` 不再出徽标；状态→徽标的映射仍走 `utils/status.js`，详情页头的徽标不动。同时删掉行内的**工作区 chip**——窄栏里必被截断，归属信息留在详情页的下拉里。标题 `--fs-lg`（15px 实际读数）、元信息 `--fs-md`，行间距 `2px → 4px`，一屏从 11 行降到 8–9 行。 |
| 2 今日条只留一行数字 | `components/TodayBar.vue` 去掉三颗胶囊底板与分隔点，改成「大数字 + 小单位」，底色与内容区同为 `--c-bg-0`，只用一条下边框与列表分隔。`aria-label` 保留原措辞（m7 靠它取数）。 |
| 3 左栏标签改纯文字 | `filters/TagCloud.vue`：`.chip` 去描边与圆角，选中态改成主色文字 + 字重，不再整块底色；`filters/CategorySection.vue` 的「更多」按钮同步去框。`CategoryTree.vue` 的搜索区与滚动区上下内边距各加一档。 |
| 4 详情概览按状态折叠 | `detail/InsightPanel.vue` 新增 `defaultCollapsed` prop，`ItemDetail.vue` 按 `item.status === 'ready'` 传值：已整理默认收起（只剩标题行 + `N/M 步已完成` + 进度细条），待整理默认展开。`ItemDetail.vue` 的 `.detail` 内边距 `space-4/space-6` → `space-5/space-7`，空态改为上对齐（原来垂直居中，窗口一矮就顶到页头）。 |
| 5 列表增删带过渡 | 新增依赖 `motion-v`（详情换内容的进场）与 `@formkit/auto-animate`（列表增删 / 筛选重排的高度过渡）。桥在 `utils/motion.js`：`motionTransition()` / `autoAnimateOptions()` **读** `--dur-*` 与 `--ease-out`，不在 JS 里另立数值；`prefers-reduced-motion` 时返回 `duration: 0`（不是 1ms —— 1ms 的位移视觉上仍是跳一下）。 |
| 6 修好工作区重复高亮 | `filters/WorkspaceRow.vue` 的选中判定原来只看 `key` 相同，`all` 与「当前工作区」会同时点亮；改成与 `CategorySection` 一致的单选口径。 |

### 3.2 体积变化（比预估大，如实记录）

主包 `index-*.js` 从 **440.94 kB（gzip 155 kB）** 涨到 **606.24 kB（gzip 211.68 kB）**，
+165 kB / +56 kB gzip。原先估的是「约 20 kB gzip」，偏低 —— `motion-v` 的运行时比预期重，
而这一版只用了它一处进场。安装包只涨 **48,366 B**（184,499,129 → 184,547,495），
因为 NSIS 压缩后前端占比很小，用户实际下载量几乎不变。

后续若要收回这 56 kB：把 `ItemDetail.vue` 那一处 `motion.div` 换回 CSS 动画（`--dur-enter` 已够用），
删掉 `motion-v`，只留 `@formkit/auto-animate`（约 2 kB）。**这一版没做**，因为已进入发版流程，
且视觉效果需要保留。

### 3.3 数据与回退

`SCHEMA_VERSION` 仍是 **6**，无迁移、无新表、无端点改动 —— 这一版只有前端与两个前端依赖。
装回 v0.4.0 完全没问题，所以固定短句写「可装回上一版」。

`frontend/package.json` 新增两条 `dependencies`：`motion-v@^1.x`、`@formkit/auto-animate@^0.9.x`。
`frontend/dist` 已确认是正式包（`grep -r cairn-demo dist` 为空）。

### 3.4 验收

- 本机 2026-12-03：`verify_m7` **99/99** · `verify_m11` **61/61** · `pytest` **38/38** ·
  `check_motion_tokens` 全过 · `doc_check --strict` 0 FAIL / 0 WARN · `bump_version --check` 五处 0.5.0。
- 前端 `npm run lint` 干净，`npm run build` 3.99 s（主包 606.24 kB / gzip 211.68 kB，
  css 154.59 kB / gzip 23.31 kB），构建后无演示数据残留。
- 安装包 `Cairn-0.5.0-setup.exe` **184,547,495 B**（184.5 MB），
  sha256 `7fb1cd70de9e979444a3eaa85d4d3cb9be72f078a7fc3d75c3239f99d0183d5e`（同 Release 附件的 `.sha256`）。
- 包内冒烟（`win-unpacked/resources/backend/cairn-backend.exe --port 8801`）：
  `/api/version` 回 `0.5.0 / b572a20 / 2026-12-03T12:32:52+08:00`、`/` 200 `text/html`、
  `/pdf/cmaps/Adobe-GB1-UCS2.bcmap` 200（33,974 B）、`assets/pdf.worker.min-*.mjs` 为 `text/javascript`、
  `/api/health` ok、`/api/stats/mastery/99999` 404。
- 视觉走查：1440 宽 / 960 窄窗 / 深色三套截图各拍一遍，`docs/images/01-knowledge.png` 与
  `02-item-detail.png` 已由 `verify_m7 --shots` 重拍。

### 3.5 tag 与源码对应

`v0.5.0` 指 `b572a20`（只有版本号那一个提交），与包内 `_build_info.COMMIT` 一致；
发版文档与 README 提交在 tag 之后，不平移 tag。
