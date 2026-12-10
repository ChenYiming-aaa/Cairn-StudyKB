/**
 * 字号默认按设备给：**平板默认「大」**，手机与桌面仍是「标准」。
 *
 * 判据两件，缺一不可：
 * 1. `(pointer: coarse)` —— 触屏。只看尺寸的话，桌面上把窗口拖到 1200×1000 也会被判成平板；
 *    带触屏的 Windows 笔记本 pointer 仍是 fine，同样不该动。
 * 2. **最短边 ≥ 600px** —— 不是宽度。横竖屏切换不该改变结论：iPad 竖 768、横 1024，
 *    手机横过来也有 844 —— 按宽度算，手机横屏会被误判成平板。取 `min(宽, 高)` 才对得上
 *    「这块屏幕最小的那一维」这个直觉。
 *
 * 这份逻辑在 `public/theme-boot.js` 里有一份**手抄本**：那是挂在打包之外的首屏脚本
 * （CSP 只允许 `script-src 'self'`，所以不能内联），import 不了模块，而防白闪必须赶在
 * CSS 之前跑。改这里就要同步改那里 —— 与 `schemas.half_width()` / `format.halfWidth()`
 * 是同一类约定。
 */

/** 平板的最短边下限。600 卡在「大手机横屏 844×390」与「小平板 768×1024」之间 */
const TABLET_MIN_EDGE = 600

/**
 * 这台设备应有的默认字号档位：`'lg'` | `'md'`。
 *
 * 读不到 `matchMedia` / `screen` 的环境（测试、老浏览器）一律给 `'md'` ——
 * 那是改这一版之前所有人的默认值，退回去不会让谁的字变小。
 */
export function deviceFontSize() {
  if (typeof window === 'undefined') return 'md'
  try {
    const coarse = window.matchMedia?.('(pointer: coarse)')?.matches
    if (!coarse) return 'md'
    const w = window.innerWidth || window.screen?.width || 0
    const h = window.innerHeight || window.screen?.height || 0
    return Math.min(w, h) >= TABLET_MIN_EDGE ? 'lg' : 'md'
  } catch {
    return 'md'
  }
}
