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

import Badge from '../../ui/Badge.vue'
import Checkbox from '../../ui/Checkbox.vue'
import Icon from '../../ui/Icon.vue'
import { shortTime } from '../../utils/format'
import { statusOf } from '../../utils/status'

const props = defineProps({
  item: { type: Object, required: true },
  active: { type: Boolean, default: false },
  picked: { type: Boolean, default: false },
})
const emit = defineEmits(['select', 'toggle'])

/** 摘要只取一行，超过由 CSS 裁；没有 summary 就不占位，避免留下一行空高。
    用 computed 而不是算一次：整理完成后 summary 会回来，这一行要跟着更新。 */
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
      <span class="row-title">{{ item.title }}</span>

      <span v-if="excerpt" class="row-excerpt">{{ excerpt }}</span>

      <span class="row-meta">
        <Badge
          v-if="showStatus"
          :tone="statusOf(item.status)[1]"
          :dot="item.status !== 'organizing'"
          :pulse="item.status === 'organizing'"
        >
          {{ statusOf(item.status)[0] }}
        </Badge>

        <span v-if="item.category" class="row-chip">
          <Icon name="tag" :size="12" />
          <span class="row-chip-text">{{ item.category }}</span>
        </span>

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
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-3) var(--space-3) var(--space-3);
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  background: transparent;
  text-align: left;
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    border-color var(--dur-fast) var(--ease-out);
}

.row:hover {
  background: var(--c-bg-1);
}

.row:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* 选中态：底色 + 主色边，位置指示在任何主题下都明确 */
.row.on {
  background: var(--c-primary-soft);
  border-color: var(--c-primary-border);
}

/* 一行里的第一眼。改前是 --fs-md(14)/500，与摘要只差 1px 字号，层级全靠字重硬撑。
   升到 --fs-lg 并加重：一行里先看到标题，再看到摘要，最后才是元信息。 */
.row-title {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  font-size: var(--fs-lg);
  font-weight: 600;
  line-height: var(--lh-title);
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
  gap: var(--space-2);
  margin-top: var(--space-1);
  font-size: var(--fs-sm);
  color: var(--c-text-3);
  min-width: 0;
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

  .row {
    padding: var(--space-3) var(--space-2);
  }
}
</style>
