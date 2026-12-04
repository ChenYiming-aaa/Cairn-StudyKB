<script setup>
/**
 * 动效组件预览页（开发期用）。
 *
 * 六个新组件的现场演示：能看、能点、能用键盘试。路由只在 DEV 下注册，
 * 正式包不含这个页面（router/index.js 里与 demoRoutes 同一套条件注册）。
 */
import { ref } from 'vue'

import AnimatedTabs from '../ui/AnimatedTabs.vue'
import KnowledgeCard from '../ui/KnowledgeCard.vue'
import Loading from '../ui/Loading.vue'
import MorphDialog from '../ui/MorphDialog.vue'
import MorphIcon from '../ui/MorphIcon.vue'
import SpringButton from '../ui/SpringButton.vue'

const menuOpen = ref(false)
const dialogOpen = ref(false)
const tab = ref('summary')
const pressed = ref('')
const shown = ref(true)

const TABS = [
  { id: 'summary', label: '摘要与要点' },
  { id: 'note', label: '整理笔记', count: 3 },
  { id: 'raw', label: '原文' },
]

const CARDS = [
  {
    title: '间隔重复的复习节奏',
    summary: '在遗忘临界点之前复习一次，比连续重读十遍更省时间。关键是间隔要随熟练度拉长。',
    category: '学习方法',
    status: 'ready',
    review: 'due',
    mastery: 60,
  },
  {
    title: '费曼技巧：用输出倒逼输入',
    summary: '把学到的东西讲给外行听，讲不清的地方就是你没真懂的地方。',
    category: '学习方法',
    status: 'organizing',
    review: 'later',
    mastery: null,
  },
  {
    title: '遗忘曲线说了什么',
    summary: '遗忘在头两天最快，之后趋缓。所以复习要密集地排在开头。',
    category: '记忆方法',
    status: 'pending',
    review: 'none',
    mastery: null,
  },
]
</script>

