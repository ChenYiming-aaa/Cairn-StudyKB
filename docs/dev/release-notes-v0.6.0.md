# v0.6.0 · 界面重做，阅读能跨设备

> **作用域**：v0.6.0 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-19，按 `发版说明规范.md` 写。

## 1. 标题

`v0.6.0 · 界面重做，阅读能跨设备`

## 2. 正文

```text
1. 去掉横顶栏，改左侧导航轨
2. 手机顶栏收进「更多」菜单
3. 手机各页去掉重复标题与说明
4. 概览改成抽屉，手机贴底
5. 新增账号，阅读记录跨设备
6. 换新图标，答题一屏专注
7. 检索答案与来源分栏

升级：设置 → 关于与更新 → 检查与更新

数据：数据目录不动，可装回上一版

安装包：更新包 25.0 MB（from 0.5.9）/ 25.0 MB（from 0.5.10）/ 完整包 185.7 MB，sha256 见附件

注意：跨设备登录的验证码要先在 .env 配好邮箱，默认只在本机显示
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 去掉横顶栏，改左侧导航轨 | `App.vue` 桌面（≥900px）换成 64px 左侧 `.rail`：品牌标 + 知识库 / 检索 / 导出 / 练习 / 复习 + 底部 今日 / 任务 / 采集 / 账户 / 设置；`--h-topbar` 归 0。图标 v3「石栈学习印记」：`index.html` 46 枚 symbol 重绘，`ui/Icon.vue` 按 18/20/24 光学尺寸定描边；列表 / 详情 / 复习 / 问答按 v0.7 重构（336px 列表 + 700px 正文，筛选收进左侧抽屉，选中行柔底 + 3px 主色条，状态只留例外小圆点）。 |
| 2 手机顶栏收进「更多」菜单 | `App.vue` ≤899px 顶栏只留页名 + 采集（+）+ 更多（⋯）；任务 / 账户 / 设置三项收进带文字的 `.m-more-panel`（44px 行、任务角标、登录圆点；点外部 / 遮罩 / Esc / 切页关闭，Esc 焦点回按钮）。`tmp/e2e-account/flow.py` 手机开账户改为先点「更多」。 |
| 3 手机各页去掉重复标题与说明 | 列表隐藏状态快筛胶囊（状态筛选仍在筛选抽屉，首屏可见行 5 → 7）；仪表盘隐藏页头动作、横幅汇总、脚注与第二句正确率；检索 / 导出 / 复习 / 任务隐藏重复标题或副标题；详情隐藏标签 chip 与工作区下拉；已完成任务隐藏步数与百分比；练习空态补主按钮「选材料出题」。 |
| 4 概览改成抽屉，手机贴底 | `ItemDetail.vue`：总体概览由常驻右栏改为右侧 320px 抽屉（默认关闭，Esc 关闭回焦点，桌面非模态）；≤899px 改贴底抽屉（`left/right/bottom:0`、上沿圆角、最高 86dvh 内滚、抓手 + sticky 标题栏 + 44px 关闭、整屏遮罩、`translateY(100%)→0`）。 |
| 5 新增账号，阅读记录跨设备 | 迁移 v7 追加 `app_user` / `auth_code` / `user_session` / `reading_progress` 四表；8 个端点（验证码 / 注册 / 登录 / 登出 / me / 阅读进度 GET / PUT / sync）；PBKDF2 600k，令牌与验证码只存哈希；单条合并（progress 取大、位置取新）。前端 `useAccount` / `useReading` / `AccountDialog` / `ReadingRecordRow`（两行标题 + 按需展开）；本机进度 250ms 防抖记录、登录取 `sync` 合并，列表底部「加载更多...」游标翻页（每页 10）。 |
| 6 换新图标，答题一屏专注 | `Review.vue` + `QuizRunner.vue`：进度条、680px 题卡、右侧 360px 节奏侧栏、键盘 1–4 / Enter / Esc、按钮「提交答案」；手机一题一屏，底部导航收起只留拉手；`TodayBar` 今日胶囊带待整理 / 待复习 / 连续天数；仪表盘改深绿 hero 双任务卡 + 学习节奏 + 热力图 + 分类分布 + 继续阅读。 |
| 7 检索答案与来源分栏 | `Ask.vue`：答案与来源分开，宽屏右栏 360px 来源证据卡（编号方章、摘录、原文 / 笔记 · 第 N 段、回到原文），回答后两个「接着问」；后端来源补 `position`。 |

### 3.2 口径与接口变更

- 接口契约 81 → 89 条：新增 8 个账号 / 阅读记录端点；`GET /api/knowledge` 列表项补 `summary`（60 字）；`GET /api/tasks` 支持 `status=active` / 逗号多状态与 `offset`，非法状态报 `TASK_BAD_STATUS`；`GET /api/ask/history/{id}` 404 用 `ASK_HISTORY_NOT_FOUND`；全局错误信封统一 `{ error: { code, message, detail } }`。
- 数据库迁移到 v7（`SCHEMA_VERSION=7`），只追加四张表，旧库启动自动迁移；未改名、未删列，可装回 v0.5.10 / v0.5.9。
- 账号只隔离各自的阅读记录，知识库内容仍为单用户共享；验证码默认本机递送（响应带码），对外部署需配 SMTP + HTTPS 反向代理。
- 新增错误码 `ACCOUNT_EXISTS` / `ACCOUNT_BAD_CREDENTIALS` 等，见 `docs/dev/contracts/接口契约.md`。

### 3.3 验收

- 发版前（2026-12-19，工作树即 `100059f`）：`npm run lint` 干净 · `npm run build` 通过（dist 无 `cairn-demo`）· `pytest -q` **58 passed** · `doc_check --strict` 0 FAIL / 0 WARN（6 项通过）· `bump_version --check` 五处 0.6.0。
- 界面与端到端在改版各轮实跑：`verify_m7.py` **104/104** · `tmp/e2e-account/flow.py` **46/46** · `tmp/check-mobile-slim.py` **30/30** · 概览抽屉截图脚本 `tmp/shot-sheet.py` 三档（390×844 / 844×390 / 1440×900）。
- 本轮发版只重跑了 lint / build / pytest / doc_check / bump_version，以及下面的包内冒烟与补丁端到端；其余 verify_* 未在本轮重复。

### 3.4 包内冒烟

`desktop/release-v0.6.0/win-unpacked/resources/backend/cairn-backend.exe --port 8856 --data-dir <临时>`（不装 NSIS）：

| 检查 | 结果 |
|---|---|
| `/api/version` | `{"version":"0.6.0","commit":"100059f","built_at":"2026-12-19T15:37:06+08:00"}` |
| `/` | 200 `text/html; charset=utf-8` |
| `/pdf/cmaps/UniGB-UCS2-H.bcmap` | 200 |
| `/assets/index-BC_7IWD0.css` | 200 `text/css; charset=utf-8` |
| `/assets/index-Bfiu4-0S.js` | 200 `application/javascript` |
| `/assets/pdf.worker.min-CIqJB0yW.mjs` | 200 `text/javascript; charset=utf-8` |
| 包内 `cairn-demo` | 0 处 |

### 3.5 更新包端到端

两份补丁各实测一次（`tmp/verify_patch060.py`）：复制对应旧版本 `win-unpacked` 当已安装目录，跑 `<patch> /S /D=<该目录>`。

| 从 | 装补丁 | 文件数 | 缺 / 多 / 不同 | 装完版本 |
|---|---|---|---|---|
| 0.5.10 | 6.1 s，rc=0 | 1724 | 0 / 0 / 仅 `Cairn.exe` | 0.6.0 / 100059f |
| 0.5.9 | 6.9 s，rc=0 | 1724 | 0 / 0 / 仅 `Cairn.exe` | 0.6.0 / 100059f |

`Cairn.exe` 按设计跳过（只有 PE 版本资源变了）。补丁各含 9 / 8 个变化文件、删 2 个旧前端资源
（`index-BfOI869x.js` / `index-D5yE4Dnu.css` 或 `index-Cd-wtEmO.js` / `index-YF-n_wPS.css`）。

### 3.6 三个包

| 文件 | 体积 | sha256 |
|---|---|---|
| `Cairn-0.6.0-setup.exe` | **185,684,886 B**（185.7 MB） | `33e3741efe8fae0558c5be2e129113b97a8b84730c33b4e4c3ac62c33c60cffc` |
| `Cairn-0.6.0-from-0.5.9-patch.exe` | **24,993,210 B**（25.0 MB） | `ea214fd1f68c588d82ada9ca80507c3ee855b0f216b7611ce2dabb61a99ea2a4` |
| `Cairn-0.6.0-from-0.5.10-patch.exe` | **24,991,905 B**（25.0 MB） | `1ce9893ffa8513d80b1cd2ae3bb7e71fd8f35700e3cd0f83d9a1d1c00397df7c` |

### 3.7 tag 与源码对应

`v0.6.0` 指 `100059f`（README 收口正式发布那个提交；版本号五处 0.6.0 在更早的 `0cbe2da` 已同步）。
打包在提交之后跑，`SOURCE_DATE_EPOCH=1797665826`（取 `100059f` 的提交时间），
包内 `_build_info.COMMIT` 与 tag 一致。发版文档提交在 tag 之后，不平移 tag。

本版相对 v0.5.10 的代码改动：`c038b80`（接口补齐与账号阅读记录同步）、`6941f80`（界面改版与手机精简）、
`3dc5f28`（设计与实施底稿）、`0cbe2da`（版本 0.6.0 与 README）、`100059f`（README 体积收口）。
