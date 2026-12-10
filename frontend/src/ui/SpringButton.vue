<script setup>
/**
 * 弹簧按钮：按下时微缩 + 松开后弹簧回弹。
 *
 * 与 `ui/Button.vue` **props 契约一致**，可原位替换（只改 import 与标签名）：
 * 同样的 variant / size / icon / label / loading / disabled / block / type，
 * 同样的 `click` 拦截（disabled 或 loading 时不 emit）、iconOnly 的 aria-label 与 title。
 * 视觉规格（高度、圆角、配色）与 Button 逐条对齐，否则同一屏会出现两种按钮。
 *
 * 唯一的行为差异就是按下那一下：Button 用 `:active { transform: translateY(1px) }`，
 * 这里换成弹簧缩放。**不要同时保留 translateY** —— 两个 transform 会互相覆盖。
 *
 * 类名仍是 `s-btn` 而不是 `u-btn`：`u-*` 只在 Button 自己的 scoped 样式里出现，
 * 没有外部 CSS、`:deep()` 或验收脚本按它选元素（已全仓核对），所以不构成替换障碍。
 *
 * 依赖：vue、motion-v、utils/spring.js、utils/motion.js、ui/Icon.vue。体积约 6.4 KB（gzip 2.8 KB）（未压缩）。
 */
import { computed, useSlots } from 'vue'
import { motion } from 'motion-v'

import Icon from './Icon.vue'
import { spring } from '../utils/spring'
import { prefersReducedMotion } from '../utils/motion'

const props = defineProps({
  // 与 Button 同默认值：secondary 是「并列的次级操作」，不写 variant 的调用点全靠它。
  // 默认值一旦不同，原位替换就会把全站次级按钮变成主操作（一屏出现多个 primary）。
  variant: { type: String, default: 'secondary' }, // primary | secondary | ghost | danger
  size: { type: String, default: 'md' }, // sm | md | lg（lg 是 Button 没有的扩展）
  icon: { type: String, default: '' },
  // 没有文字时用它当可访问名称与 tooltip；有文字时忽略
  label: { type: String, default: '' },
  loading: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  block: { type: Boolean, default: false },
  type: { type: String, default: 'button' },
  // 按下时的缩放幅度：0.94 是「能看出来但不至于让按钮看起来坏了」的量
  press: { type: Number, default: 0.94 },
  stiffness: { type: Number, default: 0 },
  damping: { type: Number, default: 0 },
  mass: { type: Number, default: 0 },
})

const emit = defineEmits(['click'])
const slots = useSlots()

const iconSize = computed(() => ({ sm: 16, md: 20, lg: 20 })[props.size] || 20)
// 只凭「有没有文字」判断，不凭有没有 label：传了 label 但没槽内容时，
// 它应该是「一个带可访问名称的图标按钮」，而不是「一个空文字按钮」
const iconOnly = computed(() => Boolean(props.icon) && !slots.default)

const transition = computed(() =>
  spring('snappy', { stiffness: props.stiffness, damping: props.damping, mass: props.mass }),
)
const reduced = prefersReducedMotion()
// 禁用时不加按压反馈：点了没反应还缩一下，等于骗用户「按到了」
// 减少动效时也不加：motion-v 的手势不读 prefers-reduced-motion，
// `spring()` 只把 transition 归零，whilePress 仍会照常缩放（实测 90 → 85）。
const press = computed(() => {
  if (props.disabled || props.loading || reduced) return undefined
  return { scale: props.press }
})

function onClick(event) {
  if (props.disabled || props.loading) {
    event.preventDefault()
    return
  }
  emit('click', event)
}
</script>

<template>
  <motion.button
    :type="type"
    class="s-btn"
    :class="[
      `s-btn-${variant}`,
      `s-btn-${size}`,
      { 'is-block': block, 'is-loading': loading, 'is-icon-only': iconOnly },
    ]"
    :disabled="disabled || loading"
    :aria-busy="loading ? 'true' : undefined"
    :aria-label="iconOnly ? label : undefined"
    :title="iconOnly ? label : undefined"
    :while-press="press"
    :transition="transition"
    @click="onClick"
  >
    <Icon v-if="loading" name="spinner" :size="iconSize" class="s-btn-spin" />
    <Icon v-else-if="icon" :name="icon" :size="iconSize" />
    <span v-if="!iconOnly" class="s-btn-text"><slot /></span>
  </motion.button>
</template>

<style scoped>
.s-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  font-family: var(--font-ui);
  font-weight: 500;
  /* 与 styles/app-shell-v05.css 的 `.btn` 同一条：行高 1 会把 14px 中文的上下缘切掉，
     高度由 min-height 兜着，抬到 1.25 不会让按钮变高。 */
  line-height: var(--lh-tight);
  white-space: nowrap;
  cursor: pointer;
  /* 颜色走令牌；缩放交给弹簧，两套各管各的 */
  transition:
    background var(--dur-fast) var(--ease-out),
    border-color var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out),
    box-shadow var(--dur-fast) var(--ease-out);
}

.s-btn:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.s-btn:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* ── 尺寸 ── */
.s-btn-sm {
  min-height: 28px;
  padding: 0 var(--space-3);
  font-size: var(--fs-sm);
}

.s-btn-md {
  min-height: 34px;
  padding: 0 var(--space-4);
  font-size: var(--fs-md);
}

.s-btn-lg {
  min-height: 42px;
  padding: 0 var(--space-5);
  font-size: var(--fs-lg);
}

.s-btn.is-icon-only.s-btn-sm {
  width: 28px;
  padding: 0;
}

.s-btn.is-icon-only.s-btn-md {
  width: 34px;
  padding: 0;
}

.s-btn.is-icon-only.s-btn-lg {
  width: 42px;
  padding: 0;
}

.s-btn.is-block {
  width: 100%;
}

/* ── primary ── */
.s-btn-primary {
  background: var(--c-primary);
  color: var(--c-on-primary);
  border-color: var(--c-primary);
}

.s-btn-primary:hover:not(:disabled) {
  background: var(--c-primary-hover);
  border-color: var(--c-primary-hover);
}

/* ── secondary ── */
.s-btn-secondary {
  background: var(--c-surface-1);
  color: var(--c-text-1);
  border-color: var(--c-border);
}

.s-btn-secondary:hover:not(:disabled) {
  background: var(--c-bg-2);
  border-color: var(--c-line-strong);
  color: var(--c-text-1);
}

/* ── ghost ── */
.s-btn-ghost {
  background: transparent;
  color: var(--c-text-2);
}

.s-btn-ghost:hover:not(:disabled) {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

/* ── danger ── */
.s-btn-danger {
  background: var(--c-danger);
  /* danger 是实心色，文字必须显式给，不能继承；深浅主题各有一个（深色下危险色被提亮，白字不够） */
  color: var(--c-on-danger);
  border-color: var(--c-danger);
}

.s-btn-danger:hover:not(:disabled) {
  background: var(--c-danger-ink);
  border-color: var(--c-danger-ink);
}

.s-btn-text {
  display: inline-block;
}

.s-btn-spin {
  animation: u-spin 0.9s linear infinite;
}

@media (prefers-reduced-motion: reduce) {
  .s-btn-spin {
    animation-duration: 2.4s;
  }
}
</style>
