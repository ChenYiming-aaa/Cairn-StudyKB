<script setup>
/**
 * 变形对话框：从触发元素的位置「长」出来，关闭时缩回去。
 *
 * 与 `ui/Dialog.vue` **props 契约一致**（`open` / `title` / `size` + `close` 事件 +
 * `data-autofocus` 初始焦点 + 点遮罩关闭），可原位替换。两处刻意不同：
 *
 * 1. **不用原生 `<dialog>`**。Dialog 靠 showModal 白送焦点陷阱、Esc、惰性背景与顶层 z-index，
 *    是全站模态框的默认选择；这里要「从触发点生长」，而 layoutId 投影与 top-layer、
 *    瞬时 close 都会打架（实测）。代价是那四件事要自己实现。
 *    面板是 `role="dialog"` 而不是 `dialog[open]`——2026-12-04 核对过：`verify_m7` 里那 5 处
 *    `dialog[open]` 全属于别的对话框，已接入的删除确认框**没有验收覆盖**，替换后 m7 仍是 99/99。
 *    以后若要按对话框写断言，用 `[role="dialog"]`。
 * 2. **触发器是可选的**。Dialog 没有触发器，调用方用自己的 `<Button>` 控制 `open`；
 *    所以这里「没给 trigger 插槽、也没给 triggerText / triggerLabel」就**不渲染触发器**。
 *    此时没有 layoutId 的 counterpart，面板是直接出现而不是「长」出来——要生长就保留触发器。
 *
 * 以下四条都是实测得出的，不是照文档推的（探针在 tmp/spring-probe/）：
 * 1. **keydown 必须绑 document**，不能绑面板：焦点一旦在面板外（刚打开、或用户点了
 *    页面别处），绑在面板上的 Esc / Tab 根本不触发。
 * 2. **`ref` 拿到的是组件实例**，DOM 元素要取 `$el`。直接 `querySelector` 会报
 *    "is not a function"。
 * 3. **焦点归还要放在 AnimatePresence 的 `onExitComplete`**，不能放在关闭那一刻：
 *    退出动画还在跑时面板仍在 DOM 里，此时移焦点会落到正在消失的元素上。
 * 4. **layoutId 共享过渡要求触发器与面板在同一棵 DOM 树里**，所以面板不用 Teleport。
 *    代价是面板的 `position: fixed` 会被祖先的 transform / filter 变成相对定位——
 *    别把本组件放进带 transform 的容器。
 *
 * 依赖：vue、motion-v、utils/spring.js、ui/Icon.vue。体积约 10.1 KB（gzip 4.1 KB）（未压缩）。
 */
import { computed, nextTick, onBeforeUnmount, ref, useSlots, watch } from 'vue'
import { AnimatePresence, motion } from 'motion-v'

import Icon from './Icon.vue'
import { spring } from '../utils/spring'

const props = defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, required: true },
  size: { type: String, default: 'md' }, // sm | md | lg
  // 触发器上显示的文字；不传就只显示一个图标按钮（仍需 label）
  triggerText: { type: String, default: '' },
  triggerLabel: { type: String, default: '' },
  stiffness: { type: Number, default: 0 },
  damping: { type: Number, default: 0 },
  mass: { type: Number, default: 0 },
})

const emit = defineEmits(['update:open', 'close'])

const slots = useSlots()
// 什么都不给 = 不要触发器（Dialog 的用法：调用方自己拿按钮控制 open）
const hasTrigger = computed(
  () => Boolean(slots.trigger || props.triggerText || props.triggerLabel),
)

const panel = ref(null)
let lastFocus = null

const transition = computed(
  () => spring('layout', { stiffness: props.stiffness, damping: props.damping, mass: props.mass }),
)

/** motion.* 是组件：ref 拿到实例，DOM 要取 $el */
function node() {
  return panel.value?.$el ?? panel.value
}

const FOCUSABLE = 'button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])'

function focusables() {
  const el = node()
  return [...(el?.querySelectorAll?.(FOCUSABLE) || [])]
}

function setOpen(value) {
  emit('update:open', value)
  if (!value) emit('close')
}

function onKeydown(event) {
  if (!props.open) return

  if (event.key === 'Escape') {
    event.preventDefault()
    setOpen(false)
    return
  }

  if (event.key !== 'Tab') return
  const list = focusables()
  if (!list.length) return

  const first = list[0]
  const last = list[list.length - 1]
  // 只在两端拦截：中间的自然顺序照常走，否则等于把 Tab 键废掉
  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault()
    first.focus()
  }
}

document.addEventListener('keydown', onKeydown)
onBeforeUnmount(() => document.removeEventListener('keydown', onKeydown))

watch(
  () => props.open,
  async (isOpen) => {
    if (!isOpen) return
    lastFocus = document.activeElement
    await nextTick()
    // 优先落在标了 data-autofocus 的元素上，没有就落到第一个可交互控件
    const el = node()
    const target = el?.querySelector?.('[data-autofocus]') || focusables()[0]
    if (target && typeof target.focus === 'function') target.focus()
  },
)

