<script setup>
/**
 * 知识库页顶部的「今日」条（T7.4；v0.7 收成单行胶囊）。
 *
 * 原来是一条通栏状态栏：三段数字 + 「详情 →」在窄屏还要横向滚动，最右入口默认看不见。
 * 现在是一行胶囊「今日 · 待整理 11 · 待复习 2 · 连续 7 天 → 查看」：
 * 不再滚动、不占两行；数字仍是按钮，直接落到能干活的地方（筛选 / 复习）。
 *
 * 数字全部来自 `/api/stats/today`，前端不做二次统计（口径只写在后端一处）。
 * 「待整理·全库」的范围写死：仪表盘那张卡是「今天新增」，两处同名不同数会被当成算错。
 */
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'

import { useToday } from '../composables/useToday'

const router = useRouter()
// 数字是模块级单例（2-1）：采集、整理、交卷之后都会叫它刷新，这里只负责渲染
const { today, loadToday } = useToday()

onMounted(loadToday)

const num = (value) => (value === null || value === undefined ? '—' : value)

function goPending() {
  router.push({ path: '/', query: { status: 'pending' } })
}

function goReview() {
  router.push('/review')
}
</script>

<!-- 可访问名一律短：按名字找按钮的工具（读屏、Playwright）不该撞上「待整理 / 待复习
     连起来一长串」这种可访问名 —— 左栏的状态筛选也叫「待整理」，两者必须能分开 -->
<template>
  <div class="today-bar">
    <div class="today-pill">
      <span class="today-tag">今日</span>
      <button
        class="cell cell-btn"
        type="button"
        :aria-label="`待整理 ${num(today?.pending_total)} 条，全库，去筛选`"
        title="全库口径：还没整理的都在这里。点一下打开筛选"
        @click="goPending"
      >
        <!-- 这个数是**全库**（与仪表盘「今天新增」不同口径），标签里必须写明范围 -->
        <span class="cell-label">待整理·全库</span>
        <b>{{ num(today?.pending_total) }}</b>
      </button>
      <span class="sep" aria-hidden="true" />
      <button
        class="cell cell-btn"
        type="button"
        :aria-label="`待复习 ${num(today?.due_reviews)} 题，去复习`"
        title="打开复习队列"
        @click="goReview"
      >
        <span class="cell-label">待复习</span>
        <b :class="{ hot: (today?.due_reviews || 0) > 0 }">{{ num(today?.due_reviews) }}</b>
      </button>
      <span class="sep sep-streak" aria-hidden="true" />
      <span class="cell cell-streak">
        <span class="cell-label">连续</span>
        <b>{{ num(today?.streak_days) }}</b>
        <span class="cell-label">天</span>
      </span>
      <button
        class="more"
        type="button"
        title="打开完整仪表盘：正确率、连续天数、分类分布"
        @click="router.push('/dashboard')"
      >
        查看
        <span aria-hidden="true">→</span>
      </button>
    </div>
  </div>
</template>

<style scoped>
/* 胶囊行：与页面同底色，只在胶囊里放一张纸面 —— 读起来是「今天的摘要」，
   不是又一条压在列表上面的通栏状态栏 */
.today-bar {
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  padding: var(--space-3) var(--space-6) var(--space-1);
  background: var(--c-bg-0);
}

.today-pill {
  display: inline-flex;
  align-items: center;
  gap: var(--space-3);
  min-width: 0;
  max-width: 100%;
  padding: 4px var(--space-2) 4px var(--space-4);
  border: 1px solid var(--c-border);
  border-radius: 999px;
  background: var(--c-bg-1);
  font-size: var(--fs-sm);
  color: var(--c-text-3);
  white-space: nowrap;
}

.today-tag {
  flex: none;
  font-size: var(--fs-xs);
  font-weight: 600;
  letter-spacing: 0.04em;
  color: var(--c-primary-ink);
}

/* 段间竖线：比留白更轻、比再加一档间距更省位置 */
.sep {
  width: 1px;
  height: 12px;
  flex: none;
  background: var(--c-border);
}

.cell {
  flex: none;
  display: inline-flex;
  align-items: baseline;
  gap: 5px;
  color: var(--c-text-3);
}

.cell-label {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  white-space: nowrap;
}

/* 两格可点：不加下划线，靠 hover 底色与文字变深提示「这里能点」 */
.cell-btn {
  padding: 3px 6px;
  border: 0;
  border-radius: 999px;
  background: transparent;
  font: inherit;
  color: var(--c-text-3);
  cursor: pointer;
  transition: background var(--dur-fast) var(--ease-out);
}

.cell-btn:hover {
  background: var(--c-bg-2);
}

.cell-btn:focus-visible,
.more:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.cell b {
  font-size: var(--fs-md);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--c-text-1);
}

.cell b.hot {
  color: var(--c-primary-ink);
}

.more {
  flex: none;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px var(--space-3);
  border: 0;
  border-radius: 999px;
  background: transparent;
  font: inherit;
  font-size: var(--fs-sm);
  color: var(--c-text-2);
  cursor: pointer;
  transition: background var(--dur-fast) var(--ease-out);
}

.more:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

/* ── 手机档 ──
   一行放不下四段：连续天数收进仪表盘（点「查看」就在那一屏），胶囊不再横向滚动。 */
@media (max-width: 899px) {
  .today-bar {
    padding: var(--space-2) var(--space-3) 0;
  }

  .today-pill {
    width: 100%;
    gap: var(--space-2);
    padding: 3px 6px 3px var(--space-3);
    overflow: hidden;
  }

  /* v0.7 画板 06：手机也显示「连续 7 天」（一行放得下，不横向滚） */
  .today-pill {
    gap: 6px;
  }

  .cell {
    gap: 3px;
  }

  .cell-label {
    font-size: var(--fs-xs);
  }

  .cell b {
    font-size: var(--fs-sm);
  }

  .more {
    margin-left: auto;
    padding: 4px var(--space-2);
  }
}
</style>
