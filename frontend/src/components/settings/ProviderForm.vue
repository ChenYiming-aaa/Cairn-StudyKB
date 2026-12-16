<script setup>
/**
 * 单个 provider 的配置卡（M6 T6.6）。
 *
 * 引导页（T6.9）与设置窗口共用这一个组件 —— 「两处各写一套表单」是 M6 明令禁止的事，
 * 因为两边的校验、提示、错误文案一旦分叉，用户会看到「同样的 Key 这里能存那里不能」。
 *
 * 硬约束：**Key 绝不回显**。输入框永远是空白，只显示「已配置 / 未配置」（红线 7）。
 *
 * 2026-12-04 重排：原来四行输入框从上到下排，用户看不出「这个服务能干什么」。
 * 现在头一行是服务说明，正文分三段：接口地址（带官方写法与一键恢复）、
 * 模型（名字 + 能力 + 用途）、连通性（探测）。说明文字全部来自 `providerFacts.js`
 * —— 那是按 DeepSeek 官网 2026-12 的文档核对的，改官网才改那里。
 */
import { computed, ref, watch } from 'vue'

import { api, friendlyMessage } from '../../api/client'
import { useToast } from '../../composables/useToast'
import { factsOf, modelFact } from './providerFacts'

const props = defineProps({
  pid: { type: String, required: true },
  conf: { type: Object, required: true },
  defaultOpen: { type: Boolean, default: false },
})
const emit = defineEmits(['base-url', 'saved', 'models'])

const toast = useToast()
const facts = computed(() => factsOf(props.pid))
const baseUrl = ref(props.conf.base_url || '')
const apiKey = ref('')
const saving = ref(false)
const probing = ref(false)
const probe = ref(null)   // {ok, models, latency_ms, error_code, hint}
const probeUrl = ref('')  // 探测时用的地址：判断"这份列表能不能算在当前地址头上"
const open = ref(props.defaultOpen)

// 保存 Key 之后服务端会返回新配置（has_key 变 true），同步一下地址输入框
watch(() => props.conf.base_url, (value) => {
  if (!baseUrl.value) baseUrl.value = value || ''
})

const models = computed(() => props.conf.models || [])
const canProbe = computed(() => Boolean((baseUrl.value || '').trim()))
// 探测到列表，但和已保存的不一样 → 给一个明确的「记住」动作（S-1：不自动写盘）
const canRemember = computed(() => {
  const found = probe.value?.models || []
  if (!probe.value?.ok || !found.length) return false
  const saved = models.value
  return found.length !== saved.length || found.some((m) => !saved.includes(m))
})
// 地址与服务商官方地址不同时，给一个一键回到官方地址的出口
const canResetBase = computed(
  () => Boolean(facts.value.fallbackBaseUrl) && baseUrl.value.trim() !== facts.value.fallbackBaseUrl
)

/** 模型行：名字 + 能认出来的官网说明；认不出就只显示名字（不编造能力） */
const modelRows = computed(() =>
  models.value.map((name) => ({ name, fact: modelFact(props.pid, name) }))
)

function useDefaultBase() {
  baseUrl.value = facts.value.fallbackBaseUrl
  commitBase()
}

function commitBase() {
  const value = baseUrl.value.trim()
  if (value === (props.conf.base_url || '')) return
  emit('base-url', value)
}

async function saveKey() {
  if (!apiKey.value.trim()) {
    toast.error('先填 API Key，再探测')
    return
  }
  saving.value = true
  try {
    const res = await api.saveProvider({
      provider: props.pid,
      api_key: apiKey.value.trim(),
      base_url: baseUrl.value.trim(),
    })
    apiKey.value = ''
    emit('saved', res.settings)
    // 地址没换过才把探测到的列表一起存：换了地址，那份列表就不属于它了。
    // 不额外弹提示 —— 保存 Key 的提示已经说了「已保存」。
    const found = probe.value?.models || []
    if (found.length && probeUrl.value === baseUrl.value.trim()) emit('models', found)
    toast.ok(`${props.conf.label} 的 Key 已保存，下一次调用就生效`)
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    saving.value = false
  }
}

/** 把探测到的模型列表交给父组件去存 —— 必须用户点，探测本身不写任何文件。 */
function rememberModels() {
  const found = probe.value?.models || []
  if (!found.length) return
  emit('models', found)
  toast.ok(`已记住 ${found.length} 个模型，下拉框里可以直接选`)
}

async function runProbe() {
  probing.value = true
  probe.value = null
  probeUrl.value = ''
  try {
    probe.value = await api.probeProvider({
      provider: props.pid,
      base_url: baseUrl.value.trim(),
      api_key: apiKey.value.trim(),
    })
    probeUrl.value = baseUrl.value.trim()
    if (probe.value.ok) {
      const count = probe.value.models.length
      toast.ok(`探测成功：${count ? `${count} 个模型 · ` : ''}${probe.value.latency_ms}ms`)
    }
  } catch (err) {
    probe.value = { ok: false, error_code: err.code, hint: friendlyMessage(err) }
  } finally {
    probing.value = false
  }
}
</script>

