# v0.5.4 · 标题不再截到半个词

> **作用域**：v0.5.4 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-05，按 `发版说明规范.md` 写。

## 1. 标题

`v0.5.4 · 标题不再截到半个词`

## 2. 正文

```text
1. 标题改按显示宽度算
2. 原文角标标明页数或段数
3. 学习页打开就有最近一份
4. 采集被拦会自动重试一次
5. 采集失败留下真实原因
6. 修好标题截在半个词上

升级：设置 → 关于 → 检查更新

数据：数据目录不动，可装回上一版

安装包：Cairn-0.5.4-setup.exe（184.6 MB），sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 标题改按显示宽度算 | **口径变化**。原来用 `len()` 数字符：`苹果iPod touch停产与大疆发布新品速览` 是 13 汉字 + 9 个英文字符，模型按 prompt 的「≤20 个汉字」交的是合格答案，`len()` 数成 22 → 被截。现在按显示宽度算（汉字 1、英文 0.5，上限 40 半角单位），四处同一口径：`schemas.half_width` / `clean_title`、PATCH 校验、工作区名、前端 `utils/format.halfWidth`。超长时先退到标点（退让 ≤6 汉字宽），再丢掉被切断的英文整词。 |
| 2 原文角标标明页数或段数 | 原来只按空行切段。三条真实内容的空行数**都是 0**（PDF 抽取、维基、公众号正文都是单换行连接）→ 段数恒为 1，页签角标永远显示 1，页内导航没有意义。现在分两路：有分页原件（`item.file.page_count > 1`）标页数，否则按空行切、无空行按单换行切。实测 arXiv 1706.03762 显示 15 页、中文维基「光合作用」显示 100 段。`page_count` 后端本来就返回，只是前端没用它。 |
| 3 学习页打开就有最近一份 | `current` 只在历史抽屉里点选时赋值，直接进页面时是 `null` → 主区域写「还没有生成」，右上角却写「历史 1」。现在 `loadHistory()` 在 `current` 为空时接管最新一份。 |
| 4 采集被拦会自动重试一次 | 只对 `FETCH_BROWSER_UNAVAILABLE` 重试，间隔 0.6 s。真机复现那幕：`httpx → 429 (robot policy)` → 降级浏览器第 1 次 `net::ERR_CONNECTION_RESET` → 第 2 次成功拿到 7,118 字。修复前用户看到的是「去装 Edge/Chrome」然后失败。**代价**：首次采集从约 4 s 变约 14 s；真没装浏览器时也多等两三秒。 |
| 5 采集失败留下真实原因 | 降级失败时把 `detail` 写进 `log.warning`。原来只有一句对外文案，分不清「没装浏览器 / 组件崩了 / 页面打不开」。 |
| 6 修好标题截在半个词上 | 即第 1 条的用户可见面：`Comprehensive Evaluation of Transformer-Based Neural Machine Translation Architectures` 不再变成 `…Transfor`；模型给的口径内标题不再被砍尾巴。编辑器计数同步改宽度显示（`18/20`），`maxlength` 取消（宽度不是字符数，靠校验拦）。 |

### 3.2 口径与文档同步

- `MAX_TITLE = 20` 的语义从「字符数」改为「20 个汉字宽」，值不变。
- 契约文档两处、`verify_m1`（标题断言改用 `half_width`）、`verify_m9`（工作区名 21 字母 → 21 汉字）同步。
- PATCH `/api/knowledge/{id}` 与 `/api/workspaces`：22 字符的中英混排标题现在 200，21 个纯汉字仍 422。

### 3.3 体积变化

主包 `index-DpekQvss.js` **631.67 kB（gzip 221.72 kB）**，v0.5.3 是 630.38 kB（gzip 219.65 kB），
+1.3 kB；css **165.39 kB（gzip 24.71 kB）**，v0.5.3 是 163.87 kB，+1.5 kB。都是标题编辑器与原文计量的新代码。

### 3.4 数据与回退

`SCHEMA_VERSION` 未变（仍 6），无迁移、无新表；端点只放宽了标题校验，没有删除或改名。装回 v0.5.3 无障碍。

### 3.5 验收

- `pytest` **38/38** · `verify_m1` **56/56** · `verify_m4` **78/78** · `verify_m6` **85/85** ·
  `verify_m7` **99/99** · `verify_m9` **307/307** · `verify_m10` **151/151** · `verify_m11` **61/61** ·
  `verify_pool` **23/23** · `verify_backup` **33/33** · `doc_check --strict` 6 项 0 FAIL ·
  `lint` 干净 · `bump_version --check` 五处 0.5.4。
- `verify_m2` **116/118** —— 失败的 `force → replaced=true` 与「正文已替换」是**环境**问题，不是这一版引入的：
  force 重抓会排 `index_embed`，本轮临时数据目录里没有向量模型，要去 hf-mirror 下载，而该源当前限流
  （`read operation timed out` + egress 超额提示），任务卡满 120 s 超时、`output_json` 为空。
  用 `git worktree` 检出 **v0.5.3 在同样的网络条件下复跑，同样 116/118、同样这两条**，
  而 13:22 网络尚可时 v0.5.3 是 118/118。**待办**：`index_embed` 在拿不到模型时应当快速失败而不是把队列堵住。
- 真实材料走查（`tmp/e2e/data`，3 条真实内容 / 5 题 / 15 次作答 / 1 份学习页）：`tmp/verify_fixes.py` 12 项全 PASS，控制台 0 error。
- 构建后 `grep -rl cairn-demo dist` 为 0、`grep -rl motion-lab dist` 为 0。

### 3.6 tag 与源码对应

`v0.5.4` 指 `7cea516`（版本号那一个提交），与包内 `_build_info.COMMIT` 一致；
发版文档与 README 提交在 tag 之后，不平移 tag。

### 3.7 包内冒烟

`win-unpacked/resources/backend/cairn-backend.exe --port 8812 --data-dir <临时>`（不装 NSIS）：

| 检查 | 结果 |
|---|---|
| `/api/version` | `{"version":"0.5.4","commit":"7cea516","built_at":"2026-12-05T13:04:10+08:00"}` —— 与 tag 一致 |
| `/api/health` | 200 |
| `/` | 200，9,835 B |
| `/pdf/cmaps/UniGB-UCS2-H.bcmap` | 200，43,366 B（包内 `web/pdf/cmaps` 共 169 个） |
| `/assets/pdf.worker.min-CIqJB0yW.mjs` | 200 `text/javascript; charset=utf-8`，1,271,915 B |
| `/assets/index-DpekQvss.js` | 200 `application/javascript`，631,673 B，与本地 build 同一 hash |

### 3.8 安装包

`Cairn-0.5.4-setup.exe` **184,559,992 B**（184.6 MB），
sha256 `948b0b791c9594787262d621e47c67b0737a60cd0c15fe9f6c51cee7b0be846d`
（同 Release 附件的 `.sha256`）。
