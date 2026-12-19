<script setup>
/**
 * 列表里的一行（T9.9 从 ItemList 拆出来；v0.5 重做视觉，2026-12-03 降密度）。
 *
 * 为什么是「勾选框 + 按钮」两个元素而不是一个整行按钮：`<input>` 不能嵌在 `<button>` 里，
 * 浏览器会把它甩到按钮外面。所以勾选框做兄弟节点，行主体仍是按钮（键盘可聚焦、可回车打开）。
 *
 * 2026-12-03 的三处减法（`docs/dev/视觉密度与焦点-2026-12-03.md`）：
 * 1. **「已整理」不再挂徽标**。9 行 9 个相同的绿块是底色，不是信号；状态由左栏筛选与徽标
 *    承担，行内只留例外（待整理 / 整理中 / 失败）。改前一行有 4 项元信息挤在 320px 里，
 *    分类名被压到 35px、只剩一个字——减法先修的是这个。
 * 2. **工作区名不进行内**。左栏就是按工作区筛的，详情页头也有归属下拉；行内再写一遍
 *    是第三次重复。省下的宽度给分类名，不再截断。
 * 3. 标题升到 `--fs-lg` 并加重，摘要与元信息升到 13px：密度不是靠"字小"降下来的，
 *    恰恰相反——把主信息放大、把辅助信息减掉，同样的高度里读起来才松。
 */
import { computed } from 'vue'

import Checkbox from '../../ui/Checkbox.vue'
import { shortTime } from '../../utils/format'
import { statusOf } from '../../utils/status'

const props = defineProps({
  item: { type: Object, required: true },
  active: { type: Boolean, default: false },
  picked: { type: Boolean, default: false },
})
const emit = defineEmits(['select', 'toggle'])

/** 摘要只取一行，超过由 CSS 裁；没有 summary 就不占位，避免留下一行空高。
    用 computed 而不是算一次：整理完成后 summary 会回来，这一行要跟着更新。
    v0.7：摘要只在**选中行**出现 —— 未选中的行留「标题 + 元信息」两行，列表才扫得快。 */
const excerpt = computed(() => (props.item.summary || '').trim())

/** 「已整理」是常态，不挂徽标；只有待整理 / 整理中 / 失败才需要在这一行里被看见 */
const showStatus = computed(() => props.item.status !== 'ready')
</script>

<template>
  <li class="row-line" :class="{ 'is-picked': picked }">
    <Checkbox
      class="row-pick"
      input-class="pick"
      :model-value="picked"
      :label="`选中 ${item.title}`"
      @update:model-value="emit('toggle', item.id)"
    />

    <button type="button" class="row" :class="{ on: active }" @click="emit('select', item.id)">
      <span class="row-top">
        <span class="row-title">{{ item.title }}</span>
        <span
          v-if="showStatus"
          class="row-status"
          :class="`is-${item.status}`"
          role="img"
          :title="statusOf(item.status)[0]"
          :aria-label="statusOf(item.status)[0]"
        >
          <i class="row-status-dot" aria-hidden="true" />
          <span class="row-status-text">{{ statusOf(item.status)[0] }}</span>
        </span>
      </span>

      <span v-if="active && excerpt" class="row-excerpt">{{ excerpt }}</span>

      <span class="row-meta">
        <span class="row-cat">{{ item.category || '未分类' }}</span>
        <span class="row-dot" aria-hidden="true">·</span>
        <span class="row-time">{{ shortTime(item.created_at) }}</span>
      </span>
    </button>
  </li>
</template>

<style scoped>
.row-line {
  display: flex;
  align-items: flex-start;
  gap: var(--space-1);
  border-radius: var(--radius-sm);
  transition: background var(--dur-fast) var(--ease-out);
}

/* 勾选区与行主体等高对齐：只在第一行文字处，不跟着多行标题往下掉 */
.row-pick {
  flex: none;
  margin: var(--space-4) 0 0 var(--space-2);
}

.row {
  position: relative;
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-3) var(--space-3) var(--space-3);
  border: 0;
  border-radius: var(--radius-sm);
  background: transparent;
  text-align: left;
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.row:hover {
  background: var(--c-bg-2);
}

.row:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* 选中态（v0.7）：柔底 + 左侧 3px 主色竖条，去掉描边 —— 选中靠位置与色条表达，
   不再给每一行加「卡片套卡片」的边框 */
