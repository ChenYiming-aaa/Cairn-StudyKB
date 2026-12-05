# v0.5.5 · 索引失败不再卡住任务

> **作用域**：v0.5.5 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-05，按 `发版说明规范.md` 写。

## 1. 标题

`v0.5.5 · 索引失败不再卡住任务`

## 2. 正文

```text
1. 建立索引失败会说明原因
2. 失败后五分钟内不再重试
3. 详情页文字不再贴到边缘
4. 摘要区改成独立纸面

升级：设置 → 关于 → 检查更新

数据：数据目录不动，可装回上一版

安装包：Cairn-0.5.5-setup.exe（186.7 MB），sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 建立索引失败会说明原因 | **口径变化**：`index_embed` 拿不到向量模型时原来退化成「跳过」（`skipped=model_...`，用户只看到检索悄悄只剩全文），现在判 `failed`、`error_code=EMBED_MODEL_UNAVAILABLE`，任务中心可重试。失败原因分三种：连不上下载源、源返回非 200（如 429 限流）、下载超过 180 s。 |
| 2 失败后五分钟内不再重试 | 失败后冷却 300 s：`embedder.schedule()` 在冷却期内直接返回 `None`（不派新任务，任务中心不会刷一片红），手动点「重试」仍会真去试一次。并发时只允许一个线程下载，其余等它；它失败，等待方立刻跟着失败，不再各自撞一遍。 |
| 3 详情页文字不再贴到边缘 | `.pane` 底色在 v0.5 兼容层换成 `--c-surface-1`，但内边距还是 `16px 8px 24px 0`（左 0、右 8）→ 正文压在纸面左边线上，比上方页签还靠左 20 px。改成左右同 `--space-5`(20px)、上 16 下 24。 |
| 4 摘要区改成独立纸面 | `.pane` 补 `border-radius: var(--radius-md)` + `--shadow-sm`，页签去掉通栏下边线（否则线会横穿两个圆角缺口），纸面浮成独立一层。`.detail-tabs` 原来一直是死规则（`AnimatedTabs` 根节点不继承父 scope id），改成 `.detail :deep(.detail-tabs)` 才真生效，连没生效的 `margin-top: 16px` 一起活了。 |

### 3.2 口径与文档同步

- 新增任务错误码 `EMBED_MODEL_UNAVAILABLE`（`embedder.EmbedModelError`，形状同 `FetchError`：`code` / `message` / `detail`）。
- 下载前探测下载源的模型元信息（`{HF_ENDPOINT}` 下的 `api/models/<仓库名>`），4 s 上限、不重试；探通才去拉那 90 MB。
- 下载放 daemon 线程，`join(180)` 设总时限 —— hub 客户端没有「总共最多多久」的旋钮，只能从外面掐。
- `HF_HUB_DOWNLOAD_TIMEOUT` / `HF_HUB_ETAG_TIMEOUT` 由 10 s 收到 6 s（写环境变量 + 改 `huggingface_hub.constants`，因为它在 import 时就读成常量了）。
- M3 里程碑文档 §6.2 补了这条口径；`reset_for_tests()` 一并清冷却位。
- 新增单测 `backend/tests/test_embedder.py` 4 条（源连不上当场失败、冷却期不探源不派任务、429 给出可读原因、模型已在本地就不探源），全部打桩不碰网络。

### 3.3 体积变化

主包 `index-BH6KjGVZ.js` **631.67 kB（gzip 221.72 kB）**，与 v0.5.4 同尺寸（这一版没动 JS）；
css `index-D_9RYoGU.css` **165.50 kB（gzip 24.72 kB）**，v0.5.4 是 165.39 kB，+0.11 kB 即详情页那几条规则。

### 3.4 数据与回退

`SCHEMA_VERSION` 未变（仍 6），无迁移、无新表、无端点增删。装回 v0.5.4 无障碍。

### 3.5 验收

- `pytest` **42/42**（原 38 + 新增 4）· `verify_m1` **56/56** · `verify_m2` **118/118** ·
  `verify_m3` **61/61** · `verify_m4` **78/78** · `verify_m8` **110/110** ·
  `verify_m10` **151/151** · `verify_pool` **23/23** · `verify_backup` **33/33** ·
  `doc_check --strict` 6 项 0 FAIL · `bump_version --check` 五处 0.5.5。
- **`verify_m2` 从 116/118 回到 118/118**：v0.5.4 那两条「force → replaced」「正文已替换」正是被
  卡住的 `index_embed` 饿出来的（3 个 worker 被三条下载中的任务占满）。这一版失败得快，
  队列不再堵，同一个脚本同样的网络下全绿。
- 模拟验证（`tmp/probe_embed.py`，`HF_ENDPOINT` 指向不通的地址）：`run()` 2.1 s 抛错，
  `code=EMBED_MODEL_UNAVAILABLE`；随后派的任务落库为 `failed`，`schedule()` 在冷却期返回 `None`。
- m6 / m7 / m11 在样式那次修复（`d6f31a9`）已验 85 / 99 / 61；本轮只动后端与文档，未重跑。
  `verify_m9`（307 条，单跑约 2036 s）本轮未重跑 —— 它不碰向量模型，改动与它无关。

### 3.6 tag 与源码对应

`v0.5.5` 指 `8964fea`（`chore: v0.5.5`），与包内 `_build_info.COMMIT` 一致；
发版文档与 README 提交在 tag 之后，不平移 tag。

### 3.7 包内冒烟

`win-unpacked/resources/backend/cairn-backend.exe --port 8813 --data-dir <临时>`（不装 NSIS）：

| 检查 | 结果 |
|---|---|
| `/api/version` | `{"version":"0.5.5","commit":"8964fea","built_at":"2026-12-05T15:26:59+08:00"}` —— 与 tag 一致 |
| `/` | 200，9,835 B |
| `/pdf/cmaps/UniGB-UCS2-H.bcmap` | 200，43,366 B（**必须带 `.bcmap`**，不带是 404） |
| `/assets/pdf.worker.min-CIqJB0yW.mjs` | 200 `text/javascript; charset=utf-8`，1,271,915 B |
| 包内 `web/demo/` | 17 个静态文件（`public/demo` 无条件拷，与 v0.5.3 / v0.5.4 相同）；bundle 内 `cairn-demo` 计数 0 |

**踩到的坑（记住）**：`desktop/package.json` 的 `extraResources` 取的是
`../backend/build/dist/cairn-backend`，而 pyinstaller 是在 `backend/` 下跑的。
这次误传 `--distpath ../build/dist` 打到了仓库根目录，electron-builder 照样把**上一个版本**的旧 exe
装了进来 —— 包内 `/api/version` 仍报 0.5.4 / 7cea516，而构建日志一片绿。
判据：装包前先看 `backend/build/dist/cairn-backend/cairn-backend.exe` 的时间戳，
或者直接跑这个 exe 打 `/api/version`。装完包再验一次也不算多余。

### 3.8 安装包

`Cairn-0.5.5-setup.exe` **186,719,460 B**（186.7 MB），
sha256 `66d3bfe3dde659d0164baedc19875089d5941862b71f7d802ae1e888ab9bcbe2`
（同 Release 附件的 `.sha256`）。

比 v0.5.4 大了 2.2 MB（184.6 → 186.7），不是新增依赖，是这次多收了几个模块：
包内 `resources/backend` 从 1,485 个文件变成 1,494 个，多出的是
`safetensors/_safetensors_rust.pyd`（735 KB）、`tqdm` 的 dist-info（约 60 KB）等，
`cairn-backend.exe` 本体也从 22.6 MB 长到 24.5 MB。原因是新增的
`from huggingface_hub import constants`（用来把读超时从 10 s 收到 6 s）让 PyInstaller
把 `huggingface_hub → safetensors → tqdm` 这条链也收进了分析，而 v0.5.4 那次的产物里没有。
功能一致，只是包大了一点。
