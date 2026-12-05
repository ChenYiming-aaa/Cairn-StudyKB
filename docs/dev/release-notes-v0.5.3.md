# v0.5.3 · 顶栏重新分组

> **作用域**：v0.5.3 的 Release 标题与正文底稿；§2 照抄进 GitHub Release，§3 不贴。
> **读者**：下载这一版的人。
> **建立**：2026-12-05，按 `发版说明规范.md` 写。

## 1. 标题

`v0.5.3 · 顶栏重新分组`

## 2. 正文

```text
1. 栏开关挪到导航末尾
2. 顶栏按用途分成四段
3. 导航选中改成滑动指示
4. 检索页签换成动效组件
5. 历史入口与页签分开
6. 修好切页时导航横跳
7. 修好抽屉盖住历史按钮

升级：设置 → 关于 → 检查更新

数据：数据目录不动，可装回上一版

安装包：Cairn-0.5.3-setup.exe（184.6 MB），sha256 见附件
```

## 3. 维护者备注（不贴 Release）

### 3.1 逐条对应的改动

| 正文点 | 改动 |
|---|---|
| 1 栏开关挪到导航末尾 | 左栏 / 列表两个 `RailToggle` 原来裸着夹在品牌与导航之间：两个无字方框图标既把品牌和导航切开，又像「第 0、1 个导航项」。现在收进 `.layout-tools`（2px 缝成一组），放在导航之后，与前后的分组用竖线隔开。`panel-list` 图标原来只是把 `panel-left` 的竖线从 x=9.5 挪到 14，16px 下几乎一样——补了两条列表线条。 |
| 2 顶栏按用途分成四段 | `App.vue` 顶栏为 `[品牌] 导航 │ 布局 ···· 状态 │ 动作`：布局开关在导航末尾，右侧「连接状态 │ 任务 · 采集 · 设置」。原来右侧四种性质不同的东西（状态 / 队列 / 主操作 / 设置）并排，中间无分隔。 |
| 3 导航选中改成滑动指示 | `.nav-rail` 一条绝对定位的指示条，`watch(route)` 量出当前项 `offsetLeft/offsetWidth` 后把它滑过去（`--dur-fast`）。原来选中态是 `::after` 伪元素，切页时「这条消失、那条出现」，是瞬移。实测 60ms 中间帧在起止位置之间（116 → 162 → 202）。 |
| 4 检索页签换成动效组件 | `views/Ask.vue` 手写的 `.tab` / `.tab.on` 下划线换成 `ui/AnimatedTabs`（`role=tablist` + `role=tab`），带 `chat` / `search` 图标、键盘左右键可切，指示器同样弹簧滑动。`verify_m11` 的入口定位从 `role=button` 改成 `role=tab`。 |
| 5 历史入口与页签分开 | 「问答 / 原文命中」是「看哪种结果」（互斥选择），「历史」是「打开一个抽屉」（一次动作）。原来三者挤在同一条下划线上、只差 12px，读起来像三个平级页签。现在中间一条 16px 竖线；历史按钮换 `SpringButton`（ghost，28px），页签高度收 4px 与它同高，页签自带的横贯下边线在这个位置是悬空短线，去掉。计数 `6` 从常驻绿字改成中性灰胶囊（常态发绿会和「选中哪个页签」抢读），抽屉开着才转主色。 |
| 6 修好切页时导航横跳 | 列表开关是 `v-if="hasList"`（只在知识库页渲染）。它原来在品牌右边——从知识库切到检索，按钮消失，**整条导航横跳 32px**。挪到导航末尾后，导航起点只由品牌决定；开关整组出现/消失由后面的空白吸收。实测四个页面导航起点恒为 104px。 |
| 7 修好抽屉盖住历史按钮 | 问答历史抽屉是 `fixed` 浮层、宽 420px，1440 窗口下正好压在「历史」按钮上（按钮被切掉一半）。现在宽窗（≥1100px）打开抽屉时内容列整体让出 420px，抽屉独占右侧、自己的入口完整可见；窄窗放不下，仍按覆盖方式。 |

### 3.2 体积变化

主包 `index-*.js` **630.38 kB（gzip 219.65 kB）**，v0.5.2 是 629.34 kB（gzip 219.81 kB），
+1.0 kB；css **163.87 kB（gzip 24.50 kB）**，v0.5.2 是 162.93 kB，+0.9 kB。都是顶栏与页签的新结构。

### 3.3 数据与回退

纯前端改动，`SCHEMA_VERSION` 未变，无迁移、无新表、无端点改动。装回 v0.5.2 无障碍。

### 3.4 验收

- `npm run lint` 干净 · `npm run build` 4.52 s · `verify_m7` **99/99** ·
  `verify_m11` **61/61** · `verify_m6` **85/85** · `pytest` **38/38** ·
  `bump_version --check` 五处 0.5.3。
- 1440 / 1180 / 1024 / 900 四档宽度顶栏都不溢出、不换行；浅色与深色各截图确认可读性。
- 构建后 `grep -rl cairn-demo dist` 为 0、`grep -rl motion-lab dist` 为 0。

### 3.5 tag 与源码对应

`v0.5.3` 指 `9d98e73`（版本号那一个提交），与包内 `_build_info.COMMIT` 一致；
发版文档与 README 提交在 tag 之后，不平移 tag。

### 3.6 包内冒烟

`win-unpacked/resources/backend/cairn-backend.exe --port 8812 --data-dir <临时>`（不装 NSIS）：

| 检查 | 结果 |
|---|---|
| `/api/version` | `{"version":"0.5.3","commit":"9d98e73","built_at":"2026-12-05T10:14:56+08:00"}` —— 与 tag 一致 |
| `/api/health` | 200，`{"status":"ok",...}` |
| `/` | 200 `text/html; charset=utf-8`，9,835 B |
| `/pdf/cmaps/Adobe-GB1-UCS2.bcmap` | 200，33,974 B |
| `/assets/pdf.worker.min-CIqJB0yW.mjs` | 200 `text/javascript; charset=utf-8` |
| `/assets/index-CyJyIYPR.js` | 200，630,380 B，`application/javascript`，与本地 build 同一 hash |
| 新代码在包里 | `grep -c` 各为 1：`nav-rail`、`layout-tools`、`hist-count`、`a-tab` |
| 演示数据残留 | `cairn-demo` 0 个文件、`motion-lab` 0 个文件 |

### 3.7 安装包

`Cairn-0.5.3-setup.exe` **184,555,756 B**（184.6 MB），
sha256 `ac57b3c71f09f9491c78275a30a3bcba42efac1fed4ec6649b6c3ff7feea779a`
（同 Release 附件的 `.sha256`）。
