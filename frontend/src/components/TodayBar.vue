<script setup>
/**
 * 知识库页顶部的「今日」条（T7.4）。
 *
 * 原来「仪表盘」占一个导航位，1280 宽下七项挤得很紧。收成 5 项后，
 * 这里用一行三格把最常看的数字留在首屏：待整理 / 待复习 / 连续天数。
 * （第四格「今日专注」随番茄钟在 2026-11-17 移除。）
 * 点整条进完整仪表盘（`/dashboard`，路由还在，只是不再出现在导航里）。
 *
 * 数字全部来自 `/api/stats/today`，前端不做二次统计（口径只写在后端一处）。
 *
 * **数字要落到能干活的地方**（M1）：以前整条是一个按钮，点「待整理 12」只会进仪表盘，
 * 再点一次进未筛选的知识库首页 —— 数字是入口的样子，落点却不接住它。
 * 现在这两格各自是一个按钮，直接把筛选条件带过去；「详情 →」才进仪表盘。
 *
 * 2026-12-03 降密度：这一行是**上下文**，不是焦点。改前它顶着一个浅绿「今日」胶囊、
 * 12px 灰字和 38px 的条带底色，读起来像一条第三方的状态栏。现在去掉胶囊（「待整理·全库」
 * 自带范围，「连续 0 天」自带主语，胶囊只是重复），底色与页面同色只留一条分隔线，
 * 数字升一档让三个数成为这一行唯一的重音。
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
    <button
      class="cell cell-btn"
      type="button"
      :aria-label="`待整理 ${num(today?.pending_total)} 条，全库，去筛选`"
      title="全库口径：还没整理的都在这里。点一下打开筛选"
      @click="goPending"
    >
      <!-- 这个数是**全库**。仪表盘那张卡原先写的是「今天新增」，点进去落全库列表，
           两个同名不同数；2026-11-16 起两边统一为「待整理·全库」，标签里仍写明范围 -->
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
    <span class="sep" aria-hidden="true" />
    <span class="cell">
      <span class="cell-label">连续</span>
      <b>{{ num(today?.streak_days) }}</b>
      <span class="cell-label">天</span>
    </span>
    <button
      class="more"
      type="button"
      title="打开完整仪表盘：正确率、分类分布"
      @click="router.push('/dashboard')"
    >详情 →</button>
  </div>
</template>

<style scoped>
.today-bar {
  flex: 0 0 auto;
  display: flex;
  align-items: center;
  gap: var(--space-4);
  width: 100%;
  height: 44px;
  padding: 0 var(--space-6);
  border-bottom: 1px solid var(--c-border);
  /* 与内容区同底色：改前是 bg-1，顶栏/今日条/内容三层明度，读起来像三条叠起来的横幅 */
  background: var(--c-bg-0);
  font-size: var(--fs-sm);
  color: var(--c-text-3);
  text-align: left;
}

/* 三段之间的竖线：比留白更轻、比再加一档间距更省位置 */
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
  gap: var(--space-2);
  color: var(--c-text-3);
}

.cell-label {
  font-size: var(--fs-sm);
  color: var(--c-text-3);
  white-space: nowrap;
}

/* 两格可点：不加下划线，靠 hover 底色与文字变主色提示「这里能点」 */
.cell-btn {
  padding: var(--space-1) var(--space-2);
  margin: 0 calc(var(--space-2) * -1);
  border: 0;
  border-radius: var(--radius-sm);
  background: transparent;
  font: inherit;
  color: var(--c-text-3);
  cursor: pointer;
}

.cell-btn:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.cell-btn:focus-visible,
.more:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.cell b {
  font-size: var(--fs-lg);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--c-text-1);
}

.cell b.hot {
  color: var(--c-primary-ink);
}

.more {
  margin-left: auto;
  padding: var(--space-1) var(--space-2);
  border: 0;
  border-radius: var(--radius-sm);
  background: transparent;
  font: inherit;
  color: var(--c-text-3);
  cursor: pointer;
}

.more:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

/* ── 手机档 ──
   这一行在 390 宽下会差 20–30px：三段数字 + 「详情 →」挤不下，硬排会把「详情 →」切掉半个字。
   两个动作：间距收一档，并允许整行横向滑动（滚到底就露出「详情 →」）——
   不折行，因为折行后这四段会变成两行三段的碎片，比截断更难读。 */
@media (max-width: 899px) {
  .today-bar {
    gap: var(--space-2);
    height: 42px;
    padding: 0 var(--space-3);
    overflow-x: auto;
    scrollbar-width: none;
  }

  .today-bar::-webkit-scrollbar {
    display: none;
  }

  .cell {
    gap: 4px;
  }

  .cell b {
    font-size: var(--fs-md);
  }

  .cell-label {
    font-size: var(--fs-xs);
  }

  .more {
    padding: var(--space-1);
  }
}
</style>
