# v0.5.10 · 批量处理，手机端成形

> **作用域**：v0.5.10 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-16，按 `发版说明规范.md` 写。

## 1. 标题

`v0.5.10 · 批量处理，手机端成形`

## 2. 正文

```text
1. 总体概览挪到右侧单独一栏
2. 设置与更新换成控制台外观
3. 手机端补底栏与横屏双栏
4. 手机端设置重做成一屏
5. 错题、任务、历史能批量处理
6. 内容列表能打包下载与删除
7. 练习可一次选多条材料

升级：设置 → 关于与更新 → 检查与更新

数据：数据目录不动，可装回上一版

安装包：更新包 25.0 MB（from 0.5.8）/ 24.9 MB（from 0.5.9）/ 完整包 186.7 MB，sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 总体概览挪到右侧单独一栏 | `Knowledge.vue` 详情页改两栏：宽栏概览固定 216px 在右，正文拿剩余；`.detail-col` 声明容器查询，窄栏按 `minmax(0, 44%)`（手机 34%）退回单栏；取消概览默认收起；`StatTile` 加 `compact`。 |
| 2 设置与更新换成控制台外观 | 新增 `styles/tactical.css`（`.tac` 作用域，切角面板 / 等宽小标签 / 横向页签 / 状态卡），`--tac-*` 全部从 `--c-*` 派生，浅深色与六套配色照常生效；新增 `settings/UpdateDialog.vue` 独立更新弹窗（检查/下载/校验/安装步骤/失败态）；四个页签与 `SettingsDialog` 同步换肤；`tools/e2e_update.py` 选择器改到 `.update-dialog`。 |
| 3 手机端补底栏与横屏双栏 | `ui/MobileTabBar.vue`（底栏 65px）、`composables/useMobile.js`、`useImmersive.js`（答题三态）、`styles/mobile.css`；练习页横屏操作面包进 `.q-side`、grid 只挂 `.runner.is-answer`；字号默认按设备最短边判定；页面转场去掉 `mode="out-in"`，离场页绝对定位重叠淡化（落定 484ms → 251ms）。 |
| 4 手机端设置重做成一屏 | 标题与关闭收进顶栏一行，页签改可横滑下划线，正文吃掉剩余高度；配色卡手机三列改两列；全站按钮中文不再被裁 1–2px；路径不再 `break-all`，改分隔符后插 `<wbr>`；模型卡折叠开关改真按钮（44px 可点面积、`aria-expanded`）。 |
| 5 错题、任务、历史能批量处理 | `list/BulkTray.vue` 通用批量条；复习页错题本/待人工判断勾选批量判对错，任务中心失败组批量重试，学习页历史抽屉支持多选；后端新增 `POST /api/review/bulk/result`、`POST /api/tasks/bulk/retry`。 |
| 6 内容列表能打包下载与删除 | 后端新增 `GET /api/html/bulk/file`（zip，同名加 `(2)`，保留扩展名前的点）与 `POST /api/html/bulk/delete`；前端批量条补打包下载与二次确认删除，没删成的留在勾选里。 |
| 7 练习可一次选多条材料 | `Practice.vue` 多选材料（上限 5），逐条串行调 `/api/quiz/generate` 汇总题组（并发会抢模型额度）；刷新后恢复勾选；试卷类型在多选下禁用。 |

### 3.2 口径与接口变更

- 接口契约新增四条批量端点（登记数 77 → 81）；一律声明在 `/{id}` 那批之前，避免 `/bulk/xxx` 被 `item_id="bulk"` 接走。
- 批量接口统一「一条失败不影响其余」：返回带 `missing` / `failed`，空选择报 `EMPTY_SELECTION`。
- 设置窗口与更新弹窗的文案：页签名 `关于与更新`、主按钮 `检查与更新`，README 升级路径同步。
- 没有数据库表结构变更，无迁移；数据目录不动，可装回 v0.5.8 / v0.5.9。

### 3.3 验收

- 发版前（2026-12-16，源码 `1fc520f`）：`npm run lint` 干净 · `npm run build` 通过（dist 无 `cairn-demo`）· `verify_m7` **99/99** · `doc_check --strict` 0 FAIL / 0 WARN · `bump_version --check` 五处 0.5.10。
- GitHub CI 在 `539dd0b` 与 `1fc520f` 两个提交上均绿（front / docs / backend）。
- 界面的设置四页签与更新弹窗各状态另行在 1280 / 960 / 390 三档扫描过：无文字截断、无横向溢出；更新弹窗 Esc 只关自身。该项在改版当天（`539dd0b`）跑过，发版前未重复。

### 3.4 包内冒烟

`release-v0.5.10/win-unpacked/resources/backend/cairn-backend.exe --port 8846 --data-dir <临时>`（不装 NSIS）：

| 检查 | 结果 |
|---|---|
| `/api/version` | `{"version":"0.5.10","commit":"1fc520f","built_at":"2026-12-16T13:12:09+08:00"}` |
| `/` | 200 `text/html; charset=utf-8` |
| `/pdf/cmaps/UniGB-UCS2-H.bcmap` | 200 |
| `/assets/pdf.worker.min-CIqJB0yW.mjs` | 200 `text/javascript; charset=utf-8` |
| `/assets/index-YF-n_wPS.css` | 200 `text/css; charset=utf-8` |
| `/assets/index-Cd-wtEmO.js` | 200 `application/javascript` |
| 包内 `cairn-demo` | 0 处 |

### 3.5 更新包端到端

两份补丁各实测一次：复制对应旧版本 `win-unpacked` 当已安装目录，跑 `<patch> /S /D=<该目录>`。

| 从 | 装补丁 | 文件数 | 缺 / 多 / 不同 | 装完版本 |
|---|---|---|---|---|
| 0.5.8 | 3.2 s，rc=0 | 1723 | 0 / 0 / 仅 `Cairn.exe` | 0.5.10 / 1fc520f |
| 0.5.9 | 3.0 s，rc=0 | 1723 | 0 / 0 / 仅 `Cairn.exe` | 0.5.10 / 1fc520f |

`Cairn.exe` 按设计跳过（只有 PE 版本资源变了）。补丁各含 7 个变化文件、删 2 个旧前端资源
（`index-BJxD4kkZ.js` / `index-DJP75wtK.css` 或 `index-BfOI869x.js` / `index-D5yE4Dnu.css`）。

### 3.6 三个包

| 文件 | 体积 | sha256 |
|---|---|---|
| `Cairn-0.5.10-setup.exe` | **186,748,693 B**（186.7 MB） | `23a4f52a9820801ecc15224f551d3f4cb2070a79db70b5c9f74b4296bfb1a4de` |
| `Cairn-0.5.10-from-0.5.8-patch.exe` | **24,950,452 B**（25.0 MB） | `f1c1c82e10d2084ff1e10154d77a9d304cac2b9a30a4e0b8d6b849b8802a0e66` |
| `Cairn-0.5.10-from-0.5.9-patch.exe` | **24,949,670 B**（24.9 MB） | `a039d9d406da43bb67853ce9e1e83387a54cd42ba50858869b74ec7b3d594cea` |

### 3.7 tag 与源码对应

`v0.5.10` 指 `1fc520f`（README 收口正式发布那个提交；版本号五处 0.5.10 在更早的 `6565df3` 已同步）。
打包在提交之后跑，`SOURCE_DATE_EPOCH=1797397929`（取 `1fc520f` 的提交时间），
包内 `_build_info.COMMIT` 与 tag 一致。发版文档提交在 tag 之后，不平移 tag。

本版相对 v0.5.9 的代码改动：`5f6e922`（手机端外壳与转场）、`4b38dd4`（手机设置与批量下载删除）、
`bb4f682`（四个批量端点）、`c542d51`（总体概览成栏）、`61d1da9`（批量处理界面）、
`539dd0b`（设置与更新控制台外观）、`6565df3`（版本 0.5.10）、`1fc520f`（README）。
