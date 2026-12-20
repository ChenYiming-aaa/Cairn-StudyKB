<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { api, friendlyMessage, humanDetail, streamSSE } from '../api/client'
import { useLayout } from '../composables/useLayout'
import { useMobile } from '../composables/useMobile'
import { useToast } from '../composables/useToast'
import { useUi } from '../composables/useUi'
import AnimatedTabs from '../ui/AnimatedTabs.vue'
import Badge from '../ui/Badge.vue'
import Button from '../ui/SpringButton.vue'
import PageHeader from '../ui/PageHeader.vue'
import SideDrawer from '../ui/SideDrawer.vue'
import Skeleton from '../ui/Loading.vue'
import { shortTime } from '../utils/format'
import { usable } from '../utils/components'

const router = useRouter()
const toast = useToast()
const { openItemAt, openSettings, openPaste, componentsTick } = useUi()
// T7.3：历史抽屉的开关搬到 useLayout（和左栏/列表同一套记忆），Ctrl+H 在 App.vue 触发
const { isPanelCollapsed, setPanel } = useLayout()

/**
 * 输入框的占位提示。
 *
 * 桌面写「（Shift + Enter 换行）」是在教键盘操作；手机上没有 Shift 键，
 * 那半句只会占掉一行提示的空间。手机上回车键本来就叫「换行」，
 * 所以那里只留「问什么」这件事。
 */
const isMobile = useMobile()
const inputPlaceholder = computed(() =>
  isMobile.value
    ? '问点什么，或输入关键词搜原文'
    : '问点什么，或输入关键词搜原文（Shift + Enter 换行）'
)

// 页签走 ui/AnimatedTabs：指示器弹簧滑动，和详情页的「摘要 / 笔记 / 原文」同一套手感。
// 图标不用另加 aria-label（Icon 默认 aria-hidden），可访问名称仍只有文字。
const TABS = [
  { id: 'ask', label: '问答', icon: 'chat' },
  { id: 'search', label: '原文命中', icon: 'search' },
]

const tab = ref('ask')
const question = ref('')
const asking = ref(false)
const askedQuestion = ref('')

const answer = ref('')
const sources = ref([])
const noResult = ref(false)
const askError = ref('')
const askFallback = ref('none')

const hits = ref([])
const hitsLoading = ref(false)
const hitsError = ref('')
const hitsFallback = ref('none')
const hitsQuery = ref('')
/**
 * 向量检索现在能不能用（M2）。默认 true：探测失败时宁可不说，也不要凭空劝人下 118 MB。
 * 判据只有 `utils/components.usable`（看后端算好的 `mode`）—— 按 `state` 判会把
 * 「源码运行 / 本机已装库」这种实际能用的环境报成没装。
 */
const embedReady = ref(true)

// 问答历史（T3.12）：抽屉里的列表只用来"找回来"，不参与检索
// T7.3：开关状态放 useLayout（`panels.chat`），顶栏 Ctrl+H 与这里的按钮共用同一个
const historyOpen = computed(() => !isPanelCollapsed('chat'))
const historyLoading = ref(false)
const historyError = ref('')
const historyItems = ref([])
const historyTotal = ref(0)
const currentLogId = ref(null)
/** 当前展示的是不是从历史里调出来的旧记录（非 null 时答案上方标出时间） */
const currentRecord = ref(null)

/**
 * 这一页的状态按会话存一份（3-1）。
 *
 * 点一条命中会跳到知识库看原文，路由一离开本组件就卸载：搜索词、结果清单全没了，
 * 回来还得重打一遍词。问答还能从「历史」抽屉找回，**原文命中没有任何历史**。
 * 只存这五样（够回到刚才那一屏），不存流式过程中的临时态。
 */
const STATE_KEY = 'cairn.ask.state'

function saveState() {
  try {
    sessionStorage.setItem(STATE_KEY, JSON.stringify({
      tab: tab.value,
      question: question.value,
      hits: hits.value,
      hitsQuery: hitsQuery.value,
      hitsFallback: hitsFallback.value,
      // 回答与来源也要存：点引用去原文再回来，不能只剩问题文本与空态
      askedQuestion: askedQuestion.value,
      answer: answer.value,
      sources: sources.value,
      noResult: noResult.value,
      askError: askError.value,
      askFallback: askFallback.value,
      currentLogId: currentLogId.value,
      currentRecord: currentRecord.value,
    }))
  } catch {
    // 存储被禁只影响「回来还能不能接着看」，不该让检索报错
  }
}

