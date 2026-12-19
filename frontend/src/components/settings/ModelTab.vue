<script setup>
/**
 * 设置窗口的「模型」tab（M6 T6.6；v0.10 按设计稿重排为纸感卡片）。
 *
 * 结构：顶部「当前生效」摘要 → 模型服务卡 → 四任务矩阵。
 * 保存策略是**即时保存**（改完 300ms 防抖 PATCH），没有「保存」按钮 ——
 * 数据在 `useSettings` 里，切 tab / 关窗口前会 flush。
 */
import { computed, onMounted } from 'vue'

import { useSettings } from '../../composables/useSettings'
import Skeleton from '../../ui/Loading.vue'
import ProviderForm from './ProviderForm.vue'
import TaskMatrix from './TaskMatrix.vue'

const { settings, loading, error, update, replace, load } = useSettings()

const providers = computed(() => settings.value?.llm?.providers || {})
const tasks = computed(() => settings.value?.llm?.tasks || {})
const providerIds = computed(() => Object.keys(providers.value))

const AGENT_NAMES = { organizer: '整理', asker: '问答', quizzer: '出题', grader: '批改' }
const EFFORT_NAMES = { none: '关', low: '低', medium: '中', high: '高' }

/** 「现在到底用什么」——用户改完最想确认的就是这一行。
 *  2026-12-04：原来四个 chip 横排成一行「整理 · DeepSeek · deepseek-flash · 思考中」，
 *  挤在一起且「思考中」看不出是「思考强度：中」。改成一条一行、三个字段对齐的小表。 */
const summary = computed(() =>
  Object.entries(tasks.value).map(([agent, task]) => {
    const conf = providers.value[task.provider] || {}
    const effort = EFFORT_NAMES[task.effort] || task.effort
    return {
      agent: AGENT_NAMES[agent] || agent,
      provider: conf.label || task.provider,
      model: task.model || conf.models?.[0] || '默认',
      effortText: conf.supports_effort
        ? (task.effort === 'none' ? '不思考' : `思考 ${effort}`)
        : '不支持思考',
    }
  })
)

function onBaseUrl(pid, value) {
  update({ llm: { providers: { [pid]: { base_url: value } } } })
}

/** 用户在 provider 卡上点了「记住」才走这里：探测本身不写盘（S-1）。 */
function onModels(pid, list) {
  update({ llm: { providers: { [pid]: { models: list } } } })
}

function onSaved(next) {
  // 保存 Key 后服务端回了新全量；探测后只更新了模型列表，重新拉一次即可
  if (next) replace(next)
  else load(true)
}

function onTaskChange(patch) {
  update({ llm: { tasks: patch } })
}

onMounted(() => load())
</script>

<template>
  <div class="tab">
    <!-- 与「当前生效」那张卡同框同排：一行一个用途（用途 / 模型 / 力度）。
         配置读完就替换掉这几行，卡片位置不动 -->
    <div v-if="loading && !settings" class="now sk-now" role="status" aria-label="正在读取配置">
      <Skeleton variant="text" width="64px" height="10px" :index="0" />
      <div v-for="i in 3" :key="i" class="sk-now-row">
        <Skeleton variant="text" width="64px" height="10px" :index="i" />
        <Skeleton variant="text" width="128px" height="10px" :index="i" />
        <span class="sk-push"><Skeleton variant="text" width="44px" height="10px" :index="i" /></span>
      </div>
    </div>
    <p v-else-if="error" class="state bad">{{ error }}</p>

    <template v-else-if="settings">
      <section class="now" aria-label="当前生效的模型">
        <header class="now-head">
          <span class="now-title"><i class="dot" aria-hidden="true"></i>当前生效</span>
          <span class="now-sub">按任务挑模型</span>
          <span class="now-note">改动即时保存，下一次调用就生效</span>
        </header>
        <ul class="now-list">
          <li v-for="item in summary" :key="item.agent" class="now-item">
            <span class="now-agent">{{ item.agent }}</span>
            <span class="now-model">
              <span class="now-provider">{{ item.provider }}</span>
              <span class="now-sep" aria-hidden="true">·</span>
              <span class="now-name">{{ item.model }}</span>
            </span>
            <span class="now-eff">{{ item.effortText }}</span>
          </li>
        </ul>
      </section>

      <div class="section-row">
        <h4 class="section-title">模型服务 <span class="section-en">PROVIDERS</span></h4>
        <span class="section-note">Key 不回显，只显示已配置 / 未配置</span>
      </div>
      <div class="cards">
        <ProviderForm
          v-for="(pid, index) in providerIds"
          :key="pid"
          :pid="pid"
          :conf="providers[pid]"
          :default-open="index === 0"
          @base-url="(value) => onBaseUrl(pid, value)"
          @models="(list) => onModels(pid, list)"
          @saved="onSaved"
        />
      </div>

      <div class="section-row">
        <h4 class="section-title">每类任务用哪个模型 <span class="section-en">TASKS</span></h4>
        <span class="section-note">换服务商时，模型跟着换成它的默认值</span>
      </div>
      <TaskMatrix :tasks="tasks" :providers="providers" @change="onTaskChange" />
    </template>
  </div>
</template>

<style scoped>
.tab {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.state {
  margin: var(--space-6) 0;
  color: var(--c-text-3);
  font-size: var(--fs-sm);
}

.state.bad {
  color: var(--c-danger-ink);
}

/* ── 当前生效卡 ── */
.now {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 8px 14px;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-surface-1);
}

.sk-now {
  gap: var(--space-2);
  padding: 14px;
}

.sk-now-row {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.sk-push {
  margin-left: auto;
}

.now-head {
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
}

.now-title {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: var(--fs-xs);
  font-weight: 600;
  line-height: 18px;
  color: var(--c-text-1);
  white-space: nowrap;
}

.dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--c-success);
}

.now-sub {
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
  white-space: nowrap;
}

.now-note {
  margin-left: auto;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
  white-space: nowrap;
}

.now-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px 16px;
}

.now-item {
  display: grid;
  grid-template-columns: 28px minmax(0, 1fr) auto;
  align-items: center;
  gap: 8px;
  font-size: var(--fs-xs);
  line-height: 18px;
  min-width: 0;
}

.now-agent {
  font-weight: 500;
  color: var(--c-text-2);
}

.now-model {
  min-width: 0;
  display: flex;
  align-items: baseline;
  gap: 4px;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
  color: var(--c-text-1);
}

.now-sep {
  color: var(--c-text-3);
}

.now-name {
  overflow: hidden;
  text-overflow: ellipsis;
}

.now-eff {
  color: var(--c-text-3);
  white-space: nowrap;
}

/* ── 节标题行 ── */
.section-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  margin-top: 2px;
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: var(--fs-sm);
  font-weight: 600;
  line-height: 20px;
  color: var(--c-text-1);
  white-space: nowrap;
}

.section-en {
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 0.08em;
  line-height: 20px;
  color: var(--c-text-3);
}

.section-note {
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
  text-align: right;
}

.cards {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* ── 手机档：单列、收起右侧说明 ── */
@media (max-width: 899px) {
  .now-list {
    grid-template-columns: minmax(0, 1fr);
    gap: 6px;
  }

  .now-sub,
  .now-note,
  .section-note {
    display: none;
  }
}
</style>
