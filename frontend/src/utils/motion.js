/**
 * 动效偏好与「动效令牌 → JS 动画」的桥（`docs/dev/动效审计-2026-11-17.md` §2 #11）。
 *
 * 全项目有 9 条路径会调平滑滚动，落点遍布「问答跳转高亮」「翻页定位」。
 * 平滑滚动是前庭敏感最主要的触发源 —— 它位移的是整页内容，幅度可达上千像素，
 * 比任何 opacity 淡入都更该被尊重。所以统一从这里取，而不是每处各写一遍。
 *
 * **2026-12-03 起多一层：把 CSS 里的 `--dur-*` / `--ease-*` 读给 JS 动画库用。**
 * 原来这里的注释写「别加动画时长，那是 CSS 的事」——那条规矩针对的是「在 JS 里另定一套数值」。
 * motion-v / auto-animate 读不了 CSS 过渡声明，只能用毫秒数字，所以这里的做法是
 * **读变量、不新定值**：时长仍以 `tokens.css` 为唯一真源，`prefers-reduced-motion`
 * 的降级也仍由 `tokens-v05.css` 把 `--dur-*` 压到 1ms 来兜底（这里额外判一次，
 * 是因为库会把 1ms 当成"有动画"，而我们要的是 0）。
 */

/** 系统是否要求减少动效。拿不到 `matchMedia` 的环境（测试、SSR）按"不减少"处理。 */
export function prefersReducedMotion() {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

/** 给 `scrollIntoView` / `scrollTo` 的 `behavior` 用。 */
export function scrollBehavior() {
  return prefersReducedMotion() ? 'auto' : 'smooth'
}

function readRootVar(name) {
  if (typeof document === 'undefined') return ''
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

/** CSS 关键字缓动对应的三次贝塞尔：motion 只认曲线，不认 CSS 关键字 */
const CSS_EASE_CURVES = {
  'ease-out': [0, 0, 0.58, 1],
  'ease-in': [0.42, 0, 1, 1],
  'ease-in-out': [0.42, 0, 0.58, 1],
  linear: [0, 0, 1, 1],
}

/** 读 `--dur-*` 的毫秒值。构建产物会把 150ms 压成 .15s，所以按数值+单位解析，不按字面量。 */
export function cssDurationMs(name = '--dur-enter', fallback = 180) {
  const raw = readRootVar(name)
  if (!raw) return fallback
  const num = Number.parseFloat(raw)
  if (Number.isNaN(num)) return fallback
  return raw.endsWith('ms') ? num : num * 1000
}

/**
 * motion-v 的 `:transition`。
 * 时长取 `--dur-*`，缓动取 `--ease-out` 的等价曲线；减少动效时归零而不是 1ms ——
 * 1ms 的位移在视觉上仍是"跳一下"，和"不动"不是同一件事。
 */
export function motionTransition(token = '--dur-enter') {
  if (prefersReducedMotion()) return { duration: 0 }
  const ease = CSS_EASE_CURVES[readRootVar('--ease-out')] || CSS_EASE_CURVES['ease-out']
  return { duration: cssDurationMs(token) / 1000, ease }
}

/** auto-animate 的 `options`。它是 CSS 值的世界，`easing` 直接给关键字。 */
export function autoAnimateOptions(token = '--dur-enter') {
  if (prefersReducedMotion()) return { duration: 0 }
  return {
    duration: cssDurationMs(token),
    easing: readRootVar('--ease-out') || 'ease-out',
  }
}