function restoreState() {
  try {
    const raw = sessionStorage.getItem(STATE_KEY)
    if (!raw) return
    const data = JSON.parse(raw)
    if (!data || typeof data !== 'object') return
    if (typeof data.question === 'string') question.value = data.question
    if (data.tab === 'ask' || data.tab === 'search') tab.value = data.tab
    if (typeof data.hitsQuery === 'string') hitsQuery.value = data.hitsQuery
    if (Array.isArray(data.hits)) hits.value = data.hits
    if (typeof data.hitsFallback === 'string') hitsFallback.value = data.hitsFallback
    if (typeof data.askedQuestion === 'string') askedQuestion.value = data.askedQuestion
    if (typeof data.answer === 'string') answer.value = data.answer
    if (Array.isArray(data.sources)) sources.value = data.sources
    if (typeof data.noResult === 'boolean') noResult.value = data.noResult
    if (typeof data.askError === 'string') askError.value = data.askError
    if (typeof data.askFallback === 'string') askFallback.value = data.askFallback
    if (data.currentLogId === null || typeof data.currentLogId === 'number') {
      currentLogId.value = data.currentLogId
    }
    if (data.currentRecord && typeof data.currentRecord === 'object') {
      currentRecord.value = data.currentRecord
    }
  } catch {
    // 坏掉的草稿当没有：宁可回到初始态，也不要半截结果
  }
}

let controller = null

const matchCount = computed(() => sources.value.length)
// 当前页签上「这一下还没回来」：问答看流式、搜索看那一次请求，互不干扰
const pending = computed(() => (tab.value === 'ask' ? asking.value : hitsLoading.value))
const itemCount = computed(() => new Set(sources.value.map((s) => s.item_id)).size)

/**
 * 当前提示是不是"缺向量组件"—— 只有它才配「去安装」按钮。
 * 搜索前的那次探测也算：`fallback` 还没回来时（'none'）同样要能看出「现在就缺一块」。
 */
const needEmbed = computed(() => {
  const value = tab.value === 'ask' ? askFallback.value : hitsFallback.value
  if (value === 'vector_component_missing') return true
  return !embedReady.value && (value === 'none' || value === 'like_short_query')
})

const fallbackHint = computed(() => {
  const value = tab.value === 'ask' ? askFallback.value : hitsFallback.value
  // 搜索前就先说清楚（M2）：等搜完才补一句「只能按关键词搜」，用户会先把
  // 第一轮结果质量差归因成「我的库不行」
  if (value === 'none' && !embedReady.value) return '只能按关键词搜'
  if (value === 'vector_disabled') return '语义检索不可用，已按关键词搜'
  // 文案不再自带"去设置里装"：那一句改成一个按钮（同一行里更明显，也不用记路径）
  if (value === 'vector_component_missing') return '只能按关键词搜'
  if (value === 'like_short_query') return '少于 3 字，已按关键词模糊匹配'
  return ''
})

/** 把答案里的 [n] 切成可点的引用按钮；其余文字原样保留（含换行） */
const answerParts = computed(() => {
  const text = answer.value || ''
  const parts = []
  const re = /\[(\d+)\]/g
  let last = 0
  let m = re.exec(text)
  while (m) {
    if (m.index > last) parts.push({ text: text.slice(last, m.index) })
    parts.push({ cite: Number(m[1]) })
    last = m.index + m[0].length
    m = re.exec(text)
  }
  if (last < text.length) parts.push({ text: text.slice(last) })
  return parts
})

/**
 * 回答后的「接着问」（v0.7）：两个可点的追问，点一下直接走现有提问入口。
 * 不调新接口、不新增字段 —— 只是在回答之后把下一步最容易问出口的两句放在手边。
 */
const followUps = computed(() => {
  if (!answer.value || asking.value || noResult.value) return []
  const first = (sources.value[0] && sources.value[0].item_title) || ''
  const list = []
  if (first) list.push(`把「${first}」里的关键做法展开说说`)
  list.push('这几条来源之间有什么相同点和不同点？')
  return list.slice(0, 2)
})

function askFollowUp(text) {
  question.value = text
  submit()
}

/** 命中方式只给用户看得懂的名字，不把 fts / like 这类内部值露到界面上 */
const MATCH_LABELS = { fts: '关键词', like: '模糊匹配', vector: '语义' }

function matchLabel(type) {
  return MATCH_LABELS[type] || ''
}

/**
 * 笔记片段带 Markdown 记号（# 标题、** 加粗、- 列表）：摘要里先剥掉，只留可读文字。
 * 后端的 snippet 会把空行折叠、标题粘在上一句后面（「方式## 核心观点」），
 * 所以标题记号不能只按行首剥，要在任意非字母数字边界都处理；「C#」这类正文不动。
 */
