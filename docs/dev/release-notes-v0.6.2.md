# v0.6.2 · 引用定位，返回不丢回答

> **作用域**：v0.6.2 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-20，按 `发版说明规范.md` 写。

## 1. 标题

`v0.6.2 · 引用定位，返回不丢回答`

## 2. 正文

```text
1. 删掉组件卡重复的体积提示
2. 「导出」统一改叫「学习页」
3. 点笔记引用会定位并高亮原句
4. 返回问答后回答和来源都在
5. 批量整理前先确认条数
6. 复习结算页不再显示剩余题数
7. 手机改标题按钮更好点

升级：设置 → 关于与更新 → 检查更新

数据：数据目录不动，可装回上一版

安装包：Cairn-0.6.2-setup.exe（186.8 MB），更新包 25.0 MB（from 0.6.1 / 0.6.0 各一个），sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

本版包含 v0.6.1 之后的两部分：`5a7474c` 按体验走查的定向修正（20 个前端文件 + `backend/app/routers/knowledge.py`），以及 `645c806` README 改写为用户向说明并替换 v0.6.1 实拍截图。

| 正文点 | 改动 |
|---|---|
| 1 删掉组件卡重复的体积提示 | `settings/DownloadsTab.vue`：未安装卡去掉「下载 xx MB」提示（与卡片元信息的「xx MB」重复且像按钮）；异常态保留「重装一次通常能修」 |
| 2 「导出」统一改叫「学习页」 | 桌面导航 `App.vue`、手机底栏 `ui/MobileTabBar.vue`、路由页名 `router/index.js` 统一「学习页」；设置入口 tooltip 旧的「下载」同步改「组件」 |
| 3 点笔记引用会定位并高亮原句 | `NoteEditor.vue` 新增 `locateNote()`：进入「整理笔记」落到只读预览，按行剥离 Markdown 后匹配标题/正文高亮并滚动；`composables/useFocus.js` 的 `highlightIn()` 支持调用方传入匹配下限（笔记行降至 2 字） |
| 4 返回问答后回答和来源都在 | `Ask.vue` 会话状态补存 `answer / sources / askedQuestion / currentRecord` 等，从引用跳到详情再导航回「检索」时原样恢复，不再只剩空态 |
| 5 批量整理前先确认条数 | `Knowledge.vue` + `Dialog.vue`：新的确认框写明当前筛选下待整理条数、每条耗时与「任务」查看入口；`ItemList.vue` 搜索防抖 200ms + 转环/`aria-busy` + 丢弃过期响应；`CategoryTree.vue` 抽屉底部新增「查看 N 条结果」显式收起（保留分类/标签/工作区叠加） |
| 6 复习结算页不再显示剩余题数 | `Review.vue` 结算态页头改「本轮完成」，隐藏题号/进度条/ETA 与「退出本轮」；`QuizRunner.vue` 交卷题数空格改「5 / 5」；`Practice.vue` 材料搜索输入即本地过滤（Enter 仍走服务端补前 100 条外） |
| 7 手机改标题按钮更好点 | `ItemDetail.vue` / `DetailHeader.vue`：≤899px「改」触控区扩到 44×44，详情四页签等宽铺满（390 宽下 4 项全可见、无横向滚动）；桌面标题独占整行，操作行下移为工具栏 |

其他同批修正（不进正文点）：无标题粘贴占位标题改为前 16 字 + 省略号（`backend/app/routers/knowledge.py` `create_item`）；采集按钮统一「存进知识库」；重新整理统一二次确认（`note_edited` 时说明覆盖手改笔记）；原文命中徽标改中文（关键词/模糊匹配/语义）并剥摘要 Markdown、历史去掉 `tokens`；学习页生成后按钮变「重新生成」；验证码 429 后倒计时并保留后端「N 秒后再试」；关于页首屏只留版本/构建时间/平台/状态，诊断信息收进折叠区并可一键复制。

### 3.2 口径与接口

- 未改接口契约（89 条不变）与数据模型（SCHEMA_VERSION 7 不变）；后端仅改无标题创建的占位标题逻辑。
- 版本号五处 0.6.1 → 0.6.2（`tools/bump_version.py --to 0.6.2`）。
- 提交链：`5a7474c`（UX 定向修正）→ `645c806`（README 重写与截图）→ `5f00a6c`（台账）→ `2614276`（版本 0.6.2 与 README 说明）→ `02dd13d`（README 体积收口，tag 指向）。

### 3.3 验收

- 发版前（2026-12-20，工作树即 `02dd13d`）：`npm run lint` 干净 · `npm run build` 通过（dist 无 `cairn-demo`）· `pytest -q` **58 passed** · `tools/regress.py --only m7` **104/104 PASS** · `tools/doc_check.py --strict` 6 项通过 · `tools/check_motion_tokens.py` 全部断言通过 · `bump_version --check` 五处 0.6.2。
- 包内冒烟（`tmp/smoke062.py`，端口 8877）：`/api/version` = `{"version":"0.6.2","commit":"02dd13d","built_at":"2026-12-20T13:02:41+08:00"}`；`/` 200 且无 `cairn-demo`；css `text/css`、js `application/javascript`、pdf worker mjs `text/javascript`；`/pdf/cmaps/UniGB-UCS2-H.bcmap` 200；包内 `cairn-demo` 0 处。
- 补丁实测（`tmp/verify_patch062.py`）：from 0.6.1 3.2s rc=0、from 0.6.0 3.2s rc=0；均 1724 文件，缺 0 / 多 0 / 仅 `Cairn.exe` 不同；装完 `/api/version` = 0.6.2 / `02dd13d`。

### 3.4 产物

| 文件 | 大小 | sha256 |
|---|---|---|
| `Cairn-0.6.2-setup.exe` | 186,796,959 B（186.8 MB） | `734f916bf186f40fa7c94b30e56dc236de8d085db14dcb63f609a078cce4c661` |
| `Cairn-0.6.2-from-0.6.1-patch.exe` | 24,990,830 B（25.0 MB） | `cf98f6eeacba6ca8cbeb560a6c60b25b085c1c2262973b69b113485977d93a79` |
| `Cairn-0.6.2-from-0.6.0-patch.exe` | 24,992,731 B（25.0 MB） | `66f2ebe1bf8ef25a09998cb1dcaf1799e87a81b8ca2105b84673eef8f00d34cd` |

- Release：<https://github.com/ChenYiming-aaa/Cairn-StudyKB/releases/tag/v0.6.2>（`--latest`，6 附件：三个 exe 与各自 `.sha256`，格式 `hash *文件名\r\n`）。
- tag `v0.6.2`（annotated）指 `02dd13d`，已推送。
