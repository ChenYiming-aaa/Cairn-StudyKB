<script setup>
/**
 * 四类任务的模型矩阵（M6 T6.6；v0.10 按设计稿改成纸感表卡）。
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
        class="input c-prov"
        :value="task(agent.id).provider"
        :aria-label="`${agent.name}用的服务`"
        @change="changeProvider(agent.id, $event.target.value)"
      >
        <option v-for="pid in providerIds" :key="pid" :value="pid">
          {{ providers[pid].label || pid }}
        </option>
      </select>

      <select
        v-if="modelsOf(agent.id).length"
        class="input c-model"
        :value="task(agent.id).model"
        :aria-label="`${agent.name}用的模型`"
        @change="emitChange(agent.id, 'model', $event.target.value)"
      >
        <option value="">默认（{{ modelsOf(agent.id)[0] }}）</option>
        <option v-for="m in modelsOf(agent.id)" :key="m" :value="m">{{ m }}</option>
      </select>
      <input
        v-else
        class="input mono c-model"
        :value="task(agent.id).model"
        placeholder="手动填模型名"
        spellcheck="false"
        :aria-label="`${agent.name}用的模型`"
        @change="emitChange(agent.id, 'model', $event.target.value.trim())"
      />

      <div class="seg c-eff" :class="{ off: !supportsEffort(agent.id) }">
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
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-surface-1);
  overflow: hidden;
}

.mhead,
.mrow {
  display: grid;
  grid-template-columns: 190px 130px minmax(0, 1fr) 136px;
  gap: 12px;
  align-items: center;
  padding: 0 14px;
}

.mhead {
  height: 26px;
  background: var(--c-bg-0);
  border-bottom: 1px solid var(--c-border);
  font-size: 11px;
  font-weight: 500;
  line-height: 16px;
  color: var(--c-text-3);
}

.mrow {
  min-height: 34px;
  padding-top: 3px;
  padding-bottom: 3px;
}

.mrow + .mrow {
  border-top: 1px solid var(--c-border);
}

.c-task {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 6px;
  min-width: 0;
  font-size: var(--fs-sm);
  line-height: 18px;
}

.c-task b {
  font-weight: 600;
  color: var(--c-text-1);
  white-space: nowrap;
}

.c-task small {
  color: var(--c-text-3);
  font-size: var(--fs-xs);
  line-height: 18px;
}

.mrow .input {
  min-width: 0;
  width: 100%;
  height: 30px;
  min-height: 30px;
  padding: 0 8px;
  border-radius: var(--radius-sm);
  font-size: var(--fs-sm);
  line-height: 18px;
}

.mono {
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
}

/* ── 思考强度：轨道 bg-2 + 选中白底 + 主色边 ── */
.seg {
  display: inline-flex;
  align-items: center;
  width: 100%;
  padding: 2px;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-bg-2);
}

.seg.off {
  opacity: 0.45;
}

.seg-btn {
  flex: 1;
  min-width: 0;
  height: 24px;
  padding: 0;
  border: 0;
  border-radius: 6px;
  background: transparent;
  color: var(--c-text-2);
  font-family: var(--font-ui);
  font-size: var(--fs-xs);
  line-height: 24px;
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.seg-btn:hover:not(:disabled) {
  color: var(--c-text-1);
}

.seg-btn.on {
  background: var(--c-surface-1);
  color: var(--c-primary-ink);
  font-weight: 600;
  box-shadow:
    0 0 0 1px var(--c-primary-border),
    var(--shadow-sm);
}

.seg-btn:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.seg-btn:disabled {
  cursor: not-allowed;
}

/* ── 手机档（≤899）：表格改成一组任务卡：名字占一行，三个控件并排 ── */
@media (max-width: 899px) {
  .matrix {
    display: flex;
    flex-direction: column;
    gap: 8px;
    border: 0;
    border-radius: 0;
    background: transparent;
    overflow: visible;
  }

  .mhead {
    display: none;
  }

  .mrow {
    grid-template-columns: 108px minmax(0, 1fr) 92px;
    gap: 8px;
    padding: 10px 12px;
    border: 1px solid var(--c-border);
    border-radius: var(--radius-md);
    background: var(--c-surface-1);
  }

  .mrow + .mrow {
    border-top: 1px solid var(--c-border);
  }

  .mrow .c-task {
    grid-column: 1 / -1;
    flex-wrap: wrap;
  }

  .mrow .input {
    height: 34px;
    min-height: 34px;
    font-size: var(--fs-xs);
  }

  .seg {
    height: 34px;
  }

  .seg-btn {
    height: 28px;
    line-height: 28px;
    font-size: 11px;
  }
}
</style>