<template>
  <div class="lab">
    <header class="lab-head">
      <h1>动效组件预览</h1>
      <p>开发期页面，正式包不含。键盘可试：Tab 进出对话框、方向键切页签、Esc 关闭。</p>
    </header>

    <section class="lab-sec">
      <h2>MorphIcon</h2>
      <p class="lab-note">路径变形（弹簧 bouncy）。点击或按 Enter / 空格。</p>
      <div class="lab-row">
        <MorphIcon v-model:open="menuOpen" label="展开导航" :size="20" />
        <MorphIcon v-model:open="menuOpen" label="展开导航（大）" :size="24" />
        <span class="lab-state">open = {{ menuOpen }}</span>
      </div>
    </section>

    <section class="lab-sec">
      <h2>SpringButton</h2>
      <p class="lab-note">按下微缩 + 弹簧回弹（snappy）。三种变体 × 三种尺寸。</p>
      <div class="lab-row">
        <SpringButton variant="primary" @click="pressed = 'primary'">采集内容</SpringButton>
        <SpringButton variant="ghost" @click="pressed = 'ghost'">重新生成</SpringButton>
        <SpringButton variant="danger" @click="pressed = 'danger'">删除这条内容</SpringButton>
      </div>
      <div class="lab-row">
        <SpringButton variant="primary" size="sm">小</SpringButton>
        <SpringButton variant="primary" size="md">中</SpringButton>
        <SpringButton variant="primary" size="lg">大</SpringButton>
        <SpringButton variant="ghost" icon="settings" label="设置" />
        <SpringButton variant="primary" loading>整理中</SpringButton>
        <SpringButton variant="primary" disabled>禁用</SpringButton>
      </div>
      <p v-if="pressed" class="lab-state">上次点的是：{{ pressed }}</p>
    </section>

    <section class="lab-sec">
      <h2>MorphDialog</h2>
      <p class="lab-note">
        从触发按钮的位置长出来，关闭时缩回。内容可滚动，Esc 关闭，焦点圈在对话框内。
      </p>
      <div class="lab-row">
        <MorphDialog v-model:open="dialogOpen" title="整理这条内容" trigger-text="开始整理">
          <p v-for="n in 24" :key="n">第 {{ n }} 段：这段内容是用来撑出滚动条的。</p>
          <template #footer>
            <SpringButton variant="ghost" @click="dialogOpen = false">取消</SpringButton>
            <SpringButton variant="primary" data-autofocus @click="dialogOpen = false">
              开始整理
            </SpringButton>
          </template>
        </MorphDialog>
      </div>
    </section>

    <section class="lab-sec">
      <h2>AnimatedTabs</h2>
      <p class="lab-note">指示器弹簧滑动（量位置驱动 x / width），面板淡入淡出且不抖。方向键 / Home / End。</p>
      <AnimatedTabs v-model="tab" :tabs="TABS">
        <template #summary>
          <p>摘要与要点：指示器从上一个页签滑过来，面板整体淡入。</p>
        </template>
        <template #note>
          <p>整理笔记：这段比上面长一些，用来看容器高度会不会抖。</p>
          <p>不会——新旧面板不同时存在于流里。</p>
        </template>
        <template #raw>
          <p>原文：最短的一段。</p>
        </template>
      </AnimatedTabs>
    </section>

    <section class="lab-sec">
      <h2>KnowledgeCard</h2>
      <p class="lab-note">悬停上浮 2px + 阴影（gentle，几乎不过冲）。三种变体。</p>
      <div class="lab-grid">
        <KnowledgeCard v-for="card in CARDS" :key="card.title" v-bind="card" />
      </div>
      <div class="lab-row" style="margin-top: 12px">
        <KnowledgeCard
          v-for="card in CARDS"
          :key="`c-${card.title}`"
          v-bind="card"
          variant="compact"
        />
      </div>
      <div class="lab-row" style="margin-top: 12px">
        <KnowledgeCard v-bind="CARDS[0]" variant="highlight" />
      </div>
    </section>

    <section class="lab-sec">
      <h2>Loading</h2>
      <p class="lab-note">骨架呼吸用弹簧循环（mirror），旋转走 CSS。</p>
      <div class="lab-row">
        <SpringButton variant="ghost" @click="shown = !shown">
          {{ shown ? '换成旋转' : '换成骨架' }}
        </SpringButton>
      </div>
      <div class="lab-row" style="align-items: flex-start">
        <div style="width: 280px">
          <Loading v-if="shown" mode="skeleton" :lines="3" />
          <Loading v-else mode="spinner" :size="24" />
        </div>
        <div style="width: 160px">
          <Loading mode="skeleton" variant="block" />
        </div>
        <Loading mode="skeleton" variant="circle" />
      </div>
    </section>
  </div>
</template>

<style scoped>
.lab {
  max-width: 920px;
  margin: 0 auto;
  padding: var(--space-8) var(--space-6) 96px;
  color: var(--c-text-1);
}

.lab-head h1 {
  margin: 0 0 var(--space-2);
  font-size: var(--fs-2xl);
  letter-spacing: var(--ls-title);
}

.lab-head p {
  margin: 0;
  color: var(--c-text-3);
  font-size: var(--fs-sm);
}

.lab-sec {
  margin-top: var(--space-8);
  padding-top: var(--space-6);
  border-top: 1px solid var(--c-border);
}

.lab-sec h2 {
  margin: 0 0 var(--space-1);
  font-size: var(--fs-lg);
}

.lab-note {
  margin: 0 0 var(--space-4);
  color: var(--c-text-3);
  font-size: var(--fs-sm);
}

.lab-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-3);
  margin-bottom: var(--space-3);
}

.lab-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: var(--space-3);
}

.lab-state {
  color: var(--c-text-3);
  font-size: var(--fs-xs);
  font-variant-numeric: tabular-nums;
}
</style>
