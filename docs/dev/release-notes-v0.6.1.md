# v0.6.1 · 设置窗口重做，左栏分组

> **作用域**：v0.6.1 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-19，按 `发版说明规范.md` 写。

## 1. 标题

`v0.6.1 · 设置窗口重做，左栏分组`

## 2. 正文

```text
1. 设置窗口改成左栏分组导航
2. 「下载」页签改名「组件」
3. 组件卡与下载源改成两列
4. 更新弹窗改成 460 宽卡片
5. 手机页签改胶囊，横向滑动
6. 新增 Ctrl + , 打开设置

升级：设置 → 关于与更新 → 检查更新

数据：数据目录不动，可装回上一版

安装包：更新包 25.0 MB（from 0.6.0 / 0.5.10 各一个）/ 完整包 186.8 MB，sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 设置窗口改成左栏分组导航 | `SettingsDialog.vue` 重写外壳：桌面 1060×720 纸感模态（圆角 16），顶栏 68（品牌标 +「设置」+ 保存状态 + 关闭），左侧 224 分组导航（偏好：模型 / 外观；应用：组件 / 关于与更新）+ 底部服务状态卡，右侧单列卡片；切页签前 `flushNow()`；去掉 `.tac` 与 `main.js` 对 `tactical.css` 的引入。用 `设置页改版方案-v0.10.md` 与 Ardot 画板 00–11 落地 |
| 2 「下载」页签改名「组件」 | `SettingsDialog.vue` 的 `TABS` 与 `DownloadsTab.vue` 标题改名；`verify_m7.py` 页签循环与体积口径断言同步。`id` 仍是 `downloads`（`openSettings('downloads')` 与本地记忆沿用） |
| 3 组件卡与下载源改成两列 | `DownloadsTab.vue` 重写：2 列卡片网格（名称 / 状态徽标 / 体积 / 用途 / 进度或失败原因 / 动作），一屏只让第一张可安装卡用主按钮；下载源卡保留。`ProviderForm.vue` 折叠卡、`TaskMatrix.vue` 表/手机任务卡、`ModelTab.vue` 当前生效卡、`AppearanceTab.vue` 6 配色卡 + 明暗 + 字号 + 提示条同步重排 |
| 4 更新弹窗改成 460 宽卡片 | `UpdateDialog.vue` 去掉 `.tac`：460 宽纸感单列（圆角 16、180ms 入场、`dialogFade` 关闭），检查中骨架条、发现新版本更新说明卡、下载中进度条 + 步骤清单、已准备好安装（含未签名提示）、失败与手动下载链接。状态机 `useUpdater` 未改；四态用假 `window.cairn.update` 实拍（`tmp/shot-update-states.py`）；顺手修本稿回归：步骤当前步类名对齐 `.now`、就绪句 `readyLine` 去多余空格、底注改「内容、设置和复习记录都会保留。」 |
| 5 手机页签改胶囊，横向滑动 | ≤899px：设置整屏铺满（100dvh、顶栏 52、关闭 44×44），页签改胶囊条横向滚动，单列卡片、按钮 44 高；`AboutTab.vue` 手机收起提交区 |
| 6 新增 Ctrl + , 打开设置 | `SettingsDialog.vue` `onGlobalKey`：Ctrl/⌘ + `,` 打开设置；Esc / 点遮罩 / 关闭按钮统一走 `dialogFade`，焦点回到触发按钮 |

### 3.2 口径与接口

- 只改前端界面与样式、`verify_m7.py` 与文档；**未改后端、接口契约（89 条不变）与数据模型（SCHEMA_VERSION 7 不变）**。
- 版本号五处 0.6.0 → 0.6.1（`tools/bump_version.py --to 0.6.1`）。
- 更新弹窗四态实拍数据（版本号 0.6.0 → 0.6.1、体积 25 MB / 186 MB、更新说明）是演示数据，与 `设置页改版方案-v0.10.md` 同一口径。

### 3.3 验收

- 发版前（2026-12-19，工作树即 `62e0b6d`）：`npm run lint` 干净 · `npm run build` 通过（dist 无 `cairn-demo`）· `pytest -q` **58 passed** · `tools/regress.py --only m7` **104/104 PASS** · `tools/doc_check.py --strict` 6 项通过 · `tools/check_motion_tokens.py` 全部断言通过 · `bump_version --check` 五处 0.6.1。
- 界面几何与截图：`tmp/shot-settings-v10.py`（1440×900 四页签 + 深色；390×844 四页签）、`tmp/check-settings-v10.py`、`tmp/shot-update-states.py`（更新弹窗 `checking / available / downloading 42% / ready / error-check / error-download` 六张，均 460 宽无溢出、无 pageerror）。
- 截图归档：`docs/dev/images/settings-redesign-00…11-*.png`（设计稿）、`settings-v10-*.png`（实现）与 `settings-v10-update-*.png`（更新弹窗全态）。

### 3.4 包内冒烟

`desktop/release-v0.6.1/win-unpacked/resources/backend/cairn-backend.exe --port 8875 --data-dir <临时>`（不装 NSIS，`tmp/smoke061.py`）：

| 检查 | 结果 |
|---|---|
| `/api/version` | `{"version":"0.6.1","commit":"62e0b6d","built_at":"2026-12-19T21:28:16+08:00"}` |
| `/` | 200 `text/html; charset=utf-8`，无 `cairn-demo` |
| `/assets/index-BlSmPWX1.js` | 200 `application/javascript` |
| `/assets/index-P9crlweU.css` | 200 `text/css; charset=utf-8` |
| `/assets/pdf.worker.min-CIqJB0yW.mjs` | 200 `text/javascript; charset=utf-8` |
| `/pdf/cmaps/UniGB-UCS2-H.bcmap` | 200 |
| 包内 `cairn-demo` | 0 处 |

### 3.5 更新包端到端

两份补丁各实测一次（`tmp/verify_patch061.py`）：复制对应旧版本 `win-unpacked` 当已安装目录，跑 `<patch> /S /D=<该目录>`。

| 从 | 装补丁 | 文件数 | 缺 / 多 / 不同 | 装完版本 |
|---|---|---|---|---|
| 0.6.0 | 3.0 s，rc=0 | 1724 / 1724 | 0 / 0 / 仅 `Cairn.exe` | 0.6.1 / 62e0b6d |
| 0.5.10 | 2.9 s，rc=0 | 1724 / 1724 | 0 / 0 / 仅 `Cairn.exe` | 0.6.1 / 62e0b6d |

补丁各含 6 / 8 个变化文件、删 2 个旧前端资源（`index-BC_7IWD0.css` / `index-Bfiu4-0S.js` 或 `index-Cd-wtEmO.js` / `index-YF-n_wPS.css`）。

### 3.6 三个包

| 文件 | 体积 | sha256 |
|---|---|---|
| `Cairn-0.6.1-setup.exe` | **186,792,036 B**（186.8 MB） | `8ceee92bdd348ad669d65f9a82865af8e10d70275935267fb80c79f824845300` |
| `Cairn-0.6.1-from-0.6.0-patch.exe` | **24,988,929 B**（25.0 MB） | `3b590609616a0b4df212e7781b9597864f6dbb6fd9bea8cb7c26d2c40afcad07` |
| `Cairn-0.6.1-from-0.5.10-patch.exe` | **24,992,371 B**（25.0 MB） | `50c62c2ad64c0e1fc4551b994bb47280d0a1eba4b314dff16ed0232554baf5cf` |

### 3.7 tag 与源码对应

`v0.6.1` 指 `62e0b6d`（README 体积收口那个提交；版本号五处在 `3151a80` 已同步）。
打包在提交之后跑，`SOURCE_DATE_EPOCH=1797686896`（取 `62e0b6d` 的提交时间），
包内 `_build_info.COMMIT` 与 tag 一致。发版文档提交在 tag 之后，不平移 tag。

本版相对 v0.6.0 的代码改动：`3385876`（设置页改版 + 更新弹窗四态）、`3151a80`（版本 0.6.1 与 README）、`62e0b6d`（README 体积收口）。
