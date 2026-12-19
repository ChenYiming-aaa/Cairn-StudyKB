<script setup>
/**
 * 单个 provider 的配置卡（M6 T6.6；v0.10 按设计稿改成纸感折叠卡）。
 *
 * 引导页（T6.9）与设置窗口共用这一个组件 —— 「两处各写一套表单」是 M6 明令禁止的事，
 * 因为两边的校验、提示、错误文案一旦分叉，用户会看到「同样的 Key 这里能存那里不能」。
 *
 * 硬约束：**Key 绝不回显**。输入框永远是空白，只显示「已配置 / 未配置」（红线 7）。
 *
 * 说明文字全部来自 `providerFacts.js` —— 那是按 DeepSeek 官网 2026-12 的文档核对的，
 * 改官网才改那里。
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
      <h3 class="pcard-title">{{ conf.label || pid }}</h3>
      <span class="chip" :class="conf.has_key ? 'ok' : 'miss'">
        {{ conf.has_key ? 'Key 已配置' : 'Key 未配置' }}
      </span>
      <span class="pcard-sub">{{ conf.base_url || '未设置接口地址' }}</span>

      <!-- 折叠开关做成真按钮：键盘和读屏都够得着；外面那层 @click 是给手机整行可点，按钮自己 stop -->
      <button
        type="button"
        class="chev"
        :aria-expanded="open"
        :aria-controls="'pcard-body-' + pid"
        :aria-label="(conf.label || pid) + (open ? '：收起' : '：展开')"
        @click.stop="open = !open"
      >
        <svg
          class="chev-glyph"
          :class="{ open }"
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <path d="M6 9l6 6 6-6" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
      </button>
    </header>

    <div v-if="open" :id="'pcard-body-' + pid" class="pcard-body">
      <!-- 接口地址：标签列 + 输入 + 探测 -->
      <div class="frow">
        <div class="flabel">
          <span class="field-label">接口地址</span>
          <button
            v-if="canResetBase"
            class="link-btn reset-btn"
            type="button"
            @click="useDefaultBase"
          >
            用官方地址
          </button>
        </div>
        <input
          v-model="baseUrl"
          class="input mono ffill"
          :placeholder="facts.placeholder"
          spellcheck="false"
          aria-label="接口地址"
          @blur="commitBase"
          @keyup.enter="commitBase"
        />
        <button
          class="btn probe-btn"
          type="button"
          :disabled="probing || !canProbe"
          :aria-busy="probing"
          :title="canProbe ? '列出对方模型并测一次延迟（只读，不改配置）' : '先填接口地址'"
          @click="runProbe"
        >
          {{ probing ? '探测中…' : '探测模型' }}
        </button>
      </div>

      <!-- API Key：输入框永远空白（不回显），保存是这一屏唯一的主按钮 -->
      <div class="frow">
        <div class="flabel"><span class="field-label">API Key</span></div>
        <input
          v-model="apiKey"
          class="input mono ffill"
          type="password"
          autocomplete="off"
          spellcheck="false"
          aria-label="API Key"
          :placeholder="conf.has_key ? '已配置，粘贴新 Key 可替换' : '粘贴 Key（sk-…）'"
          @keyup.enter="saveKey"
        />
        <button
          class="btn btn-primary save-btn"
          type="button"
          :disabled="saving"
          :aria-busy="saving"
          @click="saveKey"
        >
          {{ saving ? '保存中…' : '保存 Key' }}
        </button>
      </div>

      <!-- 可用模型：芯片 + 探测结果 + 记住 -->
      <div class="frow models-row">
        <div class="flabel"><span class="field-label">可用模型</span></div>
        <div class="models">
          <div class="models-line">
            <ul v-if="modelRows.length" class="model-list">
              <li
                v-for="row in modelRows"
                :key="row.name"
                class="model-row"
                :title="row.fact ? row.fact.title + ' · ' + row.fact.tags.join(' / ') : row.name"
              >
                <span class="m-name mono">{{ row.name }}</span>
                <span
                  v-if="row.fact && row.fact.tags.includes('已弃用')"
                  class="m-tag warn"
                >已弃用</span>
              </li>
            </ul>
            <p v-else class="hint">尚未探测</p>

            <span v-if="probe && probe.ok" class="probe-ok">
              可用 · {{ probe.latency_ms }}ms<template v-if="probe.models.length">
                · {{ probe.models.length }} 个模型</template>
            </span>
            <span v-else-if="probe" class="probe-bad">{{ probe.hint || probe.error_code }}</span>
            <span v-else-if="modelRows.length" class="hint">
              {{ models.length }} 个 · 探测后点「记住」才写入
            </span>
            <button
              v-if="canRemember"
              class="btn btn-sm remember-btn"
              type="button"
              title="存下这些模型名，供下面的下拉框使用"
              @click="rememberModels"
            >
              记住这 {{ probe.models.length }} 个模型
            </button>
            <template v-if="facts.docsUrl || facts.keyUrl">
              <a v-if="facts.docsUrl" class="meta-link" :href="facts.docsUrl" target="_blank" rel="noreferrer">
                官方文档与价格 ↗
              </a>
              <a v-if="facts.keyUrl" class="meta-link" :href="facts.keyUrl" target="_blank" rel="noreferrer">
                申请 Key ↗
              </a>
            </template>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<style scoped>
.pcard {
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-surface-1);
  overflow: hidden;
}

.pcard-head {
  display: flex;
  align-items: center;
  gap: 10px;
  min-height: 44px;
  padding: 8px 14px;
  cursor: pointer;
  transition: background var(--dur-fast) var(--ease-out);
}

.pcard.collapsed .pcard-head {
  min-height: 44px;
}

.pcard-head:hover {
  background: color-mix(in srgb, var(--c-text-1) 3%, transparent);
}

/* 折叠开关：24×24 的按钮，图形 14px，展开时朝上 */
.chev {
  flex: none;
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  margin: 0 -4px 0 0;
  padding: 0;
  border: 0;
  border-radius: 6px;
  background: none;
  color: var(--c-text-3);
  cursor: pointer;
  transition: color var(--dur-fast) var(--ease-out);
}

