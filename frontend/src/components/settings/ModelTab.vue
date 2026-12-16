<script setup>
/**
 * 设置窗口的「模型」tab（M6 T6.6）。
 *
 * 结构：顶部「当前生效」摘要 → 两张 provider 卡 → 四任务矩阵。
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
      <Skeleton variant="text" width="52px" height="10px" :index="0" />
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
          <span class="now-title">NOW <i>//</i> 当前生效</span>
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

      <h4 class="section">PROVIDERS <i>//</i> 模型服务</h4>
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

      <h4 class="section">TASKS <i>//</i> 每类任务用哪个模型</h4>
      <TaskMatrix :tasks="tasks" :providers="providers" @change="onTaskChange" />
    </template>
  </div>
</template>

<style scoped>
.tab {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.state {
  margin: var(--space-6) 0;
  color: var(--tac-text-3);
  font-size: var(--fs-sm);
}

.state.bad {
  color: var(--tac-accent-ink);
}

.now {
  padding: 12px 14px 13px;
  border: 1px solid var(--tac-line);
  border-left: 2px solid var(--tac-accent);
  border-radius: 0;
  background:
    linear-gradient(90deg, color-mix(in srgb, var(--c-primary) 10%, transparent), transparent 42%),
    var(--tac-panel);
  box-shadow: var(--tac-shadow-panel);
}

/* 骨架沿用「当前生效」这张卡的底色与内边距：读到的配置本来就落在这个框里 */
.now.sk-now {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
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
  align-items: baseline;
  gap: var(--space-3);
  margin-bottom: 8px;
}

.now-title {
  font-family: var(--tac-mono);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.1em;
  color: var(--tac-accent-ink);
}

.now-title i,
.section i {
  font-style: normal;
  color: var(--tac-accent-ink);
}

/* 一条任务一行：任务名 / 服务·模型 / 思考强度。宽屏排两列，窄窗一列。 */
.now-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 1px;
  border-radius: 0;
  overflow: hidden;
  background: var(--tac-line);
}

.now-item {
  display: grid;
  grid-template-columns: 40px minmax(0, 1fr) auto;
  align-items: center;
  gap: var(--space-2);
  padding: 7px 10px;
  background: var(--tac-panel-2);
  font-size: var(--fs-xs);
}

.now-agent {
  font-weight: 700;
  color: var(--tac-text);
}

.now-model {
  min-width: 0;
  display: flex;
  align-items: baseline;
  gap: 4px;
  overflow: hidden;
  white-space: nowrap;
  text-overflow: ellipsis;
}

.now-provider {
  color: var(--tac-text-2);
}

.now-sep {
  color: var(--tac-accent);
}

.now-name {
  color: var(--tac-text);
  font-family: var(--tac-mono);
  overflow: hidden;
  text-overflow: ellipsis;
}

.now-eff {
  color: var(--tac-text-3);
  white-space: nowrap;
}

.cards {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.section {
  margin: 4px 0 -4px;
  font-family: var(--tac-mono);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.1em;
  color: var(--tac-text-2);
}
</style>
