<script setup>
/**
 * 工作区一行（T9.9 从 WorkspaceBar 拆出来）。
 *
 * 两种形态：**普通**（点它筛选）、**固定项**（「全部工作区」「未归类」没有 `row.ws`，
 * 所以不显示编辑入口）。
 *
 * 2026-12-04：行内不再就地改名 —— 232px 宽的栏里放输入框 + 保存按钮，名字一长就看不全，
 * 颜色也没地方放。现在这一行只负责「显示 + 筛选」，改名/改色/删除都进 WorkspaceDialog。
 */
import { computed } from 'vue'

const props = defineProps({
  // { key, name, count, ws? }：`ws` 存在才是用户建的工作区
  row: { type: Object, required: true },
  active: { type: Boolean, default: false },
})
const emit = defineEmits(['select', 'edit'])

// 没设颜色的工作区留一个 8px 的透明位，让所有名字从同一条线开始。
// 存的是令牌名（`ws-3`），这里翻成 `var(--c-ws-3)`；万一拿到的是老格式就直接用。
const dot = computed(() => {
  const raw = String(props.row.ws?.color || '').trim()
  if (!raw) return ''
  return /^ws-[1-7]$/.test(raw) ? `var(--c-${raw})` : raw
})
</script>

<template>
  <li class="ws-row">
    <button
      type="button"
      class="node"
      :class="{ on: active && row.key !== '', current: active && row.key === '' }"
      :aria-label="`工作区 ${row.name}`"
      @click="emit('select', row.key)"
    >
      <span
        v-if="row.ws"
        class="dot"
        :class="{ empty: !dot }"
        :style="dot ? { background: dot } : null"
        aria-hidden="true"
      />
      <span class="label">{{ row.name }}</span>
      <span class="count">{{ row.count }}</span>
    </button>
    <button
      v-if="row.ws"
      class="act"
      type="button"
      :aria-label="`编辑 ${row.ws.name}`"
      title="编辑工作区"
      @click="emit('edit', row.ws)"
    >
      ✎
    </button>
  </li>
</template>

<style scoped>
.ws-row {
  display: flex;
  align-items: center;
  gap: var(--space-1);
}

.node {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-2);
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  text-align: left;
  font-size: var(--fs-sm);
  color: var(--c-text-2);
}

.node:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.node.on {
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
  font-weight: 600;
}

/* 「全部工作区」不是「选中了一个工作区」，而是「工作区这一维没有筛选」。
   给它实心选中底，会与下面状态段的「全部内容」并排成两块同样的浅绿色块，
   读起来像同一个东西写了两遍。这里只用加重文字表示「当前是全部分」。 */
.node.current {
  color: var(--c-text-1);
  font-weight: 600;
}

.dot {
  flex: none;
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

/* 没颜色：保留占位，画成一圈淡描边，避免整行文字左右跳动 */
.dot.empty {
  background: transparent;
  box-shadow: inset 0 0 0 1px var(--c-line-strong);
}

.label {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.count {
  font-size: var(--fs-xs);
  font-variant-numeric: tabular-nums;
  color: var(--c-text-3);
}

.node.on .count {
  color: var(--c-primary-ink);
}

/* 编辑只在悬停或键盘落到这一行时露出：常驻图标会让左栏像工具栏 */
.act {
  width: 22px;
  height: 22px;
  flex: none;
  padding: 0;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--c-text-3);
  font-size: var(--fs-xs);
  line-height: 1;
  opacity: 0;
}

.ws-row:hover .act,
.ws-row:focus-within .act {
  opacity: 1;
}

.act:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.act:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}
</style>
