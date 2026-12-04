/**
 * 弹簧预设（motion-v 的 `transition`）。
 *
 * 为什么单独成体系、不从 `--dur-*` 派生：弹簧没有「时长」这个量，它由 stiffness /
 * damping / mass 三个物理量决定停在哪、什么时候停。硬把它换算成毫秒去对齐 `--dur-*`
 * 只会丢掉回弹手感——那正是改用弹簧的理由。`tools/check_motion_tokens.py` 断言的是
 * CSS `transition-duration`，而弹簧组件不写 CSS transition，所以天然不在它的范围里。
 *
 * 颜色、边框这类**不需要回弹**的变化仍然走 `--dur-*` / `--ease-*`（见各组件的
 * `<style scoped>`）：弹簧只用在 transform / opacity / 尺寸这类「位移」上。
 *
 * 减少动效时一律 `{ duration: 0 }` 而不是 1ms：1ms 的位移在视觉上仍是「跳一下」，
 * 与「不动」不是同一件事（与 `utils/motion.js` 的 `motionTransition` 同一口径）。
 */
import { prefersReducedMotion } from './motion'

/**
 * 四档预设。阻尼比 ζ = damping / (2·√(stiffness·mass))，<1 会过冲（回弹），≥1 不回弹。
 *
 * | 预设     | stiffness | damping | mass | ζ    | 用途                                   |
 * |----------|-----------|---------|------|------|----------------------------------------|
 * | snappy   | 500       | 30      | 0.6  | 0.87 | 按钮按下回弹：略过冲一下，Q 弹但不拖 |
 * | bouncy   | 420       | 18      | 1    | 0.44 | 图标变形：明显回弹，是这个组件的卖点 |
 * | gentle   | 260       | 24      | 1    | 0.74 | 卡片悬停上浮：几乎不过冲，避免晃     |
 * | layout   | 380       | 30      | 0.9  | 0.81 | 对话框生长 / 页签指示器：稳、不过冲   |
 */
export const SPRING_PRESETS = {
  snappy: { stiffness: 500, damping: 30, mass: 0.6 },
  bouncy: { stiffness: 420, damping: 18, mass: 1 },
  gentle: { stiffness: 260, damping: 24, mass: 1 },
  layout: { stiffness: 380, damping: 30, mass: 0.9 },
}

/**
 * 可调范围（超出不会报错，但手感会坏，所以在这里写明边界）。
 *
 * - stiffness 100–900：低于 100 慢到像卡住；高于 900 快到看不出回弹，等于白用弹簧。
 * - damping   8–60：低于 8 会持续抖动好几下（ζ < 0.2）；高于 60 完全不过冲，退化成缓动。
 * - mass      0.2–3：越大越「沉」。低于 0.2 会在高频点击下累积出难以预料的过冲。
 *
 * 调参时只动一个量：stiffness 管快慢，damping 管回弹几次，mass 管惯性。
 */
export const SPRING_RANGES = {
  stiffness: [100, 900],
  damping: [8, 60],
  mass: [0.2, 3],
}

/**
 * 取一份弹簧 transition。
 *
 * @param {'snappy'|'bouncy'|'gentle'|'layout'} preset 预设名
 * @param {{stiffness?: number, damping?: number, mass?: number}} [overrides] 单个组件覆盖
 * @returns {object} motion-v 的 transition；减少动效时为 `{ duration: 0 }`
 */
export function spring(preset = 'snappy', overrides = {}) {
  if (prefersReducedMotion()) return { duration: 0 }
  const base = SPRING_PRESETS[preset] || SPRING_PRESETS.snappy
  const merged = { ...base }
  for (const key of Object.keys(SPRING_RANGES)) {
    const value = Number(overrides[key])
    if (!Number.isFinite(value)) continue
    const [lo, hi] = SPRING_RANGES[key]
    merged[key] = Math.min(hi, Math.max(lo, value))
  }
  return { type: 'spring', ...merged }
}

/**
 * 循环用的弹簧（骨架屏呼吸）：来回弹而不是硬切。
 *
 * `repeatType` 必须是 `'mirror'`。实测 `spring` + `repeatType: 'reverse'` **跑完一个来回
 * 就卡死在峰值**（6 秒采样：反转 5 次后末段全为 1），而 `'mirror'` 持续往返（同窗口 6 次
 * 反转、末段仍在变化）。两者在 tween 上都正常，只有 spring 会卡——文档里没有这条。
 */
export function springLoop(preset = 'gentle', overrides = {}) {
  if (prefersReducedMotion()) return { duration: 0 }
  return { ...spring(preset, overrides), repeat: Infinity, repeatType: 'mirror' }
}