/** 退出动画跑完才还焦点：此刻面板已移出 DOM，焦点不会落在正在消失的元素上 */
function onExitComplete() {
  if (lastFocus && typeof lastFocus.focus === 'function' && document.contains(lastFocus)) {
    lastFocus.focus()
  }
  lastFocus = null
}

function onBackdropClick() {
  setOpen(false)
}
</script>

<template>
  <span class="m-dialog-root">
    <motion.button
      v-if="hasTrigger"
      type="button"
      class="m-dialog-trigger"
      :class="{ 'is-icon-only': !triggerText }"
      layout
      layout-id="m-dialog"
      :aria-expanded="open"
      :aria-label="triggerText ? undefined : triggerLabel || title"
      :title="triggerText ? undefined : triggerLabel || title"
      :transition="transition"
      @click="setOpen(!open)"
    >
      <slot name="trigger">
        <Icon v-if="!triggerText" name="plus" :size="16" />
        <span v-if="triggerText">{{ triggerText }}</span>
      </slot>
    </motion.button>

    <AnimatePresence :on-exit-complete="onExitComplete">
      <!-- 遮罩必须是独立元素：面板自己做遮罩时，点面板外的空白根本不会命中面板，
           「点空白关闭」就永远不触发。 -->
      <motion.div
        v-if="open"
        key="scrim"
        class="m-dialog-scrim"
        :initial="{ opacity: 0 }"
        :animate="{ opacity: 1 }"
        :exit="{ opacity: 0 }"
        :transition="transition"
        @click="onBackdropClick"
      />

      <motion.div
        v-if="open"
        key="panel"
        ref="panel"
        class="m-dialog"
        :class="`m-dialog-${size}`"
        layout
        layout-id="m-dialog"
        role="dialog"
        aria-modal="true"
        :aria-label="title"
        :transition="transition"
      >
        <div class="m-dialog-inner">
          <header class="m-dialog-head">
            <h2 class="m-dialog-title">{{ title }}</h2>
            <button class="m-dialog-x" type="button" aria-label="关闭" @click="setOpen(false)">
              <Icon name="x" :size="20" />
            </button>
          </header>

          <!-- 内容可滚动：max-height 与 overflow 都落在这一层，
               头部与底部不参与滚动，否则滚动条会盖住关闭按钮 -->
          <div class="m-dialog-body">
            <slot />
          </div>

          <footer v-if="$slots.footer" class="m-dialog-foot">
            <slot name="footer" />
          </footer>
        </div>
      </motion.div>
    </AnimatePresence>
  </span>
</template>

<style scoped>
.m-dialog-root {
  display: inline-flex;
}

.m-dialog-trigger {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  min-height: 34px;
  padding: 0 var(--space-4);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-surface-1);
  color: var(--c-text-1);
  font-family: var(--font-ui);
  font-size: var(--fs-md);
  font-weight: 500;
  line-height: 1;
  white-space: nowrap;
  cursor: pointer;
}

.m-dialog-trigger.is-icon-only {
  width: 34px;
  padding: 0;
}

.m-dialog-trigger:hover {
  background: var(--c-bg-2);
  border-color: var(--c-line-strong);
}

.m-dialog-trigger:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* 遮罩独立成层：它自己淡入淡出，不参与 layout 投影，
   否则面板的投影会把遮罩一起拖走。 */
.m-dialog-scrim {
  position: fixed;
  inset: 0;
  z-index: 39;
  background: var(--overlay-scrim);
}

/* 面板自身是 fixed + 居中；layout 投影会在它上面叠加 transform，
   所以居中用 margin 而不是 translate——两者会打架。 */
.m-dialog {
  position: fixed;
  inset: 0;
  z-index: 40;
  margin: auto;
  padding: 0;
  width: min(560px, calc(100vw - 2 * var(--space-6)));
  height: fit-content;
  max-height: calc(100vh - 2 * var(--space-8));
  border: 1px solid var(--c-border);
  border-radius: var(--radius-lg);
  background: var(--c-surface-2);
  color: var(--c-text-1);
  box-shadow: var(--elev-3);
  overflow: hidden;
}

.m-dialog-sm {
  width: min(420px, calc(100vw - 2 * var(--space-6)));
}

.m-dialog-lg {
  width: min(760px, calc(100vw - 2 * var(--space-6)));
}

.m-dialog-inner {
  display: flex;
  flex-direction: column;
  min-height: 0;
  max-height: calc(100vh - 2 * var(--space-8));
}

.m-dialog-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  flex: none;
  padding: var(--space-4) var(--space-5);
  border-bottom: 1px solid var(--c-border);
}

.m-dialog-title {
  margin: 0;
  font-size: var(--fs-lg);
  font-weight: 600;
  line-height: var(--lh-title);
  letter-spacing: var(--ls-title);
}

.m-dialog-x {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  width: 30px;
  height: 30px;
  padding: 0;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--c-text-3);
  cursor: pointer;
}

.m-dialog-x:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.m-dialog-x:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.m-dialog-body {
  flex: 1 1 auto;
  min-height: 0;
  padding: var(--space-5);
  overflow-y: auto;
  overscroll-behavior: contain;
}

.m-dialog-foot {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: var(--space-2);
  flex: none;
  padding: var(--space-3) var(--space-5);
  border-top: 1px solid var(--c-border);
}
</style>
