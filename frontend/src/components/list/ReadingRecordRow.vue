<script setup>
/**
 * 一条阅读记录（v7，2026-12-19）。
 *
 * 标题展示方案由 `scheme` 决定（对比与测试见 `docs/dev/阅读记录与账户-v0.9.md`）：
 *   a 单行省略（悬停看全名）· b 两行截断（悬停看全名）· c 全文换行 · d 两行 + 按需展开（默认采用）
 * 列表项与真实数据同构；`/list-lab`（仅开发期）用同一组件并排渲染四种方案做量测。
 *
 * 方案 d 的「展开」只在标题真的被截断时出现：不截断的短/中标题不会多出一个没用的按钮。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import { shortTime } from '../../utils/format'

const props = defineProps({
  record: { type: Object, required: true },
  scheme: { type: String, default: 'd' },
})
const emit = defineEmits(['open'])

const expanded = ref(false)
const overflowing = ref(false)
const titleEl = ref(null)
let observer = null

const titleId = computed(() => `rr-title-${props.record.item_id}`)
const percentText = computed(() => {
  if (props.record.completed) return '已读完'
  return `已读 ${Math.max(1, Math.round(Number(props.record.percent) || 0))}%`
})
const barWidth = computed(() => {
  const p = Number(props.record.progress)
  if (props.record.completed) return 100
  if (Number.isFinite(p)) return Math.min(100, Math.max(0, Math.round(p * 100)))
  return Math.min(100, Math.max(0, Math.round(Number(props.record.percent) || 0)))
})
const titleClass = computed(() => {
  if (props.scheme === 'a') return 'is-nowrap'
  if (props.scheme === 'b') return 'is-clamp'
  if (props.scheme === 'c') return 'is-full'
  return expanded.value ? 'is-full' : 'is-clamp'
})
const titleTooltip = computed(() =>
  props.scheme === 'a' || props.scheme === 'b' ? props.record.title : undefined
)

function measure() {
  const el = titleEl.value
  if (!el || props.scheme !== 'd' || expanded.value) return
  overflowing.value = el.scrollHeight > el.clientHeight + 1 || el.scrollWidth > el.clientWidth + 1
}

function toggle() {
  expanded.value = !expanded.value
  nextTick(measure)
}

watch(() => props.record.title, () => nextTick(measure))
watch(() => props.scheme, () => nextTick(measure))

onMounted(() => {
  nextTick(measure)
  if (typeof ResizeObserver !== 'undefined' && titleEl.value) {
    observer = new ResizeObserver(measure)
    observer.observe(titleEl.value)
  }
})

onBeforeUnmount(() => observer?.disconnect())
</script>

<template>
  <li class="rr" :class="`scheme-${scheme}`">
    <button class="rr-main" type="button" @click="emit('open', record)">
      <span :id="titleId" ref="titleEl" class="rr-title" :class="titleClass" :title="titleTooltip">
        {{ record.title }}
      </span>
      <span class="rr-meta">
        <span class="rr-progress" :class="{ done: record.completed }">{{ percentText }}</span>
        <span class="rr-bar" aria-hidden="true"><i :style="{ width: `${barWidth}%` }" /></span>
        <span v-if="record.category" class="rr-cat">{{ record.category }}</span>
        <span class="rr-time">{{ shortTime(record.updated_at) }}</span>
      </span>
    </button>
    <button
      v-if="scheme === 'd' && (overflowing || expanded)"
      class="rr-toggle"
      type="button"
      :aria-expanded="expanded ? 'true' : 'false'"
      :aria-controls="titleId"
      @click="toggle"
    >
      {{ expanded ? '收起' : '展开' }}
    </button>
  </li>
</template>

<style scoped>
.rr {
  border-bottom: 1px solid var(--c-border);
}

.rr:last-child {
  border-bottom: 0;
}

.rr-main {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  width: 100%;
  min-width: 0;
  padding: var(--space-3) var(--space-2);
  border: 0;
  border-radius: var(--radius-sm);
  background: transparent;
  font-family: inherit;
  color: inherit;
  text-align: left;
  cursor: pointer;
  transition: background var(--dur-fast) var(--ease-out);
}

.rr-main:hover {
  background: var(--c-bg-2);
}

.rr-title {
  display: block;
  min-width: 0;
  max-width: 100%;
  font-size: var(--fs-md);
  font-weight: 600;
  line-height: 1.5;
  color: var(--c-text-1);
  overflow-wrap: anywhere;
  word-break: break-word;
}

/* 方案 a：固定一行，超出省略（完整标题在 title 提示与读屏文本里） */
.rr-title.is-nowrap {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 方案 b / d（收起）：最多两行，超出裁切 */
.rr-title.is-clamp {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

/* 方案 c / d（展开）：全文换行，长标题不丢字也不横向溢出 */
.rr-title.is-full {
  display: block;
  white-space: normal;
}

.rr-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-1) var(--space-2);
  min-width: 0;
  font-size: var(--fs-xs);
  line-height: 1.5;
  color: var(--c-text-3);
}

.rr-progress {
  flex: none;
  font-weight: 600;
  color: var(--c-primary-ink);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.rr-progress.done {
  color: var(--c-success-ink);
}

.rr-bar {
  flex: none;
  width: 56px;
  height: 4px;
  overflow: hidden;
  border-radius: 999px;
  background: var(--c-bg-2);
}

.rr-bar i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--c-primary);
  transition: width var(--dur-progress) var(--ease-out);
}

.rr-cat {
  min-width: 0;
  max-width: 36%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rr-time {
  margin-left: auto;
  flex: none;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.rr-toggle {
  display: inline-flex;
  align-items: center;
  min-height: 32px;
  margin: 0 0 var(--space-2) var(--space-2);
  padding: 0 var(--space-2);
  border: 0;
  border-radius: var(--radius-sm);
  background: transparent;
  font-family: inherit;
  font-size: var(--fs-xs);
  font-weight: 500;
  color: var(--c-primary-ink);
  cursor: pointer;
  transition: background var(--dur-fast) var(--ease-out);
}

.rr-toggle:hover {
  background: var(--c-primary-soft);
}

@media (max-width: 899px) {
  .rr-main {
    padding: var(--space-3) var(--space-1);
  }

  .rr-toggle {
    min-height: 40px;
    padding: 0 var(--space-3);
  }
}

@media (prefers-reduced-motion: reduce) {
  .rr-bar i {
    transition: none;
  }
}
</style>
