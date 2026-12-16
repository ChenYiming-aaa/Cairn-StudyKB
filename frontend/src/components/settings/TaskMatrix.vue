<script setup>
/**
 * 四类任务的模型矩阵（M6 T6.6）。
 *
 * 一行一个任务：整理 / 问答 / 出题 / 批改。改完即时保存（父组件做 300ms 防抖），
 * **下一次调用就生效**，不需要重启 —— 这里不做「应用」按钮，因为用户不会记得点。
 *
 * 「思考强度」在该 provider 不支持时置灰，并说明原因（很多第三方网关会 400，见 ADR-026）。
 */
import { computed } from 'vue'

const props = defineProps({
  tasks: { type: Object, required: true },
  providers: { type: Object, required: true },
})
const emit = defineEmits(['change'])

const AGENTS = [
  { id: 'organizer', name: '整理', desc: '重写标题、摘要、要点、笔记' },
  { id: 'asker', name: '问答', desc: '对整库提问，带引用' },
  { id: 'quizzer', name: '出题', desc: '按内容生成题目' },
  { id: 'grader', name: '批改', desc: '简答判分与讲解' },
]

const EFFORTS = [
  { id: 'none', name: '关' },
  { id: 'low', name: '低' },
  { id: 'medium', name: '中' },
  { id: 'high', name: '高' },
]

const providerIds = computed(() => Object.keys(props.providers || {}))

function task(agent) {
  return props.tasks?.[agent] || { provider: 'deepseek', model: '', effort: 'low' }
}

function conf(agent) {
  return props.providers?.[task(agent).provider] || {}
}

function modelsOf(agent) {
  return conf(agent).models || []
}

function supportsEffort(agent) {
  return Boolean(conf(agent).supports_effort)
}

function emitChange(agent, key, value) {
  emit('change', { [agent]: { [key]: value } })
}

/** 换 provider：模型跟着换（新 provider 的默认模型），否则会拿着 A 的名字问 B */
function changeProvider(agent, pid) {
  const models = props.providers?.[pid]?.models || []
  emitChange(agent, 'provider', pid)
  emitChange(agent, 'model', models[0] || '')
  if (!props.providers?.[pid]?.supports_effort) emitChange(agent, 'effort', 'none')
}
</script>

<template>
  <div class="matrix">
    <div class="mhead">
      <span class="c-task">任务</span>
      <span class="c-prov">服务</span>
      <span class="c-model">模型</span>
      <!-- 「思考强度」不是通用词：加一句解释在这儿，比改长表头更省地方（M12 审计 §2 第 26 条） -->
      <span class="c-eff" title="让模型先推理再回答：越强越慢，也越贵；不确定就留「关」">思考强度</span>
    </div>

    <div v-for="agent in AGENTS" :key="agent.id" class="mrow">
      <div class="c-task">
        <b>{{ agent.name }}</b>
        <small>{{ agent.desc }}</small>
      </div>

      <select
        class="input"
        :value="task(agent.id).provider"
        @change="changeProvider(agent.id, $event.target.value)"
      >
        <option v-for="pid in providerIds" :key="pid" :value="pid">
          {{ providers[pid].label || pid }}
        </option>
      </select>

      <select
        v-if="modelsOf(agent.id).length"
        class="input"
        :value="task(agent.id).model"
        @change="emitChange(agent.id, 'model', $event.target.value)"
      >
        <option value="">默认（{{ modelsOf(agent.id)[0] }}）</option>
        <option v-for="m in modelsOf(agent.id)" :key="m" :value="m">{{ m }}</option>
      </select>
      <input
        v-else
        class="input mono"
        :value="task(agent.id).model"
        placeholder="手动填模型名"
        spellcheck="false"
        @change="emitChange(agent.id, 'model', $event.target.value.trim())"
      />

      <div class="seg" :class="{ off: !supportsEffort(agent.id) }">
        <button
          v-for="e in EFFORTS"
          :key="e.id"
          class="seg-btn"
          :class="{ on: task(agent.id).effort === e.id }"
          type="button"
          :disabled="!supportsEffort(agent.id)"
          :title="supportsEffort(agent.id) ? '' : '该服务不支持这个参数，选了也不会生效'"
          @click="emitChange(agent.id, 'effort', e.id)"
        >
          {{ e.name }}
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
.matrix {
  position: relative;
  border: 1px solid var(--tac-line);
  border-radius: 0;
  background: var(--tac-panel);
  padding: 4px 12px 10px;
  box-shadow: var(--tac-shadow-panel);
}

.matrix::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 38px;
  height: 2px;
  background: linear-gradient(90deg, var(--tac-accent), transparent);
}

.mhead,
.mrow {
  display: grid;
  grid-template-columns: 132px 150px minmax(0, 1fr) 150px;
  gap: var(--space-2);
  align-items: center;
}

.mhead {
  padding: 8px 4px 6px;
  font-family: var(--tac-mono);
  font-size: 10px;
  letter-spacing: 0.1em;
  color: var(--tac-text-3);
  border-bottom: 1px solid var(--tac-line);
}

.mrow {
  padding: 9px 4px;
  border-bottom: 1px dashed var(--c-border);
}

.mrow:last-of-type {
  border-bottom: none;
}

.c-task {
  display: flex;
  flex-direction: column;
  gap: 1px;
  font-size: var(--fs-sm);
  min-width: 0;
}

.c-task b {
  font-weight: 700;
  color: var(--tac-text);
}

.c-task small {
  color: var(--tac-text-3);
  font-size: var(--fs-xs);
  line-height: 1.4;
}

.mrow .input {
  min-width: 0;
  width: 100%;
}

.mono {
  font-family: var(--tac-mono);
}

.seg {
  display: inline-flex;
  border: 1px solid var(--tac-line);
  border-radius: 0;
  background: var(--tac-inset);
  overflow: hidden;
}

.seg.off {
  opacity: 0.45;
}

.seg-btn {
  flex: 1;
  padding: 5px 0;
  border: none;
  background: transparent;
  color: var(--tac-text-2);
  font-size: var(--fs-xs);
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.seg-btn:hover:not(:disabled) {
  color: var(--tac-text);
}

.seg-btn + .seg-btn {
  border-left: 1px solid var(--tac-line);
}

.seg-btn.on {
  background: linear-gradient(
    180deg,
    color-mix(in srgb, var(--c-primary) 28%, transparent),
    color-mix(in srgb, var(--c-primary) 12%, transparent)
  );
  color: var(--tac-text);
  font-weight: 700;
  box-shadow: inset 0 0 0 1px var(--tac-accent-line);
}

.seg-btn:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 2px var(--tac-accent);
}

.seg-btn:disabled {
  cursor: not-allowed;
}

/* 手机档：四列表格在 390 宽下放不下，改成「任务占一行、两个下拉并排、强度占一行」 */
@media (max-width: 699px) {
  .mhead {
    display: none;
  }

  .mrow {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
    gap: 8px;
    padding: 10px 2px;
  }

  .mrow .c-task {
    grid-column: 1 / -1;
    flex-direction: row;
    align-items: baseline;
    flex-wrap: wrap;
    gap: 8px;
  }

  .mrow .seg {
    grid-column: 1 / -1;
  }
}
</style>
