import { createApp } from 'vue'

import App from './App.vue'
import { initTheme } from './composables/useTheme'
import router from './router'
// 顺序不能改：tokens-v05 是追加层（要盖在 tokens.css 之上但不改它），
// ui.css 是原语公共层（要早于组件自己的 scoped 样式），app-shell-v05 是兼容升级层（必须最后）
import './styles/tokens.css'
import './styles/tokens-v05.css'
import './styles/app.css'
import './styles/content.css'
import './styles/ui.css'
import './styles/app-shell-v05.css'
// 手机档（≤899px）单独一层，必须最后引入：它要盖住上面几层的桌面排版
import './styles/mobile.css'
// 2026-12-19（v0.10 设置页改版）：设置窗口与更新弹窗不再挂 `.tac` 控制台皮肤，
// 回到纸感令牌；styles/tactical.css 不再引入。

async function bootstrap() {
  // 静态演示（github.io）：挂载前把网络层换成抓好的 fixture。
  // VITE_DEMO 未设时这段是死代码，Rollup 会连同 demo/ 一起摇掉，正式构建体积不受影响。
  if (import.meta.env.VITE_DEMO === '1') {
    const { installDemo } = await import('./demo')
    installDemo()
  }
  // 主题要在挂载前落定：`theme-boot.js` 已经写过一次（防白闪），这里补上
  // 「跟随系统」的监听，并保证 data-* 与 localStorage 一致
  initTheme()
  createApp(App).use(router).mount('#app')
}

bootstrap()