<template>
  <section class="pcard" :class="{ collapsed: !open }">
    <header class="pcard-head" @click="open = !open">
      <!-- 折叠开关做成真按钮：原来是一个 aria-hidden 的 ▾ 字符，整行虽可点，
           但键盘和读屏都够不着（Tab 跳不过去、不知道该行可展开）。
           外面那层 @click 留着是为了手机上整行都能点，代价是按钮自己要 stop。 -->
      <button
        type="button"
        class="chev"
        :aria-expanded="open"
        :aria-controls="'pcard-body-' + pid"
        :aria-label="(conf.label || pid) + (open ? '：收起' : '：展开')"
        @click.stop="open = !open"
      >
        <span class="chev-glyph" :class="{ open }" aria-hidden="true">▸</span>
      </button>
      <div class="pcard-id">
        <h3 class="pcard-title">
          {{ conf.label || pid }}
          <span class="chip" :class="conf.has_key ? 'ok' : 'miss'">
            {{ conf.has_key ? 'Key 已配置' : 'Key 未配置' }}
          </span>
        </h3>
        <!-- 副标题只说「它现在连哪儿」：服务是什么、能干什么，下面的模型清单已经写了 -->
        <span class="pcard-sub">
          {{ conf.base_url || '未设置接口地址' }}
        </span>
      </div>
      <span class="spacer" />
      <span class="pcard-count">{{ models.length }} 个模型</span>
    </header>

    <div v-if="open" :id="'pcard-body-' + pid" class="pcard-body">
      <div v-if="facts.docsUrl || facts.keyUrl" class="meta-row">
        <a v-if="facts.docsUrl" :href="facts.docsUrl" target="_blank" rel="noreferrer">
          官方文档与价格 ↗
        </a>
        <a v-if="facts.keyUrl" :href="facts.keyUrl" target="_blank" rel="noreferrer">
          申请 Key ↗
        </a>
      </div>

      <div class="field">
        <div class="field-head">
          <span class="field-label">接口地址</span>
          <button
            v-if="canResetBase"
            class="link-btn"
            type="button"
            @click="useDefaultBase"
          >
            用官方地址
          </button>
        </div>
        <input
          v-model="baseUrl"
          class="input mono"
          :placeholder="facts.placeholder"
          spellcheck="false"
          aria-label="接口地址"
          @blur="commitBase"
          @keyup.enter="commitBase"
        />
      </div>

      <div class="field">
        <span class="field-label">API Key</span>
        <div class="key-row">
          <input
            v-model="apiKey"
            class="input mono"
            type="password"
            autocomplete="off"
            spellcheck="false"
            aria-label="API Key"
            :placeholder="conf.has_key ? '已配置，粘贴新 Key 可替换' : '粘贴 Key（sk-…）'"
            @keyup.enter="saveKey"
          />
          <!-- 保存中是异步的：按钮禁用挡住重复提交，环让人看见"还在写"，aria-busy 让读屏知道 -->
          <button
            class="btn btn-sm btn-primary"
            type="button"
            :disabled="saving"
            :aria-busy="saving"
            @click="saveKey"
          >
            <progress v-if="saving" class="spin" aria-hidden="true" />
            {{ saving ? '保存中…' : '保存 Key' }}
          </button>
        </div>
      </div>

      <div class="field">
        <span class="field-label">可选模型</span>
        <ul v-if="modelRows.length" class="model-list">
          <li v-for="row in modelRows" :key="row.name" class="model-row">
            <span class="m-name mono">{{ row.name }}</span>
            <template v-if="row.fact">
              <span class="m-title">{{ row.fact.title }}</span>
              <span
                v-for="tag in row.fact.tags"
                :key="tag"
                class="m-tag"
                :class="{ warn: tag === '已弃用' }"
              >
                {{ tag }}
              </span>
            </template>
          </li>
        </ul>
        <p v-else class="hint">尚未探测</p>
      </div>

      <div class="probe-row">
        <button
          class="btn btn-sm"
          type="button"
          :disabled="probing || !canProbe"
          :aria-busy="probing"
          :title="canProbe ? '列出对方模型并测一次延迟（只读，不改配置）' : '先填接口地址'"
          @click="runProbe"
        >
          <progress v-if="probing" class="spin" aria-hidden="true" />
          {{ probing ? '探测中…' : '探测' }}
        </button>
        <span v-if="probe && probe.ok" class="probe-ok">
          可用 · {{ probe.latency_ms }}ms<template v-if="probe.models.length">
            · {{ probe.models.length }} 个模型</template>
        </span>
        <span v-else-if="probe" class="probe-bad">
          {{ probe.hint || probe.error_code }}
        </span>
        <button
          v-if="canRemember"
          class="btn btn-sm"
          type="button"
          title="存下这些模型名，供下面的下拉框使用"
          @click="rememberModels"
        >
          记住这 {{ probe.models.length }} 个模型
        </button>
      </div>
    </div>
  </section>
</template>