function cleanSnippet(text) {
  return String(text || '')
    .replace(/(^|[^A-Za-z0-9_])#{1,6}\s*/g, '$1 ')
    .replace(/\*\*|__|`{1,3}/g, '')
    .split('\n')
    .map((line) => line.replace(/^\s*[-*+]\s+/, '').trim())
    .filter(Boolean)
    .join(' ')
    .replace(/([。！？；：])\s*[-*+]\s+/g, '$1 ')
    .replace(/\s+/g, ' ')
    .trim()
}

/** 片段里高亮关键词：只做纯文本切分，不拼 HTML（XSS 无入口） */
function snippetParts(text, keyword) {
  const body = text || ''
  const needle = (keyword || '').trim()
  if (!needle) return [{ text: body }]
  const parts = []
  let from = 0
  let at = body.indexOf(needle)
  while (at >= 0) {
    if (at > from) parts.push({ text: body.slice(from, at) })
    parts.push({ text: needle, hit: true })
    from = at + needle.length
    at = body.indexOf(needle, from)
  }
  if (from < body.length) parts.push({ text: body.slice(from) })
  return parts.length ? parts : [{ text: body }]
}

async function ask() {
  const q = question.value.trim()
  if (!q || asking.value) return
  askedQuestion.value = q
  answer.value = ''
  sources.value = []
  noResult.value = false
  askError.value = ''
  askFallback.value = 'none'
  currentLogId.value = null
  currentRecord.value = null
  asking.value = true
  controller = new AbortController()

  try {
    await streamSSE(
      '/api/ask',
      { question: q, limit: 8 },
      (ev) => {
        if (ev.type === 'sources') {
          sources.value = ev.sources || []
          askFallback.value = ev.fallback || 'none'
          // 这轮真用上了语义检索：把进页面时的预判纠回来
          if (askFallback.value === 'none') embedReady.value = true
        } else if (ev.type === 'delta') {
          answer.value += ev.text || ''
        } else if (ev.type === 'no_result') {
          noResult.value = true
          answer.value = ev.message || ''
        } else if (ev.type === 'error') {
          askError.value = ev.message || '这次没问成'
          // detail 是排查用的技术串，只有中文的才值得给用户看
          const detail = humanDetail(ev.detail)
          toast.error(`${ev.message || '这次没问成'}${detail ? `（${detail}）` : ''}`)
        } else if (ev.type === 'done') {
          asking.value = false
        }
      },
      { signal: controller.signal }
    )
  } catch (err) {
    if (err?.name !== 'AbortError') askError.value = friendlyMessage(err)
  } finally {
    asking.value = false
    controller = null
    // 后端是在 done 之前落库的，这里刷新角标能立刻看到新记录
    refreshHistoryCount()
  }
}

function stop() {
  controller?.abort()
}

/** 只取条数，用来在入口按钮上显示角标；不打开抽屉就不必拉列表 */
async function refreshHistoryCount() {
  try {
    const data = await api.askHistory({ limit: 1, offset: 0 })
    historyTotal.value = data.total || 0
  } catch {
    // 计数失败不打扰用户，入口仍然可点
  }
}

async function loadHistory() {
  historyLoading.value = true
  historyError.value = ''
  try {
    const data = await api.askHistory({ limit: 50, offset: 0 })
    historyItems.value = data.items || []
    historyTotal.value = data.total || 0
  } catch (err) {
    historyItems.value = []
    historyError.value = friendlyMessage(err)
  } finally {
    historyLoading.value = false
  }
}

function toggleHistory() {
  setPanel('chat', historyOpen.value)   // 传「折叠后」的状态：开着就关
}

// 不管入口是页面按钮还是 Ctrl+H，打开就拉一次列表
watch(historyOpen, (open) => {
  if (open) loadHistory()
})

/** 点一条历史：把当时的问题、答案、来源恢复到主视图，**不再调模型** */
async function openLog(id) {
  if (!id) return
  try {
    const log = await api.askHistoryDetail(id)
    currentRecord.value = log
    question.value = log.question || ''
    askedQuestion.value = log.question || ''
    answer.value = log.answer || ''
    sources.value = log.sources || []
    noResult.value = Boolean(log.no_result)
    askError.value = log.error_code ? '这次问答中途失败了，上面的内容不完整' : ''
    askFallback.value = log.fallback || 'none'
    currentLogId.value = log.id
    tab.value = 'ask'
    setPanel('chat', true)   // 恢复完就关抽屉，别挡着答案
  } catch (err) {
    toast.error(friendlyMessage(err))
  }
}

async function removeLog(id) {
  // 一行一个「×」，一点就没了且没有撤销 —— 先问一句（同页其它删除也都确认过）
  if (!window.confirm('删掉这条问答记录？删了就找不回来了。')) return
  try {
    await api.deleteAskHistory(id)
    historyItems.value = historyItems.value.filter((h) => h.id !== id)
    historyTotal.value = Math.max(0, historyTotal.value - 1)
    if (currentLogId.value === id) currentLogId.value = null
    toast.ok('已删除这条问答记录')
  } catch (err) {
    toast.error(friendlyMessage(err))
  }
}

/** 进页面先问一次组件状态：降级提示要在搜索之前就能看见（M2） */
async function probeEmbed() {
  try {
    const data = await api.components()
    embedReady.value = usable((data.items || []).find((item) => item.id === 'embed'))
  } catch {
    // 演示站 / 组件接口暂时不可用：不提示，搜索响应回来自会带 fallback
    embedReady.value = true
  }
}

onMounted(() => {
  // 先回填上一次的搜索词与结果，再探测组件（3-1）
  restoreState()
  refreshHistoryCount()
  probeEmbed()
})

// 状态一变就落一次会话：跳去原文再点「检索」回来，还能看到刚才的回答与来源
watch(
  [
    tab, question, hits, hitsQuery, hitsFallback,
    askedQuestion, answer, sources, noResult, askError, askFallback,
    currentLogId, currentRecord,
  ],
  saveState,
  { deep: true }
)

// 组件装好/卸载后重新探测（6-1）：原来只在 onMounted 问一次，装完回来还挂着「去安装」
watch(componentsTick, probeEmbed)


async function runSearch() {
  const q = question.value.trim()
  // 按钮在飞时是禁用的，但回车不走按钮：这里也挡一次，避免两次结果互相覆盖
  if (!q || hitsLoading.value) return
  hitsQuery.value = q
  hitsLoading.value = true
  hitsError.value = ''
  try {
    const data = await api.search({ q, limit: 20 })
    hits.value = data.items || []
    hitsFallback.value = data.fallback || 'none'
  } catch (err) {
    hits.value = []
    hitsError.value = friendlyMessage(err)
  } finally {
    hitsLoading.value = false
  }
}

function submit() {
  if (tab.value === 'ask') ask()
  else runSearch()
}

function onEnter(event) {
  if (event.shiftKey) return
  event.preventDefault()
  submit()
}

function openAt(itemId, text, source, chunkId, hint) {
  // 跳走前先落一次：虽然 watch 已经存过，但这条路径是「离开后一定会回来」的那条
  saveState()
  openItemAt(itemId, { text, source, chunkId, hint })
  router.push('/')
}

function jump(source) {
  if (!source) {
    // 模型偶尔给出超出范围的引用号（比如只有 8 段却写 [9]）。按钮看着可点，
    // 点了却什么都不发生 —— 说一句，比静默 return 诚实（L 组）
    toast.info('这条引用在来源里找不到对应原文，可能已被删除')
    return
  }
  // chunk_id 一起带过去：PDF 的原文要按它算「这段字在第几页」（T11.2）
  openAt(source.item_id, source.content, source.source, source.chunk_id)
}

/** 零命中时的两个出口：换问答再问一次 / 把这条内容采进来（L 组） */
function switchToAsk() {
  const q = question.value.trim()
  tab.value = 'ask'
  if (q) ask()
}

function switchTab(key) {
  tab.value = key
  if (key === 'search' && question.value.trim() && !hits.value.length) runSearch()
}

/**
 * 问答零命中时「改成原文命中」（3-2）：用刚才问的那句去搜一次关键词。
 *
 * 不能只 `switchTab('search')` —— 上次可能已经搜过别的词，hits 非空就不重搜，
 * 用户会看到一批与这个问题无关的旧结果。
 */
function searchInstead() {
  const q = (askedQuestion.value || question.value).trim()
  if (!q) return
  question.value = q
  tab.value = 'search'
  runSearch()
}

watch(question, () => {
  if (tab.value === 'search' && !question.value.trim()) hits.value = []
})
</script>

<template>
  <div class="ask-page" :class="{ 'with-drawer': historyOpen }">
    <div class="ask-inner">
      <PageHeader
        title="检索问答"
        sub="只在你的知识库里找答案，每条结论都能点回原文"
        icon="search"
      >
        <Button
          class="hist-btn"
          :class="{ 'is-on': historyOpen }"
          variant="ghost"
          size="sm"
          icon="clock"
          title="问答历史（Ctrl+H）"
          @click="toggleHistory"
        >
          历史
          <Badge v-if="historyTotal" tone="neutral">{{ historyTotal }}</Badge>
        </Button>
      </PageHeader>

      <!-- 视图切换单独一行：与复习页同一套（页头只有标题与该页的下一步动作，
           页签是「看哪一种」，不是动作，混在页头右侧会被读成平级按钮） -->
      <div class="ask-tabs-row">
        <AnimatedTabs
          :model-value="tab"
          :tabs="TABS"
          class="ask-tabs"
          @update:model-value="switchTab"
        />
      </div>

      <div class="ask-bar">
        <textarea
          v-model="question"
          class="input ask-input"
          rows="2"
          :placeholder="inputPlaceholder"
          @keydown.enter="onEnter"
        />
        <div class="ask-actions">
          <span class="ask-hint">Enter {{ tab === 'ask' ? '提问' : '搜索' }} · Shift + Enter 换行</span>
          <button v-if="asking" class="btn btn-sm" type="button" @click="stop">停止</button>
          <!-- 在飞的时候禁用：提问走流式、搜索走一次请求，重复点会打两次请求且答案互相覆盖 -->
          <button
            class="btn btn-primary btn-sm"
            type="button"
            :disabled="!question.trim() || pending"
            :aria-busy="pending"
            @click="submit"
          >
            <progress v-if="pending" class="spin" aria-hidden="true" />
            {{ pending
              ? (tab === 'ask' ? '生成中…' : '搜索中…')
              : (tab === 'ask' ? '提问' : '搜索') }}
          </button>
        </div>
      </div>

      <!-- M8 T8.4：缺向量组件时给一个能点的入口，别只让用户自己去翻设置 -->
      <p v-if="fallbackHint" class="hint-line">
        {{ fallbackHint }}
        <button
          v-if="needEmbed"
          class="hint-btn"
          type="button"
          @click="openSettings('downloads')"
        >
          装向量检索
        </button>
      </p>

      <!-- 问答 -->
      <template v-if="tab === 'ask'">
        <p v-if="currentRecord" class="hist-loaded">
          历史记录 · {{ shortTime(currentRecord.created_at) }}（不是刚问的，不会重新调模型）
        </p>

        <div class="qa-stage">
          <div class="qa-main">
            <p v-if="sources.length" class="stats">
              命中 {{ matchCount }} 段原文 · 来自 {{ itemCount }} 条内容
            </p>

            <article v-if="answer" class="answer" :class="{ dim: noResult }">
              <template v-for="(part, index) in answerParts" :key="index">
                <!-- 引用号越界（模型写成 [9] 但只有 8 段）：没有对应来源就不渲染成按钮 ——
                     一个「看着能点、点了没反应」的东西比一个灰色号更让人怀疑整段答案 -->
                <button
                  v-if="part.cite && sources[part.cite - 1]"
                  class="cite"
                  type="button"
                  :title="sources[part.cite - 1]?.item_title || ''"
                  @click="jump(sources[part.cite - 1])"
                >
                  [{{ part.cite }}]
                </button>
                <span
                  v-else-if="part.cite"
                  class="cite cite-lost"
                  title="这条引用找不到对应原文，可能来自上一版回答"
                >[{{ part.cite }}]</span>
                <template v-else>{{ part.text }}</template>
              </template>
            </article>

            <!-- 零命中不是死路（3-2）：同页「原文命中」零命中给了两个出口，这里也要给。 -->
            <div v-if="noResult" class="state-actions ask-next">
              <button class="btn btn-sm" type="button" @click="searchInstead">改成原文命中</button>
              <button class="btn btn-ghost btn-sm" type="button" @click="openPaste(question)">采集这条内容</button>
            </div>

            <p v-if="askError" class="state-error">{{ askError }}</p>

            <!-- 接着问（v0.7）：回答之后给两句可点的追问 -->
            <div v-if="followUps.length" class="follow-ups" role="group" aria-label="接着问">
              <span class="follow-ups-label">接着问</span>
              <button
                v-for="text in followUps"
                :key="text"
                class="follow-up"
                type="button"
                @click="askFollowUp(text)"
              >
                {{ text }}
              </button>
            </div>

            <div v-if="!answer && !asking && !askError && !sources.length" class="state">
              <p class="state-title">试着问一个具体问题</p>
              <p>只从你的内容里找，找不到就说没有</p>
            </div>
          </div>

          <!-- 来源证据栏（v0.7）：宽屏独立一栏（360px），不再和回答上下抢同一条 920px 栏；
               窄屏回到回答下方，编号与引用 chip 一一对应 -->
          <aside v-if="sources.length" class="sources qa-sources" aria-label="来源证据">
            <div class="sources-head">
              <h2 class="section-title">来源</h2>
              <span class="sources-count">{{ sources.length }} 条</span>
            </div>
            <p class="sources-sub">点击来源，回到原文对应段落。</p>
            <ol class="source-list">
              <li v-for="source in sources" :key="source.chunk_id">
                <button class="source" type="button" @click="jump(source)">
                  <span class="source-n">{{ source.n }}</span>
                  <span class="source-body">
                    <span class="source-title">{{ source.item_title }}</span>
                    <span class="source-snippet">{{ source.snippet }}</span>
                  </span>
                  <span class="source-tag">{{ source.source === 'note' ? '笔记' : '原文' }}</span>
                  <span class="source-foot">
                    <span>{{ source.source === 'note' ? '笔记' : '原文' }}<template v-if="source.position !== null && source.position !== undefined"> · 第 {{ source.position + 1 }} 段</template></span>
                    <span class="source-go">回到原文 <span aria-hidden="true">→</span></span>
                  </span>
                </button>
              </li>
            </ol>
          </aside>
        </div>
      </template>

      <!-- 原文命中 -->
      <template v-else>
        <!-- 命中结果还没到时排四条与 .hit 同构的占位：标题行 + 两行摘要。
            原来是一条 46px 的通栏灰块，内容到了会整块塌成四张卡 —— 等的时候看不出
            这里将要出现的是「一列带标题的片段」 -->
        <div v-if="hitsLoading" class="skeletons" role="status">
          <span class="sr-only">正在检索原文</span>
          <div v-for="i in 4" :key="i" class="skeleton-hit">
            <div class="skeleton-hit-head">
              <Skeleton variant="text" width="42%" :index="i" />
              <Skeleton variant="text" width="48px" height="10px" :index="i" />
            </div>
            <Skeleton variant="text" width="94%" :index="i" />
            <Skeleton variant="text" width="72%" :index="i" />
          </div>
        </div>

        <p v-else-if="hitsError" class="state-error">{{ hitsError }}</p>

        <div v-else-if="hitsQuery && !hits.length" class="state">
          <p class="state-title">没有匹配「{{ hitsQuery }}」的原文片段</p>
          <p>换个说法再试，或者让模型按意思找一遍。</p>
          <div class="state-actions">
            <button class="btn btn-sm" type="button" @click="switchToAsk">改成问答</button>
            <button class="btn btn-ghost btn-sm" type="button" @click="openPaste(hitsQuery)">采集这条内容</button>
          </div>
        </div>

        <section v-else-if="hits.length" class="hits">
          <p class="stats">
            「{{ hitsQuery }}」命中 {{ hits.length }} 段
          </p>
          <ul class="hit-list">
            <li v-for="hit in hits" :key="hit.chunk_id">
              <button
                class="hit"
                type="button"
                @click="openAt(hit.item_id, hit.content, hit.source, hit.chunk_id, hitsQuery)"
              >                <span class="hit-head">
                  <span class="hit-title">{{ hit.item_title }}</span>
                  <span v-if="matchLabel(hit.match_type)" class="badge badge-soft">
                    {{ matchLabel(hit.match_type) }}
                  </span>
                  <span v-if="hit.source === 'note'" class="hit-src">笔记</span>
                </span>
                <span class="hit-text">
                  <template v-for="(part, index) in snippetParts(cleanSnippet(hit.snippet), hitsQuery)" :key="index">
                    <mark v-if="part.hit">{{ part.text }}</mark>
                    <template v-else>{{ part.text }}</template>
                  </template>
                </span>
              </button>
            </li>
          </ul>
        </section>

        <div v-else class="state">
          <p class="state-title">搜原文片段</p>
          <p>输入关键词后按回车。两个字也能搜，会自动走模糊匹配。</p>
        </div>
      </template>
    </div>

    <!-- 问答历史抽屉（T3.12 / T7.3）：保留浮层形态，但不铺半透明遮罩 —— 抽屉关掉后
         页面上不残留任何挡住点击的层；开着时按 Esc 或点「关闭」收起。
         外壳与「一行记录」的语法走 ui/SideDrawer.vue，与学习页那份历史是同一个组件 -->
    <SideDrawer
      :open="historyOpen"
      title="问答历史"
      :total="historyTotal"
      :items="historyItems"
      :loading="historyLoading"
      :error="historyError"
      empty="还没有问答记录，问一次就会出现在这里"
      :active-id="currentLogId"
      del-title="删除这条记录"
      @close="toggleHistory"
      @open="(log) => openLog(log.id)"
      @remove="(log) => removeLog(log.id)"
    >
      <template #title="{ item }">
        <span v-if="item.no_result" class="badge badge-warn">无结果</span>
        <span v-else-if="item.error_code" class="badge badge-warn">出错</span>
        {{ item.question }}
      </template>
      <template #preview="{ item }">{{ item.answer_preview }}</template>
      <template #meta="{ item }">
        {{ shortTime(item.created_at) }}
        <template v-if="item.source_count"> · 来源 {{ item.source_count }} 段</template>
      </template>
    </SideDrawer>
  </div>
</template>

<style scoped>
.ask-page {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  background: var(--c-bg-0);
  /* 与抽屉本身同一条 140ms：抽屉是纯淡入淡出（SideDrawer 的 --dur-overlay），
     让位却跑 350ms 的话，抽屉已经停住、正文还在滑 210ms，两个动作被看成两件事。
     （--dur-slow 在令牌表里是「仅专注计时一处」，这里本来就不该用。） */
  transition: padding-right var(--dur-overlay) var(--ease-out);
}

/* 历史抽屉是浮层，但它正好盖住右上角那个「历史」按钮 —— 点开就看不见自己
   刚点的东西，还露出半截。宽窗把内容让出它的宽度（抽屉仍贴右边），窄窗放不下，
   就让它盖上去（那时本来也没有并排的余地）。 */
@media (min-width: 1100px) {
  .ask-page.with-drawer {
    padding-right: min(420px, 40vw);
  }
}

.ask-inner {
  /* 2026-12-04：内容列从 860 放宽到 920，上下留白从 24/32 加到 32/48。
     原来标题、输入框、答案三块之间的距离一样紧，整页读起来像一张贴边的表单。 */
  max-width: 920px;
  margin: 0 auto;
  padding: var(--space-8) var(--space-6) var(--space-12);
}

/* 窄窗（< 720）：内容列已经是整幅，留白收一档，但左右仍不小于 16px */
@media (max-width: 720px) {
  .ask-inner {
    padding: var(--space-5) var(--space-4) var(--space-8);
  }

}

/* 页签行：页头细线之下留一档，让两条线不并排 */
.ask-tabs-row {
  margin-top: var(--space-4);
  margin-bottom: var(--space-5);
}

.ask-bar {
  position: relative;
}

.ask-input {
  width: 100%;
  /* 输入框自己撑开一块可写的面积：上 16、下 40（给右下角按钮留位），行高 1.7。
     原来是 12/12/32 + 默认行高，两行字的框看起来只有一条缝。 */
  padding: var(--space-4) var(--space-4) var(--space-10);
  resize: vertical;
  font-family: var(--font-ui);
  font-size: var(--fs-md);
  line-height: 1.7;
  border-radius: var(--radius-md);
}

.ask-actions {
  position: absolute;
  right: var(--space-3);
  bottom: var(--space-3);
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.ask-hint {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  white-space: nowrap;
}

.hint-line {
  margin: var(--space-2) 0 0;
  font-size: var(--fs-xs);
  color: var(--c-warning-ink);
}

.hint-btn {
  margin-left: var(--space-1);
  padding: 0;
  border: none;
  background: none;
  color: var(--c-primary-ink);
  font-size: inherit;
  text-decoration: underline;
  text-underline-offset: 2px;
  cursor: pointer;
}

.hint-btn:hover {
  color: var(--c-primary-hover);
}

.stats {
  margin: var(--space-6) 0 var(--space-3);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.answer {
  margin: var(--space-2) 0 0;
  padding: var(--space-5) var(--space-6);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-bg-1);
  font-family: var(--font-reading);
  font-size: 15px;
  line-height: 1.9;
  color: var(--c-text-1);
  white-space: pre-wrap;
  word-break: break-word;
}

.answer.dim {
  color: var(--c-text-2);
  font-family: var(--font-ui);
}

.cite {
  margin: 0 1px;
  padding: 0 2px;
  border: none;
  background: none;
  font-size: 12px;
  font-family: var(--font-ui);
  color: var(--c-primary-ink);
  vertical-align: super;
  line-height: 1;
}

.cite:hover {
  text-decoration: underline;
}

/* 越界的引用号：留着位置（正文里那个 [9] 本来就在），但不像可点 */
.cite-lost {
  color: var(--c-text-3);
  cursor: help;
}

/* 区块标题（来源 / 问答历史）：与正文同号同色、只加粗一档。
   原先 13/400/text-2 —— 比它下面那段正文还淡，「来源」读起来像一条注释。 */
.section-title {
  margin: var(--space-8) 0 var(--space-3);
  font-size: var(--fs-sm);
  font-weight: 600;
  color: var(--c-text-1);
}

.source-list,
.hit-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.source,
.hit {
  width: 100%;
  display: flex;
  gap: var(--space-4);
  padding: var(--space-4);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-bg-1);
  text-align: left;
}

/* v0.7 画板 04：来源卡片 = 编号方章 + 标题 + 摘录 + 底行（位置 / 回到原文 →） */
.sources-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-2);
}

.sources-head .section-title {
  margin: 0;
}

.sources-count {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  font-variant-numeric: tabular-nums;
}

.sources-sub {
  margin: 4px 0 var(--space-3);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.source {
  position: relative;
  flex-direction: column;
  align-items: stretch;
  gap: 8px;
  padding: 14px;
  border-radius: 12px;
}

.source:hover,
.hit:hover {
  border-color: var(--c-primary-border);
  background: var(--c-primary-soft);
}

.source-n {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 6px;
  background: var(--c-primary);
  color: var(--c-on-primary);
  font-size: 11px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.source-body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.source-title {
  font-size: var(--fs-sm);
  color: var(--c-text-1);
}

.source-snippet {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  line-height: 1.6;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.source-tag {
  position: absolute;
  top: 14px;
  right: 14px;
  padding: 1px 8px;
  border-radius: 6px;
  background: var(--c-bg-2);
  font-size: 11px;
  color: var(--c-text-2);
}

.source-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  width: 100%;
  font-size: 11px;
  color: var(--c-text-3);
}

.source-go {
  color: var(--c-primary-ink);
  font-weight: 500;
}

.source:hover .source-go {
  text-decoration: underline;
}

.hit {
  flex-direction: column;
  gap: var(--space-2);
}

.hit-head {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.hit-title {
  font-size: var(--fs-sm);
  color: var(--c-text-1);
}

.hit-src {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.hit-text {
  font-size: var(--fs-xs);
  color: var(--c-text-2);
  line-height: 1.7;
}

.hit-text mark {
  background: var(--c-mark);
  color: var(--c-text-1);
  padding: 0 1px;
}

.skeletons {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  margin-top: var(--space-4);
}

/* 与 .hit 同一套外框（1px 边 + radius-sm + 同色底），只是里面是骨架条 */
.skeleton-hit {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-4);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-bg-1);
}

.skeleton-hit-head {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

/* ── 问答历史（T3.12）──────────────────────────── */
/* 计数胶囊改用 ui/Badge（与学习页的历史按钮同一枚），不再各写一份 11px 胶囊 */
.hist-loaded {
  margin: var(--space-3) 0 0;
  padding: var(--space-2) var(--space-3);
  border-left: 3px solid var(--c-warning);
  background: var(--c-bg-2);
  border-radius: var(--radius-sm);
  font-size: var(--fs-xs);
  color: var(--c-text-2);
}

.badge-warn {
  background: var(--c-warning-soft);
  color: var(--c-warning-ink);
  flex: none;
}

/* 零命中后的两个出口：全局 `.state-actions` 只给了 margin-top，
   这两个按钮不在 `.state` 里，得自己排成一行（3-2） */
.ask-next {
  display: flex;
  gap: var(--space-2);
  margin-top: var(--space-3);
}

/* ── 手机档 ──
   这一页是「输入 → 读答案」，所以输入框与答案的左右留白收到 12px 把宽度让给文字；
   答案卡的内边距也收一档（桌面 20/24 在 390 宽下只剩 320 的可读宽度）。 */
@media (max-width: 899px) {
  .ask-inner {
    padding: var(--space-3) var(--space-3) var(--space-6);
  }

  /* 顶栏已经写着「检索」：页头只留「检索问答」这一行标题与「历史」入口 ——
     那句两行说明收掉，把首屏让给下面的输入框与答案。 */
  .ask-page :deep(.u-ph-sub) {
    display: none;
  }

  /* 键盘提示是桌面专属（手机是软键盘的回车键），不占输入框右下角 */
  .ask-hint {
    display: none;
  }

  /* 抽屉在手机上是整幅，页面不再让位（桌面那条 min-width:1100 的规则本就不生效，
     这里只是把「万一」写死） */
  .ask-page.with-drawer {
    padding-right: 0;
  }

  .ask-tabs-row {
    margin-top: var(--space-2);
    margin-bottom: var(--space-3);
  }

  /* 输入框自己撑开一块可写的面积，手机上再高一点：软键盘会占掉下半屏，
     框太矮的话打完字就看不见自己写的第一行了 */
  .ask-input {
    padding: var(--space-3) var(--space-3) var(--space-10);
    font-size: 16px;
    line-height: 1.6;
  }

  .ask-actions {
    right: var(--space-2);
    bottom: var(--space-2);
  }

  .answer {
    padding: var(--space-4);
    font-size: 15px;
    line-height: 1.85;
  }

  .source,
  .hit {
    padding: var(--space-3);
    gap: var(--space-2);
  }

  /* 来源行的编号与标签在窄屏上会各占一列把标题挤成两行，收成一列竖排 */
  .source {
    gap: var(--space-2);
  }

  .section-title {
    margin-top: var(--space-6);
  }

  .hit-head {
    flex-wrap: wrap;
  }
}

/* ── v0.7：回答 + 来源证据栏 ── */
.qa-stage {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-5);
}

.qa-main {
  min-width: 0;
}

/* 宽窗：内容列从 920 放宽到 1260，回答列 + 360px 证据栏并排；
   证据栏吸在视口里，边读回答边核对来源，不用上下滚 */
@media (min-width: 1200px) {
  .ask-inner {
    max-width: 1260px;
  }

  .qa-stage {
    grid-template-columns: minmax(0, 1fr) 360px;
    align-items: start;
  }

  .qa-sources {
    position: sticky;
    top: calc(var(--h-topbar) + var(--space-4));
    max-height: calc(100vh - var(--h-topbar) - var(--space-8));
    overflow-y: auto;
    margin-top: var(--space-6);
    padding-left: var(--space-4);
    border-left: 1px solid var(--c-border);
  }

  .qa-sources .section-title {
    margin-top: 0;
  }

  .qa-sources {
    margin-top: 0;
    padding: var(--space-4);
    border-left: 1px solid var(--c-border);
    border-radius: var(--radius-md);
    background: var(--c-bg-1);
  }
}

.follow-ups {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  margin-top: var(--space-4);
}

.follow-ups-label {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.follow-up {
  padding: 7px var(--space-3);
  border: 1px solid var(--c-border);
  border-radius: 999px;
  background: var(--c-bg-1);
  color: var(--c-text-2);
  font: inherit;
  font-size: var(--fs-sm);
  line-height: 1.4;
  text-align: left;
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    border-color var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.follow-up:hover {
  border-color: var(--c-line-strong);
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.follow-up:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

@media (max-width: 899px) {
  .follow-up {
    min-height: 44px;
    padding: var(--space-2) var(--space-3);
  }
}
</style>
