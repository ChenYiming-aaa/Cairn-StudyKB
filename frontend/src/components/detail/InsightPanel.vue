<script setup>
/**
 * 内容概览面板（详情页的数据层）。
 *
 * 借鉴 GitHub 仓库页的信息架构：页头给出「这是什么 + 能做什么」，
 * 数据摘要贴着页头展开，正文保持干净的阅读宽度。
 *
 * 三条设计取舍：
 * 1. **可折叠**。读长文时这块占的几百像素是实打实的，不该永远压在上面。
 *    折叠后仍留一条进度条与一句结论，状态不会因为收起而丢失。
 * 2. **不堆卡片**。整块是一张面板内部的网格，不是六个浮起的卡片堆——
 *    卡片堆叠会让页面看起来像组件演示而不是工作界面。
 * 3. **动效只用一个**。展开/收起走高度的话会触发重排，这里改用透明度 + 位移，
 *    并且只动 transform / opacity。
 */
import { ref } from 'vue'
import { vAutoAnimate } from '@formkit/auto-animate/vue'

import Icon from '../../ui/Icon.vue'
import { autoAnimateOptions } from '../../utils/motion'

const props = defineProps({
  title: { type: String, default: '内容概览' },
  // 折叠后仍要看得见的那句话，例如「4 / 6 步已完成」
  headline: { type: String, default: '' },
  percent: { type: Number, default: 0 },
  /**
   * 初始是否收起。2026-12-03：详情页按状态传值 —— 已整理的内容进来是为了**读**，
   * 这块 300px 高的概览压在正文上面，首屏只剩标题和一张数据卡；待整理 / 整理中的内容
   * 进来是为了**做下一步**，概览就是任务面板，必须展开。
   * 组件本身不判断状态：它不知道 `item`，也不该知道。
   */
  defaultCollapsed: { type: Boolean, default: false },
  /**
   * 竖排版（2026-12-11）：详情页把这块从「压在正文上面的一片」改成**右侧一栏**，
   * 于是它只剩 236px 宽 —— 原来的「主区 + 300px 侧栏」两列在这个宽度里放不下，
   * 主区会被挤成一条。竖排版把两块叠起来，侧栏的左边框改成上分隔线。
   */
  column: { type: Boolean, default: false },
})

const collapsed = ref(props.defaultCollapsed)
/** 展开/收起的高度过渡：时长读 --dur-enter，减少动效时归零 */
const bodyMotion = autoAnimateOptions()
</script>

<template>
  <section
    v-auto-animate="bodyMotion"
    class="insight"
    :class="{ 'is-collapsed': collapsed, 'is-column': column }"
  >
    <header class="insight-head">
      <button
        class="insight-toggle"
        type="button"
        :aria-expanded="collapsed ? 'false' : 'true'"
        @click="collapsed = !collapsed"
      >
        <Icon :name="collapsed ? 'chevron-right' : 'chevron-down'" :size="16" />
        <span class="insight-title">{{ title }}</span>
      </button>

      <span v-if="headline" class="insight-headline">{{ headline }}</span>

      <!-- 折叠后仍保留的进度线索：一条细条，不占高度 -->
      <span class="insight-meter" role="img" :aria-label="`已完成 ${percent}%`">
        <span class="insight-meter-fill" :style="{ transform: `scaleX(${percent / 100})` }" />
      </span>
    </header>

    <!-- v-if 而不是 v-show：auto-animate 只对「子节点增删」做高度过渡，v-show 改动的是
         同一节点的 display，库看不到这次变化。面板里没有需要保留状态的表单控件。 -->
    <div v-if="!collapsed" class="insight-body">
      <div class="insight-main">
        <slot />
      </div>
      <aside class="insight-side">
        <slot name="side" />
      </aside>
    </div>
  </section>
</template>

<style scoped>
.insight {
  flex: none;
  margin-bottom: var(--space-4);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-surface-1);
  overflow: hidden;
}

.insight-head {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-bottom: 1px solid transparent;
}

.insight:not(.is-collapsed) .insight-head {
  border-bottom-color: var(--c-border);
}

.insight-toggle {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  padding: 2px var(--space-1);
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--c-text-2);
  font-family: var(--font-ui);
  font-size: var(--fs-sm);
  font-weight: 600;
  cursor: pointer;
}

.insight-toggle:hover {
  color: var(--c-text-1);
}

.insight-toggle:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.insight-title {
  display: block;
  white-space: nowrap;
}

.insight-headline {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

/* 进度条推到最右，宽度自适应：折叠与否都占满剩余空间 */
.insight-meter {
  flex: 1;
  min-width: 40px;
  height: 3px;
  margin-left: auto;
  border-radius: 999px;
  background: var(--c-bg-2);
  overflow: hidden;
}

.insight-meter-fill {
  display: block;
  height: 100%;
  border-radius: 999px;
  background: var(--c-primary);
  /* 整宽 + scaleX：与另外五处进度条同一做法。`width` 过渡每帧触发布局，
     而这条进度在折叠状态下也一直挂在详情页顶部。 */
  width: 100%;
  transform-origin: left center;
  transition: transform var(--dur-progress) var(--ease-out);
}

.insight-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(240px, 300px);
  gap: var(--space-5);
  padding: var(--space-4);
}

.insight-main {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
}

.insight-side {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
  padding-left: var(--space-5);
  border-left: 1px solid var(--c-border);
}

/* 窄窗：两列并一列，侧栏的左边框改成上分隔线 */
@media (max-width: 1080px) {
  .insight-body {
    grid-template-columns: minmax(0, 1fr);
    gap: var(--space-4);
  }

  .insight-side {
    padding-left: 0;
    padding-top: var(--space-4);
    border-left: none;
    border-top: 1px solid var(--c-border);
  }
}

/* 竖排版：详情页右侧那一栏（236px）。它没有「窄窗」这一说 ——
   宽度由外面那列决定，与视口无关，所以不受上面那条媒体查询的约束。 */
.insight.is-column {
  margin-bottom: 0;
}

.insight.is-column .insight-body {
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-3);
  padding: var(--space-3);
}

.insight.is-column .insight-side {
  padding-left: 0;
  padding-top: var(--space-3);
  border-left: none;
  border-top: 1px solid var(--c-border);
}

/* 竖向进度条在最右，头部两段文字在 236px 里会互相挤：
   标题不缩、结论可截断、进度占剩下的宽度 */
.insight.is-column .insight-head {
  gap: var(--space-2);
  padding: var(--space-2);
}

/* 216px 的侧栏里，「内容概览 + 2 / 4 步已完成 + 进度条」三样放不进一行：
   结论字被裁成半个。这条结论本来就写在下面两个环的 caption 里（完善度 2/4 步），
   侧栏这一版只留标题 + 进度条，头部不再复述一遍。 */
.insight.is-column .insight-headline {
  display: none;
}

@media (prefers-reduced-motion: reduce) {
  .insight-meter-fill {
    transition: none;
  }
}
</style>