<style scoped>
.pcard {
  position: relative;
  border: 1px solid var(--tac-line);
  border-radius: 0;
  background: var(--tac-panel-bg);
  overflow: hidden;
  transition: border-color var(--dur-fast) var(--ease-out);
}

.pcard::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  z-index: 1;
  width: 38px;
  height: 2px;
  background: linear-gradient(90deg, var(--tac-accent), transparent);
}

.pcard:not(.collapsed) {
  border-color: var(--tac-line-2);
}

.pcard:not(.collapsed)::before {
  background: linear-gradient(90deg, var(--tac-accent-ink), transparent);
  box-shadow: 0 0 10px var(--tac-accent-glow);
}

.pcard-head {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: 11px 14px;
  cursor: pointer;
  transition: background var(--dur-fast) var(--ease-out);
}

.pcard-head:hover {
  background: var(--tac-hover);
}

/* 折叠开关：24×24 的按钮，图形仍是 12px 的 ▸，展开时转 90° —— 比换字符稳定（换字符会跳一像素）。
   `margin: 0 -7px` 把按钮多出来的空白吃掉，箭头中心与原来的字符位置一致，标题不会被推远。
   可点面积靠 ::after 撑到 44×44：不动布局就能满足手指尺寸，手机上不必另写一套。 */
.chev {
  flex: none;
  position: relative;
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  margin: 0 -7px;
  padding: 0;
  border: 0;
  border-radius: 0;
  background: none;
  color: var(--tac-text-3);
  font-size: var(--fs-xs);
  line-height: 1;
  cursor: pointer;
  transition: color var(--dur-fast) var(--ease-out);
}

.chev:hover {
  color: var(--tac-accent-ink);
}

.chev:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 2px var(--tac-accent);
}

.chev::after {
  content: '';
  position: absolute;
  inset: -10px;
}

.chev-glyph {
  display: block;
  transition: transform var(--dur-fast) var(--ease-out);
}

.chev-glyph.open {
  transform: rotate(90deg);
}

.pcard-id {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.pcard-title {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: 0;
  font-size: var(--fs-md);
  font-weight: 700;
  color: var(--tac-text);
}

.pcard-sub {
  color: var(--tac-text-3);
  font-family: var(--tac-mono);
  font-size: 11px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pcard-count {
  flex: none;
  color: var(--tac-text-3);
  font-family: var(--tac-mono);
  font-size: 11px;
}

.spacer {
  flex: 1;
}

.chip {
  padding: 1px 7px;
  border: 1px solid var(--tac-line);
  border-radius: 0;
  background: var(--tac-panel-3);
  color: var(--tac-text-2);
  font-family: var(--tac-mono);
  font-size: 10px;
  font-weight: 500;
  line-height: 1.6;
}

.chip.ok {
  border-color: var(--tac-green-line);
  background: var(--tac-green-soft);
  color: var(--tac-green-ink);
}

.chip.miss {
  border-color: var(--tac-amber-line);
  background: var(--tac-amber-soft);
  color: var(--tac-warning-ink);
}

.pcard-body {
  padding: 0 14px 14px;
  display: flex;
  flex-direction: column;
  gap: 13px;
}

.meta-row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-4);
  margin-top: 1px;
  font-size: var(--fs-xs);
}

.meta-row a {
  color: var(--tac-accent-ink);
  text-decoration: none;
  border-bottom: 1px solid var(--tac-accent-line);
}

.meta-row a:hover {
  color: var(--tac-accent-hi);
}

.field {
  display: flex;
  flex-direction: column;
  gap: 5px;
}

.field-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-3);
}

.field-label {
  font-family: var(--tac-mono);
  font-size: 10px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--tac-text-3);
}

.key-row {
  display: flex;
  gap: var(--space-2);
}

.key-row .input {
  flex: 1;
}

.mono {
  font-family: var(--tac-mono);
}

.hint {
  margin: 0;
  font-size: var(--fs-xs);
  line-height: 1.6;
  color: var(--tac-text-3);
}

/* ── 模型清单：一行一个，名字在左、能力在右、用途在下一行 ── */
.model-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  border: 1px solid var(--tac-line);
  border-radius: 0;
  background: var(--tac-inset);
  overflow: hidden;
}

.model-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-1) var(--space-2);
  padding: 7px 10px;
  font-size: var(--fs-xs);
  background: transparent;
}

.model-row + .model-row {
  border-top: 1px solid var(--tac-line);
}

.m-name {
  font-size: var(--fs-sm);
  color: var(--tac-text);
}

.m-title {
  color: var(--tac-text-2);
}

.m-tag {
  padding: 0 6px;
  border: 1px solid var(--tac-line);
  border-radius: 0;
  background: var(--tac-panel-3);
  color: var(--tac-text-2);
  line-height: 17px;
}

.m-tag.warn {
  border-color: var(--tac-amber-line);
  background: var(--tac-amber-soft);
  color: var(--tac-warning-ink);
}

.probe-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--fs-xs);
}

.probe-ok {
  color: var(--tac-green-ink);
}

.probe-bad {
  color: var(--tac-accent-ink);
}
</style>
