<script setup>
/**
 * 加载状态：脉冲骨架屏与旋转加载图标两种模式。
 *
 * 与 `ui/Skeleton.vue` **props 契约一致**（`variant` / `width` / `height` / `index`），
 * 可原位替换。两处刻意不同：
 *
 * 1. **动画方式**：Skeleton 是 shimmer 扫光（全站默认），这里是「呼吸」——
 *    用于单个大块占位（整张卡片、整块面板），扫光在大块上会显得廉价。
 *    骨架的透明度动画用弹簧循环而非 CSS 关键帧：弹簧的缓入缓出是连续的，
 *    硬切的关键帧在长时间等待里会显得机械。
 *    **循环必须用 `repeatType: 'mirror'`**——实测 `spring` 配 `'reverse'` 跑完一个来回
 *    就卡死在峰值（见 utils/spring.js 的注释），那正是「看起来生硬」的根因。
 * 2. **骨架不带 `role="status"`**。Skeleton 是 `aria-hidden` 的纯占位，播报由调用方的
 *    容器负责（ItemDetail 的 `.detail-refreshing` 就是 `role="status"`）。
 *    一屏 7 根骨架各带一个 live region，读屏会念七遍「正在加载」——所以只有 spinner 播报。
 *
 * 超过 300ms 的等待必须有骨架或进度，不能只留空白或一个转圈。
 *
 * 依赖：vue、motion-v、utils/spring.js、ui/Icon.vue。体积约 6.3 KB（gzip 3.1 KB）（未压缩）。
 */
import { computed, onMounted, ref } from 'vue'
import { motion } from 'motion-v'

import Icon from './Icon.vue'
import { springLoop } from '../utils/spring'

const props = defineProps({
  // skeleton | spinner
  mode: { type: String, default: 'skeleton' },
  // 骨架的形状：text | block | circle（与 ui/Skeleton.vue 同一套语义）
  variant: { type: String, default: 'text' },
  // 骨架条数：列表三条就是三行，不要用一个通栏矩形糊过去
  lines: { type: Number, default: 1 },
  width: { type: String, default: '' },
  height: { type: String, default: '' },
  // 列表里依次入场时用，单位是 --stagger 的倍数（与 ui/Skeleton.vue 同义）
  index: { type: Number, default: 0 },
  size: { type: [Number, String], default: 20 },
  // 只对 spinner 生效：骨架是纯占位，读屏播报由调用方的容器负责（见下方 aria 说明）
  label: { type: String, default: '正在加载' },
  stiffness: { type: Number, default: 0 },
  damping: { type: Number, default: 0 },
  mass: { type: Number, default: 0 },
})

const overrides = computed(() => ({
  stiffness: props.stiffness,
  damping: props.damping,
  mass: props.mass,
}))

const loop = computed(() => springLoop('gentle', overrides.value))

// --stagger 以 tokens 为唯一真源，不在这里写死 36ms（reduced-motion 下令牌本身是 0ms）
const stagger = ref(0.036)
onMounted(() => {
  if (typeof document === 'undefined') return
  const raw = getComputedStyle(document.documentElement).getPropertyValue('--stagger').trim()
  if (!raw) return
  const n = parseFloat(raw)
  if (!Number.isFinite(n)) return
  stagger.value = raw.endsWith('ms') ? n / 1000 : n
})

const delayed = computed(() => ({ ...loop.value, delay: props.index * stagger.value }))

const px = computed(() => {
  const n = Number(props.size)
  return Number.isFinite(n) ? n : 20
})

// 最后一行短一截：等宽的骨架看起来像表格，而不是「还没到的文字」。
// **单条时什么都不返回**：Skeleton 就是「不给宽度就留空」（display:block 自然撑满父容器），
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

  <!-- skeleton 单条：**不套容器**，与 ui/Skeleton.vue 一样只出一个 span。
       套一层 flex 容器会改变父容器的 gap 与百分比宽度的参照，替换 Skeleton 时整块布局会走形。 -->
  <motion.span
    v-else-if="lines === 1"
    class="l-skeleton-bar"
    :class="`l-skeleton-${variant}`"
    :style="barStyle(0)"
    aria-hidden="true"
    :initial="{ opacity: 0.45 }"
    :animate="{ opacity: [0.45, 1] }"
    :transition="delayed"
  />

  <!-- skeleton 多条 -->
  <span v-else class="l-skeleton" :class="{ 'is-circle': variant === 'circle' }">
    <motion.span
      v-for="index in lines"
      :key="index"
      class="l-skeleton-bar"
      :class="`l-skeleton-${variant}`"
      :style="barStyle(index - 1)"
      aria-hidden="true"
      :initial="{ opacity: 0.45 }"
      :animate="{ opacity: [0.45, 1] }"
      :transition="delayed"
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
}

/* 三种形状的默认尺寸与 ui/Skeleton.vue 逐条一致（12 / 64 / 32）。
   占位尺寸不一致，替换时内容到达就会跳动——那比等待本身更难受。 */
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

/* 减少动效：旋转放慢而不是停掉——停掉的话「正在加载」这个状态就没有任何视觉表达了 */
@media (prefers-reduced-motion: reduce) {
  .l-spinner-icon {
    animation-duration: 2.4s;
  }
}
</style>
