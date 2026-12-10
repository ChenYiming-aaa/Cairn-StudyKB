<script setup>
/**
 * 加载状态：脉冲骨架屏与旋转加载图标两种模式。
 *
 * 全站唯一的骨架组件（旧的扫光版 `ui/Skeleton.vue` 已于 2026-12-09 删除：零引用，且还在用
 * `background-position` 扫光 —— 那正是 11-17 审计修掉的那一类）。props 沿用 `variant` /
 * `width` / `height` / `index`，调用点一行都不用改。两条约定：
 *
 * 1. **动画方式是「呼吸」而不是扫光** —— 这块多用于单个大块占位（整张卡片、整块面板），
 *    扫光在大块上会显得廉价。
 *    **呼吸走 CSS 关键帧**（`l-breathe`），不再用 motion 的弹簧循环：每条骨架
 *    原先都是 rAF 里逐帧写 opacity，一屏 6–9 条并发、永不自行停止，低端机上
 *    是可感知的主线程成本；换成 CSS 后整条动画交给合成器。
 *    错峰不再从 DOM 读 `--stagger` 再用 JS 算秒数，直接 `calc(var(--stagger) * var(--i))` ——
 *    reduced-motion 下令牌本身是 0ms，这里跟着归零。
 * 2. **骨架不带 `role="status"`**。它是 `aria-hidden` 的纯占位，播报由调用方的
 *    容器负责（ItemDetail 的 `.detail-refreshing` 就是 `role="status"`）。
 *    一屏 7 根骨架各带一个 live region，读屏会念七遍「正在加载」——所以只有 spinner 播报。
 *
 * 超过 300ms 的等待必须有骨架或进度，不能只留空白或一个转圈。
 *
 * `stiffness` / `damping` / `mass` 三个 props 是弹簧版留下的，换成关键帧后用不到 ——
 * 留着只为不打断既有调用点，传了也不报错，只是不再改变手感。
 *
 * 依赖：vue、ui/Icon.vue。体积约 4 KB（gzip 2 KB）（未压缩）。
 */
import { computed } from 'vue'

import Icon from './Icon.vue'

const props = defineProps({
  // skeleton | spinner
  mode: { type: String, default: 'skeleton' },
  // 骨架的形状：text | block | circle
  variant: { type: String, default: 'text' },
  // 骨架条数：列表三条就是三行，不要用一个通栏矩形糊过去
  lines: { type: Number, default: 1 },
  width: { type: String, default: '' },
  height: { type: String, default: '' },
  // 列表里依次入场时用，单位是 --stagger 的倍数
  index: { type: Number, default: 0 },
  size: { type: [Number, String], default: 20 },
  // 只对 spinner 生效：骨架是纯占位，读屏播报由调用方的容器负责（见下方 aria 说明）
  label: { type: String, default: '正在加载' },
  stiffness: { type: Number, default: 0 },
  damping: { type: Number, default: 0 },
  mass: { type: Number, default: 0 },
})

const px = computed(() => {
  const n = Number(props.size)
  return Number.isFinite(n) ? n : 20
})

// 最后一行短一截：等宽的骨架看起来像表格，而不是「还没到的文字」。
// **单条时什么都不返回**：骨架就是「不给宽度就留空」（display:block 自然撑满父容器），
// 硬写 100% 在 flex 父容器里行为不同（实测旧='' 新='100%'）。
const lineWidth = (index) => {
  if (props.width) return props.width
  if (index === props.lines - 1 && props.lines > 1) return '62%'
  return ''
}

// circle 的尺寸由 `.l-skeleton-circle` 决定（40×40）。
// 不能把行宽写进内联 style：内联优先级高于类，width:100% 会把圆压成「100% 宽 × 40 高 + 圆角 50%」
// 的巨大椭圆（实测截图里就是这个东西）。
const barStyle = (index) => {
  const style = {}
  const width = props.variant === 'circle' ? '' : lineWidth(index)
  if (width) style.width = width
  if (props.height) style.height = props.height
  return style
}
</script>

<template>
  <!-- spinner：旋转走 CSS（匀速旋转用弹簧没有意义，弹簧的价值在位移与回弹） -->
  <span v-if="mode === 'spinner'" class="l-spinner" role="status" :aria-label="label">
    <Icon name="spinner" :size="px" class="l-spinner-icon" />
  </span>

  <!-- skeleton 单条：**不套容器**，只出一个 span。
       套一层 flex 容器会改变父容器的 gap 与百分比宽度的参照，骨架会整块走形。 -->
  <span
    v-else-if="lines === 1"
    class="l-skeleton-bar"
    :class="`l-skeleton-${variant}`"
    :style="{ ...barStyle(0), '--i': index }"
    aria-hidden="true"
  />

  <!-- skeleton 多条：错峰靠 CSS 变量，`--i` 就是第几行 -->
  <span v-else class="l-skeleton" :class="{ 'is-circle': variant === 'circle' }">
    <span
      v-for="index in lines"
      :key="index"
      class="l-skeleton-bar"
      :class="`l-skeleton-${variant}`"
      :style="{ ...barStyle(index - 1), '--i': index }"
      aria-hidden="true"
    />
  </span>
</template>

<style scoped>
.l-skeleton {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  width: 100%;
}

.l-skeleton-bar {
  display: block;
  border-radius: var(--radius-sm);
  background: var(--c-bg-2);
  /* 呼吸：1.6s 一个来回，ease-in-out + alternate 的曲线与原先弹簧的观感一致，
     但整条动画在合成器上跑 —— 一屏八九条骨架时不再每帧抢主线程。
     时长没有对应令牌（--dur-* 最长 350ms，那是交互反馈的档位，不是环境光），
     与 `.l-spinner-icon` 的 0.9s 同一类局部常量，就近写在组件里。 */
  animation: l-breathe 1.6s ease-in-out infinite alternate;
  /* 错峰：--stagger 由 tokens 给（reduced-motion 下是 0ms），--i 是第几行 */
  animation-delay: calc(var(--stagger, 36ms) * var(--i, 0));
}

@keyframes l-breathe {
  from {
    opacity: 0.45;
  }

  to {
    opacity: 1;
  }
}

/* 三种形状的默认尺寸（12 / 64 / 32）：与内容到达后的行高、块高对齐。
   占位尺寸不一致，内容到达就会跳动——那比等待本身更难受。 */
.l-skeleton-text {
  height: 12px;
  border-radius: 3px;
}

.l-skeleton-block {
  height: 64px;
  border-radius: var(--radius-md);
}

.l-skeleton-circle {
  width: 32px;
  height: 32px;
  border-radius: 50%;
}

/* circle 的外层不该占满一行：否则这个圆会被挤到下一行，跟前两个骨架不在一条基线上 */
.l-skeleton.is-circle {
  width: auto;
}

.l-spinner {
  display: inline-flex;
  align-items: center;
  color: var(--c-text-3);
}

.l-spinner-icon {
  animation: u-spin 0.9s linear infinite;
}

/* 减少动效：旋转放慢而不是停掉——停掉的话「正在加载」这个状态就没有任何视觉表达了。
   骨架的呼吸停掉并给一个固定半透明：它不是状态指示，静止的灰条已经足够表达「这里还没到」。 */
@media (prefers-reduced-motion: reduce) {
  .l-spinner-icon {
    animation-duration: 2.4s;
  }

  .l-skeleton-bar {
    animation: none;
    opacity: 0.7;
  }
}
</style>