.chev:hover {
  color: var(--c-text-1);
}

.chev:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.chev-glyph {
  display: block;
  transform: rotate(-90deg);
  transition: transform var(--dur-enter) var(--ease-out);
}

.chev-glyph.open {
  transform: none;
}

.pcard-title {
  margin: 0;
  font-size: var(--fs-md);
  font-weight: 600;
  line-height: 20px;
  color: var(--c-text-1);
  white-space: nowrap;
}

.chip {
  flex: none;
  display: inline-flex;
  align-items: center;
  height: 20px;
  padding: 0 8px;
  border: 1px solid var(--c-border);
  border-radius: 999px;
  background: var(--c-bg-2);
  color: var(--c-text-2);
  font-size: 11px;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
}

.chip.ok {
  border-color: var(--c-primary-border);
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
}

.chip.miss {
  border-color: var(--c-border);
  background: var(--c-bg-2);
  color: var(--c-text-2);
}

.pcard-sub {
  margin-left: auto;
  color: var(--c-text-3);
  font-family: var(--font-mono);
  font-size: 11px;
  line-height: 18px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.pcard-body {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 8px 14px 10px;
  border-top: 1px solid var(--c-border);
}

/* ── 字段行：标签列 64 + 内容 + 按钮 ── */
.frow {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.flabel {
  flex: none;
  width: 64px;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.field-label {
  font-family: var(--font-ui);
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-2);
  white-space: nowrap;
}

.reset-btn {
  align-self: flex-start;
  font-size: 11px;
  line-height: 16px;
  color: var(--c-primary-ink);
  background: none;
  border: 0;
  padding: 0;
  cursor: pointer;
}

.reset-btn:hover {
  text-decoration: underline;
  text-underline-offset: 2px;
}

.reset-btn:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
  border-radius: 2px;
}

.ffill {
  flex: 1;
  min-width: 0;
  height: 34px;
  min-height: 34px;
  padding: 0 10px;
}

.mono {
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
}

.frow .btn {
  flex: none;
  min-height: 34px;
  padding: 0 12px;
  border-radius: var(--radius-sm);
  font-size: var(--fs-sm);
  font-weight: 600;
}

.models {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.models-line {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 10px;
  font-size: var(--fs-xs);
  line-height: 18px;
}

.meta-link {
  color: var(--c-primary-ink);
  font-size: var(--fs-xs);
  line-height: 18px;
  text-decoration: none;
  white-space: nowrap;
}

.meta-link:hover {
  text-decoration: underline;
  text-underline-offset: 2px;
}

.meta-link:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
  border-radius: 2px;
}

/* ── 模型芯片：一行一个名字，能力与标签跟在后面 ── */
.model-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.model-row {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 24px;
  padding: 0 8px;
  border: 1px solid var(--c-primary-border);
  border-radius: 6px;
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
  font-size: 11px;
  line-height: 16px;
  white-space: nowrap;
}

.m-name {
  font-size: 11px;
  color: var(--c-primary-ink);
}

.m-title {
  color: var(--c-text-2);
}

.m-tag {
  padding: 0 4px;
  border-radius: 4px;
  background: color-mix(in srgb, var(--c-surface-1) 70%, transparent);
  color: var(--c-text-2);
  font-size: 10px;
  line-height: 15px;
}

.m-tag.warn {
  background: var(--c-warning-soft);
  color: var(--c-warning-ink);
}

.hint {
  margin: 0;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
}

.probe-ok {
  color: var(--c-success-ink);
}

.probe-bad {
  color: var(--c-danger-ink);
}

.remember-btn {
  min-height: 28px;
  padding: 0 10px;
  border-radius: var(--radius-sm);
  font-size: var(--fs-xs);
}

/* ── 手机档：标签在上、输入占满、按钮全宽 44 ── */
@media (max-width: 899px) {
  .pcard-sub {
    display: none;
  }

  .chev {
    margin-left: auto;
  }

  .pcard-head {
    padding: 10px 12px;
  }

  .pcard-body {
    gap: 12px;
    padding: 12px;
  }

  .frow {
    flex-direction: column;
    align-items: stretch;
    gap: 4px;
  }

  .flabel {
    width: auto;
    flex-direction: row;
    align-items: center;
    justify-content: space-between;
  }

  .ffill {
    flex: none;
    width: 100%;
    height: 36px;
    min-height: 36px;
    font-size: 14px;
  }

  .frow .btn {
    width: 100%;
    min-height: 44px;
    border-radius: 10px;
  }

  .remember-btn {
    min-height: 36px;
  }

  .model-row {
    height: 28px;
  }

  .models-line {
    gap: 8px 12px;
  }

  .meta-link {
    display: inline-flex;
    align-items: center;
    min-height: 32px;
  }
}
</style>
