<script setup>
/**
 * 知识卡片：展示一条内容的摘要、分类与复习状态。
 *
 * 与 `list/ItemRow.vue` 并列，不替换它：那边是列表里的紧凑行，这边是仪表盘/看板这类
 * 需要「一眼看清一条内容全貌」的场景。
 *
 * 悬停上浮用弹簧（gentle：ζ≈0.74，几乎不过冲）。**过冲在这里是缺陷**——
 * 一排卡片同时被鼠标扫过时各自晃一下，整屏都在动。上浮幅度只有 2px 也是同一个理由：
 * 卡片是重复出现的元素，动效必须比单个元素克制。
 *
 * 复习状态不只靠颜色区分（色盲用户与黑白打印都读不出差异）：状态词本身已经说清楚了，
 * tone 只决定底色与描边。
 *
 * 依赖：vue、motion-v、utils/spring.js、ui/Badge.vue。体积约 6.2 KB（gzip 2.8 KB）（未压缩）。
 */
import { computed } from 'vue'
import { motion } from 'motion-v'

import Badge from './Badge.vue'
import { spring } from '../utils/spring'
import { prefersReducedMotion } from '../utils/motion'

const props = defineProps({
  title: { type: String, required: true },
  summary: { type: String, default: '' },
  category: { type: String, default: '' },
  // pending | organizing | ready | failed —— 与接口口径一致，界面文案另译
  status: { type: String, default: '' },
  // 复习状态：due（今日待复习）| later（还没到期）| none（还没有题）
  review: { type: String, default: '' },
  // 掌握度 0–100；null 表示还没有题，界面写「还没有题」而不是 0%
  mastery: { type: Number, default: null },
  variant: { type: String, default: 'default' }, // default | compact | highlight
  stiffness: { type: Number, default: 0 },
  damping: { type: Number, default: 0 },
  mass: { type: Number, default: 0 },
})

const emit = defineEmits(['open'])

const transition = computed(() =>
  spring('gentle', { stiffness: props.stiffness, damping: props.damping, mass: props.mass }),
)
// 手势不读 prefers-reduced-motion（实测）：transition 归零了但 whileHover 照样位移
const hover = computed(() => (prefersReducedMotion() ? undefined : { y: -2 }))

// 术语统一走 docs/dev/文案规范.md §2：待整理 / 整理中 / 已整理 / 失败
const STATUS = {
  pending: { text: '待整理', tone: 'neutral' },
  organizing: { text: '整理中', tone: 'info', pulse: true },
  ready: { text: '已整理', tone: 'success' },
  failed: { text: '失败', tone: 'danger' },
}

// 复习页三个数各只有一个名字（文案规范 §2）
const REVIEW = {
  due: { text: '今日待复习', tone: 'warning' },
  later: { text: '还没到期', tone: 'neutral' },
  none: { text: '还没有题', tone: 'neutral' },
}

const statusMeta = computed(() => STATUS[props.status] || null)
const reviewMeta = computed(() => REVIEW[props.review] || null)

const masteryText = computed(() => {
  if (props.mastery === null || props.mastery === undefined) return '还没有题'
  const n = Math.round(props.mastery)
  // 数字后面给出处：光写「60%」不知道是掌握度还是正确率，两者不能互相顶替
  return `掌握度 ${n}%`
})

// highlight 只强调「今天该看它」，不是「它更重要」——所以只在有 due 时才真的高亮
const isHighlight = computed(() => props.variant === 'highlight' && props.review === 'due')
</script>

<template>
  <motion.article
    class="k-card"
    :class="[`k-card-${variant}`, { 'is-highlight': isHighlight }]"
    :while-hover="hover"
    :transition="transition"
    @click="emit('open')"
  >
    <header class="k-card-head">
      <h3 class="k-card-title">{{ title }}</h3>
      <Badge v-if="statusMeta" :tone="statusMeta.tone" :pulse="statusMeta.pulse" dot>
        {{ statusMeta.text }}
      </Badge>
    </header>

    <!-- compact 不给摘要：紧凑卡的任务是「认出这是哪一条」，不是「读完它」 -->
    <p v-if="summary && variant !== 'compact'" class="k-card-summary">{{ summary }}</p>

    <footer class="k-card-foot">
      <span v-if="category" class="k-card-cat">{{ category }}</span>
      <Badge v-if="reviewMeta" :tone="reviewMeta.tone" dot>{{ reviewMeta.text }}</Badge>
      <span v-if="mastery !== null && variant !== 'compact'" class="k-card-mastery">
        {{ masteryText }}
      </span>
    </footer>
  </motion.article>
</template>

<style scoped>
.k-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  min-width: 0;
  padding: var(--space-4);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-surface-1);
  /* 阴影不参与弹簧：box-shadow 逐帧重绘比 transform 贵得多，
     悬停时只换一档（150ms 足够），位移交给弹簧 */
  transition:
    box-shadow var(--dur-fast) var(--ease-out),
    border-color var(--dur-fast) var(--ease-out),
    background var(--dur-fast) var(--ease-out);
  cursor: pointer;
}

.k-card:hover {
  border-color: var(--c-line-strong);
  box-shadow: var(--elev-2);
}

.k-card:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.k-card-compact {
  gap: var(--space-1);
  padding: var(--space-3);
}

.k-card-highlight {
  border-color: var(--c-primary-border);
  background: var(--c-primary-soft);
}

.k-card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-2);
}

.k-card-title {
  margin: 0;
  min-width: 0;
  font-size: var(--fs-md);
  font-weight: 600;
  line-height: var(--lh-title);
  /* 两行封顶：摘要再长也不能把一排卡片撑得高低不齐 */
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
}

.k-card-compact .k-card-title {
  -webkit-line-clamp: 1;
}

.k-card-summary {
  margin: 0;
  color: var(--c-text-2);
  font-size: var(--fs-sm);
  line-height: var(--lh-body);
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 3;
  overflow: hidden;
}

.k-card-foot {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin-top: auto;
  color: var(--c-text-3);
  font-size: var(--fs-xs);
}

.k-card-cat {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.k-card-mastery {
  margin-left: auto;
  font-variant-numeric: tabular-nums;
}
</style>