.row.on {
  background: var(--c-primary-soft);
}

.row.on::before {
  content: '';
  position: absolute;
  left: 0;
  top: 6px;
  bottom: 6px;
  width: 3px;
  border-radius: 2px;
  background: var(--c-primary);
}

/* 一行里的第一眼。改前是 --fs-md(14)/500，与摘要只差 1px 字号，层级全靠字重硬撑。
   升到 --fs-lg 并加重：一行里先看到标题，再看到摘要，最后才是元信息。 */
.row-top {
  display: flex;
  align-items: flex-start;
  gap: var(--space-2);
  min-width: 0;
}

.row-title {
  flex: 1 1 auto;
  min-width: 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  font-size: var(--fs-row-title);
  font-weight: 600;
  line-height: 1.38;
  color: var(--c-text-1);
}

.row-excerpt {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: var(--fs-sm);
  line-height: var(--lh-body);
  color: var(--c-text-2);
}

.row-meta {
  display: flex;
  align-items: center;
  gap: 5px;
  margin-top: 1px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  min-width: 0;
}

.row-cat {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-dot {
  flex: none;
  color: var(--c-text-3);
}

/* 状态退成 6px 小圆点（画板 10）：桌面只看点，手机档带「待整理」小徽章 */
.row-status {
  flex: none;
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: 4px;
  color: var(--c-text-2);
  white-space: nowrap;
}

.row-status-text {
  display: none;
}

.row-status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--c-warning);
}

.row-status.is-organizing .row-status-dot {
  background: var(--c-primary);
  animation: row-status-pulse 1.4s ease-in-out infinite;
}

.row-status.is-failed .row-status-dot {
  background: var(--c-danger);
}

@keyframes row-status-pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.35; }
}

@media (prefers-reduced-motion: reduce) {
  .row-status.is-organizing .row-status-dot {
    animation: none;
  }
}

/* 分类名给足预算：改前 96px 的上限在 320px 列里只够两个字，全库的分类名都被截断。
   现在行内只剩「状态例外 + 分类 + 时间」三项，分类可以按内容宽度走。 */
.row-chip {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  min-width: 0;
  color: var(--c-text-3);
}

.row-chip-text {
  display: block;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-time {
  margin-left: auto;
  flex: none;
  font-variant-numeric: tabular-nums;
  color: var(--c-text-3);
}

/* 勾选中的整行轻微提亮，方便批量操作时一眼看出选了哪些 */
.row-line.is-picked .row {
  background: var(--c-bg-2);
}

/* ── 手机档 ──
   整行已经是很大的目标（点它进详情），勾选框只负责批量选择，不需要 44px；
   但 15px 在手指下确实点不准，抬到 20px 并把左边距收一档（手机没有栏边框要对齐）。
   勾选框本身再补 8px 内边距：可点区域从 20px 变成 36px，视觉尺寸不变 ——
   直接改 input 的宽高会让它比标题还显眼，那是批量选择，不是这一行的主操作。 */
@media (max-width: 899px) {
  .row-pick {
    margin: var(--space-2) 0 0 0;
    padding: var(--space-2);
  }

  .row-pick :deep(.u-checkbox-input) {
    width: 20px;
    height: 20px;
    /* 触屏没有悬停，常驻 0.45 的透明度会让勾选框看起来是禁用的 */
    opacity: 0.7;
  }

  .row-line {
    border: 1px solid var(--c-border);
    border-radius: var(--radius-md);
    background: var(--c-bg-1);
  }

  .row {
    padding: var(--space-3) var(--space-2);
    gap: 4px;
  }

  .row.on {
    background: var(--c-primary-soft);
    border-color: transparent;
  }

  .row-status {
    margin-top: 2px;
  }

  .row-status-text {
    display: inline;
    padding: 1px 6px;
    border-radius: 999px;
    background: var(--c-warning-soft);
    color: var(--c-warning-ink);
    font-size: 10px;
    line-height: 16px;
  }

  .row-status.is-organizing .row-status-text {
    background: var(--c-primary-soft);
    color: var(--c-primary-ink);
  }

  .row-status.is-failed .row-status-text {
    background: var(--c-danger-soft);
    color: var(--c-danger-ink);
  }

  .row-meta {
    font-size: 12px;
  }
}
</style>
