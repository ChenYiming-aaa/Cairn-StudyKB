<script setup>
/**
 * 阅读记录列表 · 标题展示方案对比（仅开发期 `/#/list-lab`，正式构建不进包）。
 *
 * 用真实组件 ReadingRecordRow 并排渲染四种方案 × 四种标题长度 × 两种宽度（桌面弹窗 680px / 手机弹窗 350px），
 * 供 Playwright 量测：是否截断、占几行、行高、横向溢出、元信息是否始终可见。
 * 结论与实测数据见 `docs/dev/阅读记录与账户-v0.9.md`。
 */
import ReadingRecordRow from '../components/list/ReadingRecordRow.vue'

const SCHEMES = [
  { id: 'a', name: 'A · 单行省略', note: '一行放不下就省略，悬停看完整标题（title 提示）。最省高度，长标题必须悬停。' },
  { id: 'b', name: 'B · 两行截断', note: '最多两行，超出裁切，悬停看完整标题。高度可控，仍会藏字。' },
  { id: 'c', name: 'C · 全文换行', note: '标题完整换行、绝不丢字；超长标题会把行明显撑高。' },
  { id: 'd', name: 'D · 两行 + 按需展开（采用）', note: '默认两行；被截断才出现「展开」，点开看完整标题、可收起，短中标题没有多余按钮。' },
]

const TITLES = [
  { len: 'short', label: '短标题', title: '番茄工作法' },
  { len: 'medium', label: '中等标题', title: '间隔重复为什么比集中复习记得更牢？' },
  { len: 'long', label: '长标题', title: '深度工作实操笔记：如何在充满打扰的日常里保住整块专注时间' },
  {
    len: 'extra',
    label: '超长标题',
    title:
      '从输入到输出的完整学习闭环：如何把读到的好文章、看过的视频和零散想法整理成能检索、能复习、能举一反三的个人知识体系（附每周复盘清单、常见误区，以及每周整理、每月回顾和考前冲刺三种场景下的操作步骤与工具清单）',
  },
]

const FRAMES = [
  { id: 'wide', label: '桌面弹窗', width: 680 },
  { id: 'narrow', label: '手机弹窗', width: 350 },
]

const PERCENTS = [0.62, 0.38, 1, 0.16]

const records = TITLES.map((entry, index) => ({
  item_id: index + 1,
  title: entry.title,
  len: entry.len,
  category: index % 2 === 0 ? '学习方法' : '效率工具',
  progress: PERCENTS[index],
  percent: Math.round(PERCENTS[index] * 100),
  completed: PERCENTS[index] >= 0.98,
  updated_at: `2026-12-${String(19 - index).padStart(2, '0')}T09:3${index}:00+08:00`,
}))
</script>

<template>
  <div class="list-lab">
    <header class="lab-head">
      <h1>阅读记录 · 标题展示方案对比</h1>
      <p>四种标题长度 × 四种展示方案 × 两种宽度；同一组件 ReadingRecordRow，仅 scheme 不同。</p>
    </header>

    <div class="lab-frames">
      <section
        v-for="frame in FRAMES"
        :key="frame.id"
        class="lab-frame"
        :style="{ width: `${frame.width}px` }"
      >
        <h2 class="frame-title">{{ frame.label }} · 内容宽 {{ frame.width }}px</h2>
        <div
          v-for="scheme in SCHEMES"
          :key="scheme.id"
          class="lab-scheme"
          :data-scheme="scheme.id"
        >
          <h3 class="scheme-name">{{ scheme.name }}</h3>
          <p class="scheme-note">{{ scheme.note }}</p>
          <ul class="rr-list">
            <ReadingRecordRow
              v-for="record in records"
              :key="record.item_id"
              :record="record"
              :scheme="scheme.id"
              :data-len="record.len"
            />
          </ul>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.list-lab {
  min-height: 100vh;
  padding: var(--space-6);
  background: var(--c-bg-0);
  color: var(--c-text-1);
}

.lab-head {
  max-width: 1100px;
  margin-bottom: var(--space-6);
}

.lab-head h1 {
  margin: 0 0 var(--space-2);
  font-size: var(--fs-xl);
  font-weight: 600;
}

.lab-head p {
  margin: 0;
  font-size: var(--fs-sm);
  color: var(--c-text-2);
}

.lab-frames {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-6);
  align-items: flex-start;
}

/* content-box：JS 里给的 width 就是列表内容宽，量测口径与真实弹窗正文一致 */
.lab-frame {
  box-sizing: content-box;
  flex: none;
  max-width: 100%;
  padding: var(--space-4);
  border: 1px dashed var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-bg-1);
}

.frame-title {
  margin: 0 0 var(--space-4);
  font-size: var(--fs-md);
  font-weight: 600;
}

.lab-scheme + .lab-scheme {
  margin-top: var(--space-6);
}

.scheme-name {
  margin: 0 0 var(--space-1);
  font-size: var(--fs-sm);
  font-weight: 600;
}

.scheme-note {
  margin: 0 0 var(--space-2);
  font-size: var(--fs-xs);
  line-height: var(--lh-body);
  color: var(--c-text-3);
}

.rr-list {
  margin: 0;
  padding: 0;
  list-style: none;
  border-top: 1px solid var(--c-border);
}
</style>
