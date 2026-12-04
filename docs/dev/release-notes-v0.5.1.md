# v0.5.1 · 按钮与页签换成弹簧

> **作用域**：v0.5.1 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-04，按 `发版说明规范.md` 写。

## 1. 标题

`v0.5.1 · 按钮与页签换成弹簧`

## 2. 正文

```text
1. 按钮按下改成弹簧回弹
2. 页签指示器改成弹簧滑动
3. 骨架屏扫光改成呼吸
4. 确认框开关带弹簧过渡
5. 系统减弱动效时不再动

升级：设置 → 关于 → 检查更新

数据：数据目录不动，可装回上一版

安装包：Cairn-0.5.1-setup.exe（184.6 MB），sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 按钮按下改成弹簧回弹 | `ui/SpringButton.vue` 替 `ui/Button.vue`，落地 `ItemList` / `ItemDetail` / `detail/DetailHeader`。props 契约与视觉规格逐条对齐（默认 `variant` 仍是 `secondary` —— 默认值不同会把全站次级按钮变成主操作）。原 `:active { transform: translateY(1px) }` 换成弹簧缩放（`snappy` 500/30/0.6，ζ=0.87），**不同时保留 translateY**（两个 transform 互相覆盖）。`disabled` / `loading` 时不加按压反馈。 |
| 2 页签指示器改成弹簧滑动 | `ui/AnimatedTabs.vue` 替 `ui/Tabs.vue`，落地 `ItemDetail` 的 `.detail-tabs`。保留 `.tabs` / `.tab` / `.on` 类名（验收脚本按它们定位）。指示器不用 `layout` / `layoutId`（绝对定位的装饰层用投影会在测量与动画之间来回跳），改成**自己量 `offsetLeft`/`offsetWidth` + 弹簧驱动 x / width**（`layout` 380/30/0.9），实测 12/16 帧为中间值、无回退。面板按「有没有 tab id 同名的具名插槽」自动决定渲染，替换时调用点一行都不用改。 |
| 3 骨架屏扫光改成呼吸 | `ui/Loading.vue` 替 `ui/Skeleton.vue`，落地 `ItemList` / `ItemDetail` 共 9 处。默认尺寸（12 / 64 / 32）与圆角逐条一致。弹簧循环用 `repeatType: 'mirror'` —— 实测 `spring` 配 `'reverse'` 跑完一个来回就卡死在峰值，那正是「看起来生硬」的根因。骨架仍是 `aria-hidden` 纯占位，播报由调用方容器（`.detail-refreshing` 的 `role="status"`）负责。 |
| 4 确认框开关带弹簧过渡 | `ui/MorphDialog.vue` 替 `ui/Dialog.vue`，落地 `detail/DetailHeader` 的删除确认。不用原生 `<dialog>`（`layoutId` 投影与 top-layer、瞬时 close 打架），焦点陷阱 / Esc / 遮罩 / 焦点归还自己实现；焦点归还放在 `onExitComplete`（退出动画还在跑时面板仍在 DOM 里，此时移焦点会落到正在消失的元素上）。**已接入的这一个没给触发器**，所以面板是直接出现而不是「从按钮长出」——要生长得给 `trigger` 插槽或 `triggerText` / `triggerLabel`。 |
| 5 系统减弱动效时不再动 | `utils/spring.js` 的 `spring()` / `springLoop()` 在 `prefers-reduced-motion` 下一律返回 `{ duration: 0 }`（不是 1ms —— 1ms 的位移视觉上仍是跳一下）。`SpringButton` 的 `whilePress` 显式置 `undefined`：motion-v 的手势不读该偏好，只把 transition 归零时 `whilePress` 仍会照常缩放（实测 90 → 85）。 |

### 3.2 体积变化

前端主包 `index-*.js` 从 **606.24 kB（gzip 211.68 kB）** 涨到 **624.64 kB（gzip 218.40 kB）**，
+18.4 kB / +6.7 kB gzip。`motion-v` 在 v0.5.0 已经进来了，这一版只是多用了几处，涨的是六个组件自己的代码
（未压缩 6.4 + 8.6 + 10.1 + 6.3 KB 之外还有 `spring.js` 与 `MorphIcon` / `KnowledgeCard` / `MotionLab`——
后两个只在开发期注册，正式包里被摇掉）。

css 154.80 kB（gzip 23.25 kB），与 v0.5.0 的 154.59 kB 基本持平。

### 3.3 数据与回退

`SCHEMA_VERSION` 仍是 **6**，无迁移、无新表、无端点改动 —— 这一版**只有前端**（`git status` 核过：
`backend/` `desktop/` `tools/` `docs/` `CHANGELOG.md` 零改动）。装回 v0.5.0 完全没问题，
所以固定短句写「可装回上一版」。

依赖没有新增：`motion-v@^2.13.0` 与 `@formkit/auto-animate@^0.11.0` 都是 v0.5.0 就有的。

### 3.4 验收

- 本机 2026-12-04：`verify_m7` **99/99** · `verify_m11` **61/61** · `pytest` **38/38** ·
  `verify_pool` **23/23** · `verify_backup` **33/33** · `check_motion_tokens` 全过 ·
  `doc_check --strict` 0 FAIL / 0 WARN · `bump_version --check` 五处 0.5.1。
- 前端 `npm run lint` 干净，`npm run build` 5.08 s；构建后 `grep -r cairn-demo dist` 为空、
  `grep -r motion-lab dist` 为空（预览页确实被摇掉）。
- 真实界面替换验收（Playwright 打真实 DOM）：41 项全绿。
- 安装包 `Cairn-0.5.1-setup.exe` **184,552,675 B**（184.6 MB），
  sha256 `5fb1704830401b9f5c6752e5db5504c77cf6d89c47558a4f2939d3ababede1a2`（同 Release 附件的 `.sha256`）。
- 包内冒烟（`win-unpacked/resources/backend/cairn-backend.exe --port <临时>`）：见 §3.6。

### 3.5 tag 与源码对应

`v0.5.1` 指 `dfb4bd7`（版本号那一个提交），与包内 `_build_info.COMMIT` 一致；
发版文档与 README 提交在 tag 之后，不平移 tag。

### 3.6 包内冒烟

`win-unpacked/resources/backend/cairn-backend.exe --port 8803 --data-dir <临时>`（不装 NSIS）：

| 检查 | 结果 |
|---|---|
| `/api/version` | `{"version":"0.5.1","commit":"dfb4bd7","built_at":"2026-12-04T18:13:09+08:00"}` —— 与 tag `v0.5.1` 指向的提交一致 |
| `/api/health` | `{"status":"ok","version":"0.5.1"}` |
| `/` | 200 `text/html; charset=utf-8` |
| `/pdf/cmaps/Adobe-GB1-UCS2.bcmap` | 200，33,974 B |
| `/assets/pdf.worker.min-*.mjs` | 200 `text/javascript; charset=utf-8`（不是 `application/octet-stream`，否则 pdf.js 的 worker 被拒载） |
| `/assets/index-*.js` | 200，624,644 B，与本地 `npm run build` 的产物同 hash（`index-DoSE9JtR.js`） |
| 包内含弹簧代码 | `grep -c stiffness assets/index-*.js` = 2 |
| 演示数据残留 | `grep -c cairn-demo assets/*.js` 全为 0 |
| 预览页是否被摇掉 | `grep -c motion-lab assets/index-*.js` = 0 |
