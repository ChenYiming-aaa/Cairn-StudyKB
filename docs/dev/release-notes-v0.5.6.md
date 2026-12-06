# v0.5.6 · 更新只下变化的文件

> **作用域**：v0.5.6 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-06，按 `发版说明规范.md` 写。

## 1. 标题

`v0.5.6 · 更新只下变化的文件`

## 2. 正文

```text
1. 升级只下载变化的文件
2. 更新包压到 25 MB
3. 下载完关掉不会丢
4. 校验按包名对号
5. 装完直接回到应用

升级：设置 → 关于 → 检查更新

数据：数据目录不动，可装回上一版

安装包：更新包 24.9 MB / 完整包 186.7 MB，sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 升级只下载变化的文件 | **口径变化**：Release 现在同时挂 `Cairn-<新>-from-<旧>-patch.exe`，客户端优先下它。`updater.check()` 只认 `from` 等于**自己这一版**的更新包（`patchFor`），对不上就退回完整包 —— 更新包只写变化的文件，套错版本会拼出一个没人测过的混合体。 |
| 2 更新包压到 25 MB | 生成器 `tools/make_patch.py`：逐文件比 sha256，变了的写进去、只在旧版存在的删掉。v0.5.5 → v0.5.6 是 **24.9 MB**（完整包 186.7 MB，省 87%）。这 24.9 MB 里 24.5 MB 是后端的 `cairn-backend.exe`；壳的 `Cairn.exe`（250 MB）按 4 KB 块差异比例跳过（只有 2/60995 块不同，全是 PE 版本资源）。 |
| 3 下载完关掉不会丢 | 上一条 Release 之后修的（`a682ed5`，未进 v0.5.5）：安装包原本存 `%TEMP%\cairn-update`，启动清理又按「10 分钟前」一刀切 → 下完关掉、过一会儿再开就没了。现在存 `<userData>/updates` + `update-state.json` 记录，启动 `restore()` 读回，关于页直接进「打开安装程序」。 |
| 4 校验按包名对号 | 原来取 Release 里「第一个 `.sha256`」。一个 Release 挂两个包时可能拿到另一个包的哈希 → 下载明明成功却报「校验不通过」，还把好文件删了。改成 `<包名>.sha256` 精确匹配（`shaFor`）。 |
| 5 装完直接回到应用 | 更新包没有欢迎页（只写十来个文件，多一次「下一步」纯属折腾）：安装页 → 完成页，默认勾着「运行 Cairn」。完整包仍是辅助式安装器，不加 `/S`。 |

### 3.2 口径与文档同步

- 新增 `tools/make_patch.py`（发版时跑，不进包）；`make_patch` 的思路与限制写进
  `M8-体积与更新.md` §4.5，发版步骤写进 `运行与打包.md` §打安装包。
- `desktop/updater.js`：`check()` 返回多了 `kind`（`patch` / `full`）与 `fullSize`；
  `downloadedFile()` 改成 `downloaded()`，返回 `{file, kind, version}`。
- `desktop/main.js`：安装更新包时带 `/D=<当前 exe 所在目录>`，并用
  `windowsVerbatimArguments: true` 原样透传（NSIS 的 `/D=` 一旦被加引号就不认）。
- `cairn-backend.spec` 认 `SOURCE_DATE_EPOCH`（`c5a0f32`）：同一份源码 + 同一个值连打两次，
  `cairn-backend.exe` 逐字节相同。这是差分能省下 24 MB 的前提。
- `verify_m8` 从 115 加到 126：补了「选包分支真跑一遍」（假 electron 模块 + 假
  `net.request`），三条断言分别验「有对的更新包就用、from 对不上退回、只有完整包时用完整包」。

### 3.3 体积变化

主包 `index-5wJsKPI2.js` **632,831 B（632.83 kB / gzip 222.11 kB）**，v0.5.5 是 631.67 kB，
+1.16 kB 是更新器那几行；css `index-BOCsVRW3.css` **165,495 B（165.50 kB）**，与 v0.5.5 同尺寸。

### 3.4 数据与回退

`SCHEMA_VERSION` 未变（仍 6），无迁移、无新表、无端点增删。装回 v0.5.5 无障碍。

**更新包的已知限制**（不打算在这一版解决，`M8 §4.5` 记了）：卸载信息里的版本号仍是旧的
（更新包没重跑 NSIS 的注册表写入，卸载/重装都不受影响）；没有回滚（中途失败重跑完整包即可）；
只对「上一版 → 这一版」有效，跨两版升级拿不到更新包。

### 3.5 验收

- `pytest` **42/42** · `verify_m8` **126/126** · `verify_m4` **78/78** · `verify_m10` **151/151** ·
  `verify_pool` **23/23** · `verify_backup` **33/33** · `doc_check --strict` 0 FAIL ·
  `bump_version --check` 五处 0.5.6。
- **更新包端到端（`tmp/probe_patch_e2e.py`，9/9）**：把完整的 `release-v0.5.5/win-unpacked`
  复制成「已安装目录」（路径故意带空格，验 `/D=` 的原样透传），跑更新包 **4.3 s**，然后整棵树
  对账 —— 1723 个文件清单一致、其中 1722 个逐字节一致，`Cairn.exe` 是唯一差异（按设计跳过，
  且确认仍是 v0.5.5 那份没被覆盖），v0.5.5 独有的两个旧 `index-*.js/css` 已删；更新后的后端
  起在 8821 端口报 `{"version":"0.5.6","commit":"82e760a"}`。
- 假安装目录上的窄测（`tmp/probe_patch_v2.py`，7/7）先跑过一遍，用的是 v0.5.4 → v0.5.5 的包。
- 本轮没动后端业务代码，`verify_m1` / `m2` / `m3` / `m6` / `m7` / `m9` / `m11` 未重跑
  （m2 上一轮 118/118，m9 单跑 307/307）。

### 3.6 tag 与源码对应

`v0.5.6` 指 `82e760a`（`chore: v0.5.6`），与包内 `_build_info.COMMIT` 一致；
发版文档与 README 提交在 tag 之后，不平移 tag。

本版包含四个提交：`a682ed5`（重启后还认得下好的包）、`c5a0f32`（可复现打包）、
`facadcc`（增量更新包）、`82e760a`（版本号）。

### 3.7 包内冒烟

`win-unpacked/resources/backend/cairn-backend.exe --port 8831 --data-dir <临时>`（不装 NSIS）：

| 检查 | 结果 |
|---|---|
| `/api/version` | `{"version":"0.5.6","commit":"82e760a","built_at":"2026-12-06T10:05:22+08:00"}` —— 与 tag 一致 |
| `/` | 200，9,835 B |
| `/pdf/cmaps/UniGB-UCS2-H.bcmap` | 200，43,366 B（**必须带 `.bcmap`**，不带是 404） |
| `/assets/pdf.worker.min-CIqJB0yW.mjs` | 200 `text/javascript; charset=utf-8`，1,271,915 B |
| `/assets/index-5wJsKPI2.js` | 200 `application/javascript`，632,831 B |

`built_at` 现在是提交时间而不是构建时间 —— 因为构建带了 `SOURCE_DATE_EPOCH`
（`git log -1 --format=%ct`），这样同一份源码才能复现同一个二进制。

### 3.8 两个包

| 文件 | 体积 | sha256 |
|---|---|---|
| `Cairn-0.5.6-setup.exe` | **186,722,330 B**（186.7 MB） | `a9b9d14c801715e43530f737fdf56821fd76598ae54da1225c1d1552b53da254` |
| `Cairn-0.5.6-from-0.5.5-patch.exe` | **24,920,787 B**（24.9 MB） | `8df76c5de0e27d38e775a7624913f9ea2a626dfea4e6f57083bb554fd1cdf66d` |

更新包只含 6 个文件：`resources/app.asar`、`resources/backend/cairn-backend.exe`、
`resources/backend/_internal/base_library.zip`、`resources/web/index.html`、
`resources/web/assets/index-5wJsKPI2.js`、`.../index-BOCsVRW3.css`；删掉 2 个旧资源。

后两个后端文件在这版会变，是因为 v0.5.5 那次打包没有固定时间戳。**从这一版起**，
后端源码没改的版本里它们不会再变，更新包会掉到 1 MB 出头。
