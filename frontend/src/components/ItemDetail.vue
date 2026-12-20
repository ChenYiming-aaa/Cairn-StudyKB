<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { motion } from 'motion-v'

import { api, friendlyMessage, pollTask } from '../api/client'
import MindmapPane from './MindmapPane.vue'
import NoteEditor from './NoteEditor.vue'
import RawPane from './RawPane.vue'
import SummaryPane from './SummaryPane.vue'
import CompletenessList from './detail/CompletenessList.vue'
import DetailHeader from './detail/DetailHeader.vue'
import DocMinimap from './detail/DocMinimap.vue'
import InsightPanel from './detail/InsightPanel.vue'
import ProgressRing from './detail/ProgressRing.vue'
import StatTile from './detail/StatTile.vue'
import Button from '../ui/SpringButton.vue'
import Dialog from '../ui/Dialog.vue'
import EmptyState from '../ui/EmptyState.vue'
import Skeleton from '../ui/Loading.vue'
import Tabs from '../ui/AnimatedTabs.vue'
import Icon from '../ui/Icon.vue'
import { recordRead } from '../composables/useReading'
import { useMobile } from '../composables/useMobile'
import { useTheme } from '../composables/useTheme'
import { useToast } from '../composables/useToast'
import { useUi } from '../composables/useUi'
import { usable } from '../utils/components'
import { fullTime } from '../utils/format'
import { motionTransition } from '../utils/motion'

const props = defineProps({
  item: { type: Object, default: null },
  loading: { type: Boolean, default: false },
  // 同上：同一条内容的后台刷新（不是换内容），只走顶部一条细线，不换骨架屏
  refreshing: { type: Boolean, default: false },
  error: { type: String, default: '' },
  // D-01：空态要分两种——"库里有内容但没选中" vs "库里一条都没有"，
  // 后者说"从左侧选一条"是死路。默认 true，避免首次加载瞬间误报"还没有内容"。
  hasItems: { type: Boolean, default: true },
  // [{ id, name }]：详情里那个「移到哪个工作区」的下拉（T9.9）
  workspaces: { type: Array, default: () => [] },
})
const emit = defineEmits(['refresh', 'deleted', 'create', 'move'])

const toast = useToast()
const router = useRouter()
const { focusChunk, openSettings, componentsTick } = useUi()
// 导图是后端现场出的 SVG，明暗得前端告诉它（T6.7）；让它自己判断会和界面脱节
const { theme, resolvedMode } = useTheme()

const tab = ref('summary')
const organizing = ref(false)
// 重新整理确认：会重跑模型并覆盖机器整理产物（手改过笔记时还会覆盖手改），不能一点就写
const reorganizeOpen = ref(false)
// 引用指向整理笔记时定位的那一段：{ text, hint, key }
const noteFocus = ref(null)
// 手机档（画板 06）：底部吸底主操作条（要点数 / 题数 + 唯一主按钮）
const isMobile = useMobile()

/**
 * 概览抽屉默认关闭，从阅读区右上的「概览 x/y」打开。
 * 桌面档是右侧 320px 的非模态抽屉（可边读边看）；手机档（2026-12-19）是
 * 贴底的底部抽屉：最高 86dvh、内容在抽屉里滚，点遮罩 / 「关闭」/ Esc 都能退出。
 * 关闭后焦点回到触发按钮（键盘路径不丢）。
 */
const overviewOpen = ref(false)
function toggleOverview() {
  if (overviewOpen.value) {
    closeOverview()
    return
  }
  overviewOpen.value = true
  // 手机档带遮罩、是模态的：焦点跟进去；桌面档非模态，不抢阅读的焦点
  if (isMobile.value) nextTick(() => document.getElementById('detail-overview-close')?.focus())
}
function closeOverview() {
  if (!overviewOpen.value) return
  overviewOpen.value = false
  nextTick(() => document.getElementById('detail-overview-btn')?.focus())
}
function onOverviewKeydown(event) {
  if (event.key === 'Escape' && overviewOpen.value) closeOverview()
}
onMounted(() => window.addEventListener('keydown', onOverviewKeydown))
watch(
  () => props.item?.id,
  () => {
    overviewOpen.value = false
  }
)

/**
 * 阅读进度（v7，2026-12-19）：只统计「原文」页签的滚动比例。
 *
 * 为什么不按摘要/笔记算：那些页签往往一屏就看完，按它们算会把每条内容都记成 100%。
 * 原文才是真正会读很久的长文；PDF / Word / PPT / 图片各有自己的滚动容器，
 * 统一用捕获阶段的 scroll（不冒泡）监听 `.detail-body` 里任何一个滚动。
 * 记满 1% 才落一条记录，一屏就看完（不可滚）且确有内容时记 100%。
 */
const bodyRef = ref(null)
let readTimer = null
let rawSettleTimer = null
let readItemId = null
let lastReadRatio = -1

function readingScroller() {
  const body = bodyRef.value
  if (!body) return null
  const raw = body.querySelector('.raw-pane')
  if (!raw) return null
  const canScroll = (el) => el && el.scrollHeight > el.clientHeight + 8
  const scrollableY = (el) => {
    const v = getComputedStyle(el).overflowY
    return v === 'auto' || v === 'scroll'
  }
  const inner = [...raw.querySelectorAll('*')].find((el) => canScroll(el) && scrollableY(el))
  if (inner) return inner
  if (canScroll(raw) && scrollableY(raw)) return raw
  if (canScroll(body)) return body
  return null
}

function rawRatio() {
  const el = readingScroller()
  if (!el) return null
  const max = el.scrollHeight - el.clientHeight
  if (max <= 8) return 1
  return Math.min(1, Math.max(0, el.scrollTop / max))
}

function reportReading(itemId, ratio) {
  if (!itemId || ratio == null || !Number.isFinite(ratio)) return
  if (readItemId !== itemId) {
    readItemId = itemId
    lastReadRatio = -1
  }
  // 刚打开还停在顶部的 0 不落记录；但已经读过一部分后再回到顶部不拦（进度取最远，位置回到 0 是合法的）
  if (ratio < 0.01 && lastReadRatio < 0.01) return
  if (Math.abs(ratio - lastReadRatio) < 0.008 && !(ratio >= 0.995 && lastReadRatio < 0.995)) return
  lastReadRatio = ratio
  recordRead(itemId, ratio, { title: props.item?.title, category: props.item?.category })
}

function onBodyScroll() {
  const itemId = props.item?.id
  if (tab.value !== 'raw' || !itemId || readTimer) return
  readTimer = setTimeout(() => {
    readTimer = null
    if (tab.value !== 'raw' || props.item?.id !== itemId) return
    reportReading(itemId, rawRatio())
  }, 250)
}

function settleRawTab() {
  clearTimeout(rawSettleTimer)
  const itemId = props.item?.id
  if (tab.value !== 'raw' || !itemId || props.loading) return
  rawSettleTimer = setTimeout(() => {
    rawSettleTimer = null
    if (tab.value !== 'raw' || props.item?.id !== itemId) return
    const ratio = rawRatio()
    if (ratio != null) {
      reportReading(itemId, ratio)
      return
    }
    // 原文一屏就能看完（不可滚）：确有内容才算读过，避免加载中的空壳被记成 100%
    const raw = bodyRef.value?.querySelector('.raw-pane')
    const hasContent = Boolean(
      raw && (
        (raw.innerText || '').trim().length > 0 ||
        raw.querySelector('canvas, img, svg, .pdf-page')
      )
    )
    if (hasContent) reportReading(itemId, 1)
  }, 600)
}

watch(tab, (next, prev) => {
  // 离开原文页签前把当前滚动比例记下来（DOM 还是这一条的原文）；readItemId 校验避免
  // 换内容时把旧内容的滚动位置记到新内容头上
  if (prev === 'raw' && props.item && !props.loading && readItemId === props.item.id) {
    const ratio = rawRatio()
    if (ratio != null) reportReading(props.item.id, ratio)
  }
  clearTimeout(readTimer)
  readTimer = null
  if (next === 'raw') settleRawTab()
  else clearTimeout(rawSettleTimer)
})

watch(
  () => [props.item?.id, props.loading],
  () => {
    readItemId = null
    lastReadRatio = -1
    clearTimeout(readTimer)
    clearTimeout(rawSettleTimer)
    readTimer = null
    rawSettleTimer = null
    // 换一条内容时页签可能还停在「原文」：等内容就绪后补一次初测
    if (!props.loading && tab.value === 'raw' && props.item?.id) settleRawTab()
  }
)
/** 换内容时的进场过渡：时长读 --dur-enter，减少动效时归零（不是 1ms） */
const swapTransition = motionTransition()
/**
 * 入场只给「详情第一次画出来」那一次。
 *
 * motion 的 `initial` 在**每个新 key 挂载时**都会重新读一遍，所以换一条内容就会
 * 从 `opacity: 0` 重播一次 —— 连点列表时每点一下标题区空 180ms，看着像闪。
 * 点着列表找东西的人要的是「立刻换成那一条」，不是再看一遍入场。
 */
const detailEntered = ref(false)
onMounted(() => {
  detailEntered.value = true
})
// 问答点 [n] 跳过来时定位的那一段：{text, key}。key 每次跳转都变，
// 目的是让 RawPane 即使跳的是同一段也能重新滚动一次。
const focus = ref(null)
let stopPolling = null

// T9.11：试卷不出笔记（整理只出卷面概览），所以「整理笔记」页签对它不给
// —— 留着一个空编辑器，等于暗示「这里本该有笔记」
//
// 2026-12-04：导图从「整理笔记」里的折叠块**回到一级页签**（之前 2026-11-17 降下去过）。
// 降下去的理由是「导图与笔记同源」，但落地后两块在同一个滚动容器里抢高度：
// 笔记编辑器被压到只剩几行，导图又被挤成一条窄缝，两边都看不清。
// 同源不等于同屏——它们是同一份内容的两种排版，各自需要整块高度。
const TABS_ALL = [
  { key: 'summary', label: '摘要与要点' },
  { key: 'note', label: '整理笔记' },
  { key: 'raw', label: '原文' },
  { key: 'mindmap', label: '思维导图' },
]
// 试卷没有笔记页签；导图是它唯一的结构视图，所以留着
const tabs = computed(() =>
  props.item?.kind === 'exam' ? TABS_ALL.filter((entry) => entry.key !== 'note') : TABS_ALL
)

const isPending = computed(() => props.item?.status !== 'ready')
const busy = computed(() => organizing.value || props.item?.status === 'organizing')

/**
 * 能不能「导入试卷」（T10.3）：得有一份读完的原件，且是能出题的类型。
 * 只认 PDF 与图片 —— Word 试卷也常见，但版式还原出来的题号不可靠，
 * 先用最稳的两类，别在没验证过的格式上给入口。
 */
const EXAM_EXTS = ['pdf', 'png', 'jpg', 'jpeg', 'webp']
const isOcrFile = computed(() =>
  EXAM_EXTS.includes(String(props.item?.file?.ext || '').toLowerCase())
)
const canImportExam = computed(() => {
  const file = props.item?.file
  if (!file) return false
  return EXAM_EXTS.includes(String(file.ext || '').toLowerCase())
    && file.ocr_status === 'done' && Number(file.page_count || 0) > 0
})

/**
 * 是 PDF/图片但还没读完（5-3）：按钮要**出现但禁用**，旁边说清差在哪 ——
 * 整个不渲染时，用户只会认为这个版本不支持试卷导入。
 */
const examBlockedByRead = computed(() =>
  isOcrFile.value && Boolean(props.item?.file) && !canImportExam.value
)

/**
 * 原件读字状态（6-3）。关掉采集面板后，这份 PDF 在界面上「失踪」过：
 * 详情只写「待整理」，点整理得到「还在读字」的 409（而实际什么都没在跑），
 * 采集面板里那张卡早没了，也没有任何「重读」入口。
 */
const ocrProgress = ref(null)      // `/knowledge/{id}/ocr` 的最近一次结果
const ocrReady = ref(null)         // 识别组件能不能用：null 还没查到
const reocrBusy = ref(false)
let ocrTimer = null

const fileWord = computed(() => (isOcrFile.value ? '识别' : '读取'))
const fileState = computed(() => {
  const file = props.item?.file
  if (!file) return null
  const status = String(file.ocr_status || '')
  const total = Number(file.page_count || 0)
  const done = Number(ocrProgress.value?.done_pages ?? 0)
  if (status === 'done') return { text: total ? `已${fileWord.value} ${total} 页` : `已${fileWord.value}`, tone: 'ok' }
  if (status === 'partial') return { text: `已${fileWord.value} ${done}/${total} 页`, tone: 'warn' }
  if (status === 'running') return { text: `正在${fileWord.value}${total ? ` ${done}/${total} 页` : ''}`, tone: 'busy' }
  if (status === 'failed') return { text: `${fileWord.value}没成功`, tone: 'bad' }
  if (status === 'pending') return { text: ocrReady.value === false ? '缺「本地识别」组件' : '还没开始读字', tone: 'warn' }
  if (status === 'none') return { text: '这类文件读不出文字', tone: 'bad' }
  return null
})
/** 没读完、但还有救（能重读）；`none` 是格式本身读不出字，给重读也没用 */
const needsRead = computed(() => {
  const status = String(props.item?.file?.ocr_status || '')
  return Boolean(props.item?.file) && status !== 'done' && status !== 'none'
})

async function probeOcr() {
  try {
    const data = await api.components()
    ocrReady.value = usable((data.items || []).find((item) => item.id === 'ocr'))
  } catch {
    ocrReady.value = null
  }
}

// 装好/卸载组件后重探（6-1）：详情页那个「去装识别组件 / 重读」按钮要跟着换
watch(componentsTick, probeOcr)

async function loadOcrProgress() {
  if (!props.item?.id || !isOcrFile.value) return
  try {
    const data = await api.ocrProgress(props.item.id)
    ocrProgress.value = data
    if (data.status === 'running') scheduleOcr()
  } catch {
    // 进度拿不到就不显示页数，别把「查不到」说成「0 页」
  }
}

function scheduleOcr() {
  if (ocrTimer) return
  ocrTimer = setTimeout(async () => {
    ocrTimer = null
    await loadOcrProgress()
  }, 2500)
}

/** 重读：原件已在库，重新排队一次识别（6-3 的出口） */
async function reocr() {
  const item = props.item
  if (!item || reocrBusy.value) return
  reocrBusy.value = true
  try {
    await api.reocr(item.id)
    toast.info(`已重新排队${fileWord.value}，读完就能整理`)
    emit('refresh', item.id)
    await loadOcrProgress()
    scheduleOcr()
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    reocrBusy.value = false
  }
}

function openExamReview() {
  const fileId = props.item?.file?.id
  if (fileId) router.push(`/exam/${fileId}`)
}

watch(
  () => props.item?.id,
  () => {
    tab.value = 'summary'
    focus.value = null
    noteFocus.value = null
    reorganizeOpen.value = false
    ocrProgress.value = null
    if (ocrTimer) {
      clearTimeout(ocrTimer)
      ocrTimer = null
    }
    loadOcrProgress()
    probeOcr()
  },
  { immediate: true }
)

/**
 * 掌握度（按题算，后端 `/api/stats/mastery/{id}`）。
 *
 * 取不到时**整块不渲染**，不用 0% 冒充「一题都不会」——「还没出题」「没练过」
 * 「取不到」是三件不同的事，界面上不能长成同一个样子。
 * 换内容、重新整理后都重取；作答发生在练习/复习页，回到详情页时会重新挂载。
 */
const mastery = ref(null)
let masterySeq = 0

async function loadMastery() {
  const id = props.item?.id
  mastery.value = null
  if (!id) return
  const seq = ++masterySeq
  try {
    const data = await api.itemMastery(id)
    if (seq === masterySeq) mastery.value = data
  } catch {
    if (seq === masterySeq) mastery.value = null
  }
}

watch(
  () => [props.item?.id, props.item?.updated_at],
  loadMastery,
  { immediate: true }
)

const masteryPercent = computed(() => mastery.value?.mastery ?? 0)
const masteryCenter = computed(() => {
  const value = mastery.value?.mastery
  return value === null || value === undefined ? '—' : `${value}%`
})
/** 80 以上算稳，40 以下提醒还没成型；颜色只做补充，数字本身已经说清 */
const masteryTone = computed(() => {
  const value = mastery.value?.mastery
  if (value === null || value === undefined) return 'primary'
  if (value >= 80) return 'success'
  if (value >= 40) return 'primary'
  return 'warning'
})
const masteryHint = computed(() => {
  const data = mastery.value
  if (!data) return ''
  if (!data.questions) return '还没有题'
  return `${data.correct}/${data.questions} 题`
})
const masteryNote = computed(() => {
  const data = mastery.value
  if (!data) return ''
  if (!data.questions) return '去练习页出几道题，这里才有可算的掌握度。'
  if (!data.practiced) return `共 ${data.questions} 题，还没练过。`
  if (data.due) return `${data.due} 题到了该复习的时间。`
  if (data.pending) return `${data.pending} 题待人工判断，暂时不算对也不算错。`
  return '按每道题最近一次判定计入，不是按作答次数。'
})

// 试卷的「整理笔记」页签不存在，但 tab 可能还停在那儿（刚从普通资料切过来）
watch(tabs, (list) => {
  if (!list.some((entry) => entry.key === tab.value)) tab.value = 'summary'
})

/** 来源卡片跳转：条目换了也要生效，所以同时监听 item.id 与 focusChunk */
watch(
  () => [props.item?.id, focusChunk.value],
  () => {
    const target = focusChunk.value
    if (!target || !props.item || target.itemId !== props.item.id) return
    // 笔记片段在 textarea 里定位不到：切到「整理笔记」页签，由预览渲染后定位高亮
    tab.value = target.source === 'note' ? 'note' : 'raw'
    if (target.source === 'note') {
      focus.value = null
      noteFocus.value = {
        text: target.text || '',
        hint: target.hint || '',
        key: (noteFocus.value?.key || 0) + 1,
      }
    } else {
      noteFocus.value = null
      focus.value = {
        text: target.text,
        chunkId: target.chunkId || null,
        hint: target.hint || '',
        key: Date.now(),
      }
    }
    focusChunk.value = null
  },
  { immediate: true }
)

function stop() {
  if (stopPolling) {
    stopPolling()
    stopPolling = null
  }
}

function requestOrganize() {
  const item = props.item
  if (!item || busy.value) return
  if (item.status === 'ready') {
    reorganizeOpen.value = true
    return
  }
  organize()
}

function confirmReorganize() {
  reorganizeOpen.value = false
  organize()
}

function organize() {
  const item = props.item
  if (!item || busy.value) return
  organizing.value = true
  api
    .organize(item.id)
    .then((res) => {
      stopPolling = pollTask(res.task_id, {
        onUpdate: (task) => {
          if (task.status === 'done') {
            stop()
            organizing.value = false
            toast.ok('整理完成')
            emit('refresh', item.id)
          } else if (task.status === 'failed') {
            stop()
            organizing.value = false
            toast.error(`这次没整理成功：${task.error_msg || task.error_code || '原因没记下来'}。点「重新整理」再试一次；还不行去任务中心看原因。`)
            emit('refresh', item.id)
          }
        },
      })
    })
    .catch((err) => {
      organizing.value = false
      toast.error(friendlyMessage(err))
      emit('refresh', item.id)
    })
}

/** 详情里的下拉：改这一条的位置。空串 = 未归类（PATCH 里 null 就是「移出工作区」） */
function onWorkspaceChange(payload) {
  emit('move', payload)
}

/** 删除：确认框移到 DetailHeader 里（那里能写清后果），这里只负责真的删 */
function remove() {
  const item = props.item
  if (!item) return
  api
    .deleteItem(item.id)
    .then(() => {
      toast.ok('已删除这条')
      emit('deleted', item.id)
    })
    .catch((err) => toast.error(friendlyMessage(err)))
}

function onNoteSaved() {
  emit('refresh', props.item.id)
}

/** 「练这条」：只接一根线 —— 练习页本来就有「从哪条材料出题」，缺的只是把当前这条带过去 */
function practiceThis() {
  router.push({ path: '/practice', query: { item: String(props.item.id) } })
}

/* ── 概览面板的数据 ──
 * 全部从已有字段推导，不新增接口、不编造数字：
 * key_points 可能是数组也可能是 JSON 字符串（老数据），两种都要吃得下。 */
function asList(value) {
  if (Array.isArray(value)) return value
  if (typeof value === 'string' && value.trim()) {
    try {
      const parsed = JSON.parse(value)
      return Array.isArray(parsed) ? parsed : []
    } catch {
      return []
    }
  }
  return []
}

const points = computed(() => asList(props.item?.key_points))
/** 字数去掉空白再算：中文原文里的换行与缩进不是内容 */
const textLength = computed(() => String(props.item?.raw_content || '').replace(/\s/g, '').length)
const noteLength = computed(() => String(props.item?.structured_note || '').replace(/\s/g, '').length)

/**
 * 段数（2026-12-05 修）：原来只按空行切，而真实正文里三条来源一条空行都没有
 * —— PDF、维基、公众号全是「一段一个换行」。于是页签角标恒为 1，
 * 明明 7,000 字的文章看起来像一段话。有空行按空行切，没有就按单换行切。
 */
function countParagraphs(text) {
  const body = String(text || '')
  const blocks = body.split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean)
  if (blocks.length > 1) return blocks.length
  return body.split('\n').map((p) => p.trim()).filter(Boolean).length
}

const paragraphCount = computed(() => countParagraphs(props.item?.raw_content))
/** 分页原件（PDF / 图片）的页数：这时「原文」的主角是页，不是段 */
const pageCount = computed(() => Number(props.item?.file?.page_count || 0))
/** 原文的计量：有页说页、没页说段 —— 一个 15 页的 PDF 标「1 段」会让人以为没读进来 */
const rawUnit = computed(() =>
  pageCount.value > 1
    ? { count: pageCount.value, unit: '页' }
    : { count: paragraphCount.value, unit: '段' }
)

/** 完善度清单：判断条件全部是本地就能算出来的事实 */
const steps = computed(() => {
  const list = [
    {
      key: 'raw',
      label: '有原文',
      done: textLength.value > 0,
      hint: textLength.value
        ? `${textLength.value.toLocaleString()} 字 · ${rawUnit.value.count} ${rawUnit.value.unit}`
        : '还没有正文',
    },
    {
      key: 'organized',
      label: '已整理',
      done: props.item?.status === 'ready',
      hint: props.item?.status === 'ready' ? '摘要、要点与笔记已生成' : '整理后会生成摘要、要点和笔记',
      action: '开始整理',
    },
    {
      key: 'points',
      label: '有要点',
      done: points.value.length > 0,
      hint: points.value.length ? `${points.value.length} 条要点` : '整理时一并生成',
    },
  ]

  // 试卷没有笔记页签，清单里也不该出现「有笔记」这一步
  if (props.item?.kind !== 'exam') {
    list.push({
      key: 'note',
      label: '有笔记',
      done: noteLength.value > 0,
      hint: noteLength.value ? `${noteLength.value.toLocaleString()} 字${props.item?.note_edited ? '（已手改）' : ''}` : '写一份自己的整理，复习时更有用',
      action: noteLength.value ? '' : '去写笔记',
    })
  }

  return list
})

const doneCount = computed(() => steps.value.filter((step) => step.done).length)
const percent = computed(() =>
  steps.value.length ? Math.round((doneCount.value / steps.value.length) * 100) : 0
)

/** 清单里的动作：只做当前页面能完成的事，不跳来跳去 */
function onStepAction(key) {
  if (key === 'organized') organize()
  else if (key === 'note') tab.value = 'note'
}

/** 页签上的计数：只在真有意义的地方给，不给的地方不显示，避免一排零 */
const tabsMeta = computed(() =>
  tabs.value.map((entry) => {
    const icon = { summary: 'summary', note: 'note', raw: 'doc', mindmap: 'mindmap' }[entry.key]
    let count = 0
    if (entry.key === 'summary') count = points.value.length
    if (entry.key === 'raw') count = rawUnit.value.count
    return { id: entry.key, label: entry.label, icon, count }
  })
)

onBeforeUnmount(() => {
  stop()
  if (ocrTimer) clearTimeout(ocrTimer)
  ocrTimer = null
  clearTimeout(readTimer)
  clearTimeout(rawSettleTimer)
  readTimer = null
  rawSettleTimer = null
  window.removeEventListener('keydown', onOverviewKeydown)
})
</script>

<template>
  <section class="detail">
    <div v-if="refreshing" class="detail-refreshing" role="status" aria-label="正在更新这条内容" />

    <!-- 加载：骨架与真实结构同构（页头 + 面板 + 页签 + 正文），内容到达时不整块跳动 -->
    <div v-if="loading" class="detail-loading">
      <Skeleton variant="text" width="40%" height="14px" />
      <Skeleton variant="text" width="70%" height="26px" />
      <Skeleton variant="block" height="120px" />
      <div class="detail-loading-body">
        <Skeleton variant="text" width="88%" :index="1" />
        <Skeleton variant="text" width="76%" :index="2" />
        <Skeleton variant="text" width="82%" :index="3" />
        <Skeleton variant="text" width="54%" :index="4" />
      </div>
    </div>

    <div v-else-if="error" class="detail-state">
      <EmptyState icon="alert" title="详情加载失败" :description="`${error}。内容还在，重试一次通常就好。`">
        <Button icon="refresh" @click="emit('refresh', item?.id)">重试</Button>
      </EmptyState>
    </div>

    <div v-else-if="!item" class="detail-state">
      <!-- D-01：两种空态分开说，否则「库里有内容但没选中」会被说成「还没有内容」。
           2026-12-03：第二句砍掉「整理完成后，摘要、要点与思维导图都会出现在这里」——
           用户此刻要的是「怎么开始」，不是产物清单；产物列在左侧筛选与页签里都有。 -->
      <EmptyState
        v-if="hasItems"
        icon="inbox"
        title="这里放你的摘要、笔记和原文"
        description="从左侧选一条开始读。"
      />
      <EmptyState
        v-else
        icon="inbox"
        title="这里放你的内容"
        description="还没有采集过内容。粘一条链接、传一个文件，或者记一段笔记，整理之后就在这里了。"
      >
        <Button variant="primary" icon="plus" @click="emit('create')">采集内容</Button>
      </EmptyState>
    </div>

    <template v-else>
      <div class="detail-main">
        <!-- key 绑 item.id 是必须的：换一条内容时页头那一层要重新进场。
             概览已经挪到右侧一栏（见下面），这一层只剩页头，所以不再带折叠状态。 -->
        <motion.div
          :key="item.id"
          class="detail-head"
          :initial="detailEntered ? false : { opacity: 0, y: 6 }"
          :animate="{ opacity: 1, y: 0 }"
          :transition="swapTransition"
        >
          <DetailHeader
            :item="item"
            :busy="busy"
            :organizing="organizing"
            :reocr-busy="reocrBusy"
            :file-state="fileState"
            :needs-read="needsRead"
            :ocr-ready="ocrReady"
            :can-import-exam="canImportExam"
            :exam-blocked-by-read="examBlockedByRead"
            :workspaces="workspaces"
            @organize="requestOrganize"
            @remove="remove"
            @practice="practiceThis"
            @reocr="reocr"
            @install-ocr="openSettings('downloads')"
            @import-exam="openExamReview"
            @move="onWorkspaceChange"
            @title-saved="emit('refresh', item.id)"
            :overview-label="`${doneCount}/${steps.length}`"
            :overview-open="overviewOpen"
            @toggle-overview="toggleOverview"
          />
        </motion.div>

        <p v-if="item.truncated" class="truncated-note">
          原文超过 5 万字，整理时只读开头 4 万字和结尾 1 万字；原文完整保留，不受影响。
        </p>

        <Tabs v-model="tab" :tabs="tabsMeta" class="detail-tabs" />

        <div ref="bodyRef" class="detail-body" @scroll.capture="onBodyScroll">
          <SummaryPane v-show="tab === 'summary'" :item="item" />

          <div v-show="tab === 'note'" class="pane pane-note">
            <NoteEditor
              :key="item.id"
              :item-id="item.id"
              :note="item.structured_note || ''"
              :focus="noteFocus"
              @saved="onNoteSaved"
            />
          </div>

          <!-- T9.10：原文按原件格式分派（PDF 页图、Word 版式、PPT 大纲、图片对照）；
               active 传下去，页签没打开时不发任何取页请求 -->
          <RawPane v-show="tab === 'raw'" :item="item" :focus="focus" :active="tab === 'raw'" />

          <!-- 导图按笔记的标题层级画：笔记改了，updated_at 变，图就重新取。
               独立页签给它整块高度（2026-12-04 从折叠块改回来）。 -->
          <MindmapPane
            v-if="tab === 'mindmap'"
            :item-id="item.id"
            :updated-at="item.updated_at || ''"
            :theme="theme"
            :mode="resolvedMode"
            @organize="organize"
          />
        </div>
      </div>

      <!-- 手机档吸底主操作条（画板 06）：拇指区唯一实心按钮；要点数 / 题数来自已加载的数据 -->
      <div v-if="isMobile" class="m-detail-cta">
        <span class="m-detail-cta-meta">
          {{ points.length }} 条要点<template v-if="mastery?.questions"> · {{ mastery.questions }} 道题</template>
        </span>
        <Button
          v-if="item.status !== 'ready' && item.kind !== 'exam'"
          variant="primary"
          icon="refresh"
          :loading="busy"
          @click="organize"
        >
          {{ organizing ? '整理中…' : '开始整理' }}
        </Button>
        <Button
          v-else
          variant="primary"
          icon="practice"
          @click="practiceThis"
        >
          开始练习
        </Button>
      </div>

      <!-- 总体概览（v0.7）：从常驻侧栏 / 正文上方收成按需打开的抽屉，默认关闭。
           桌面档是右侧 320px 的非模态抽屉；手机档（2026-12-19）是贴底的底部抽屉
           （圆角上沿 + 抓手 + 标题栏，最高 86dvh，自带遮罩），入口同样是页头的「概览 x/y」。 -->
      <Transition name="ov-fade">
        <button
          v-if="overviewOpen"
          class="ov-scrim"
          type="button"
          aria-label="关闭概览"
          @click="closeOverview()"
        />
      </Transition>
      <Transition name="ov-drawer">
        <aside v-if="overviewOpen" id="detail-overview" class="ov-drawer" aria-label="总体概览">
          <!-- 底部抽屉的抓手与标题栏：桌面档不渲染（display:none）。
               内容面板自带头部（「内容概览」+ 折叠开关），手机档收掉它，标题只在这里出现一次。 -->
          <header class="ov-sheet-head">
            <span class="ov-sheet-grip" aria-hidden="true" />
            <div class="ov-sheet-bar">
              <h2 class="ov-sheet-title">内容概览</h2>
              <button
                id="detail-overview-close"
                type="button"
                class="ov-sheet-close"
                aria-label="关闭概览"
                @click="closeOverview()"
              >
                <Icon name="x" :size="18" />
              </button>
            </div>
          </header>
          <InsightPanel
            class="detail-insight"
            column
            :headline="`${doneCount} / ${steps.length} 步已完成`"
            :percent="percent"
          >
          <div class="stat-grid">
            <StatTile
              compact
              label="原文"
              :value="textLength.toLocaleString()"
              unit="字"
              :hint="rawUnit.count ? `${rawUnit.count} ${rawUnit.unit}` : '还没有正文'"
              icon="doc"
            />
            <StatTile
              compact
              label="要点"
              :value="points.length"
              unit="条"
              :hint="points.length ? '整理产出' : '整理后生成'"
              icon="summary"
            />
            <StatTile
              compact
              label="笔记"
              :value="noteLength.toLocaleString()"
              unit="字"
              :hint="item.note_edited ? '你手改过' : noteLength ? '由整理生成' : '还没写'"
              icon="note"
              :tone="item.note_edited ? 'warning' : 'neutral'"
            />
            <StatTile
              compact
              label="状态"
              :value="isPending ? '待整理' : '已整理'"
              :hint="fullTime(item.updated_at || item.created_at)"
              icon="clock"
              :tone="item.status === 'failed' ? 'danger' : 'neutral'"
            />
          </div>

          <DocMinimap :text="item.raw_content || ''" />

          <!-- 完善度：环给一个总量，清单给下一步。清单比环更能指导行动，所以两个都要 -->
          <template #side>
            <!-- 两个环回答两个问题：整理到哪一步了 / 现在到底会不会。
                 混成一个环会让「整理完了」看起来像「学会了」 -->
            <div class="side-rings">
              <div class="side-ring">
                <ProgressRing
                  :percent="percent"
                  :center-label="`${doneCount}/${steps.length}`"
                  :size="56"
                  :caption="`${doneCount} / ${steps.length} 步已完成`"
                />
                <p class="side-title">完善度</p>
                <p class="side-hint">{{ doneCount }}/{{ steps.length }} 步</p>
              </div>

              <div v-if="mastery" class="side-ring">
                <ProgressRing
                  :percent="masteryPercent"
                  :center-label="masteryCenter"
                  :size="56"
                  :tone="masteryTone"
                  :caption="`掌握度 ${masteryCenter}`"
                />
                <p class="side-title">掌握度</p>
                <p class="side-hint">{{ masteryHint }}</p>
              </div>
            </div>

            <p class="side-desc">
              {{ mastery ? masteryNote : (percent === 100 ? '这一步都做完了，接下来去练习或复习。' : '按顺序补齐，整理出的笔记才真正能用。') }}
            </p>

            <CompletenessList :steps="steps" :busy="busy" @action="onStepAction" />
            </template>
          </InsightPanel>
        </aside>
      </Transition>

      <Dialog
        :open="reorganizeOpen"
        title="重新整理这条内容？"
        size="sm"
        @close="reorganizeOpen = false"
      >
        <p class="reorg-text">
          会按原文重新生成标题、摘要、要点和笔记。
          <template v-if="item.note_edited">
            <b>你手改过的笔记会被覆盖</b>，不会自动留底。
          </template>
          大约几秒到十几秒，期间可以继续看其他内容。
        </p>
        <template #footer>
          <Button @click="reorganizeOpen = false">取消</Button>
          <Button variant="primary" icon="refresh" data-autofocus @click="confirmReorganize">
            重新整理
          </Button>
        </template>
      </Dialog>
    </template>
  </section>
</template>

<style scoped>
/* v0.7 阅读舞台：详情是一列（页头 → 页签 → 正文），正文列固定 700px 居中；
   概览从常驻一栏收成右侧 320px 抽屉，默认关闭（见 .ov-drawer）。
   这样正文不再被筛选栏 / 概览栏挤到 449px 宽，长文一行 30 字出头的阅读节奏才成立。 */
.detail {
  position: relative;
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: 100%;
  padding: var(--space-6) var(--space-10) 0;
  background: var(--c-bg-0);
}

@media (max-width: 999px) {
  .detail {
    padding-left: var(--space-6);
    padding-right: var(--space-6);
  }
}

.detail-main {
  flex: 1 1 auto;
  width: 100%;
  max-width: 700px;
  margin-inline: auto;
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
}

/* 概览抽屉：桌面档是右侧 320px 的非模态抽屉（顶到顶栏下沿，可边读边看）；
   手机档（≤899）改成贴底的底部抽屉，自带遮罩（.ov-scrim）。 */
.ov-drawer {
  position: fixed;
  top: var(--h-topbar);
  right: 0;
  bottom: 0;
  z-index: 46;
  width: min(320px, 92vw);
  overflow-y: auto;
  padding: var(--space-4) var(--space-4) var(--space-8);
  background: var(--c-bg-1);
  border-left: 1px solid var(--c-border);
  box-shadow: var(--shadow-md);
  overscroll-behavior: contain;
}

/* 底部抽屉的抓手与标题栏：只在手机档出现（见下面的媒体查询） */
.ov-sheet-head {
  display: none;
}

.ov-drawer-enter-active,
.ov-drawer-leave-active {
  transition:
    transform var(--dur-enter) var(--ease-out),
    opacity var(--dur-enter) var(--ease-out);
}

.ov-drawer-enter-from,
.ov-drawer-leave-to {
  transform: translateX(18px);
  opacity: 0;
}

.ov-scrim {
  display: none;
}

/* 遮罩与抽屉同一段 180ms 淡变（进出都走 Transition，关闭时不至于一帧消失） */
.ov-fade-enter-active,
.ov-fade-leave-active {
  transition: opacity var(--dur-enter) var(--ease-out);
}

.ov-fade-enter-from,
.ov-fade-leave-to {
  opacity: 0;
}

@media (prefers-reduced-motion: reduce) {
  .ov-drawer-enter-active,
  .ov-drawer-leave-active,
  .ov-fade-enter-active,
  .ov-fade-leave-active {
    transition: none;
  }
}

/* 页头这一块是换内容时进场的那一层：不参与伸缩，高度按内容走 */
.detail-head {
  flex: none;
}

/* 加载态与空态只有一个孩子：让它跨满两行，否则按第一行（auto）的高度贴顶 */
.detail-state {
  flex: 1 1 auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 0;
  padding-bottom: var(--space-10);
}

.detail-loading {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-4) 0;
}

.detail-loading-body {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  margin-top: var(--space-4);
}

/* 后台刷新：2px 细线从左往右扫一眼，不动内容。不是进度条（拿不到真实进度），
   只说「这条正在更新」，所以不给百分比也不给文字 */
.detail-refreshing {
  flex: 0 0 auto;
  height: 2px;
  margin: 0 0 var(--space-2);
  border-radius: 1px;
  background: linear-gradient(90deg, transparent, var(--c-primary), transparent);
  background-size: 40% 100%;
  background-repeat: no-repeat;
  animation: detail-refreshing 1.1s linear infinite;
}

@keyframes detail-refreshing {
  from {
    background-position: -40% 0;
  }

  to {
    background-position: 140% 0;
  }
}

/* 减少动效时停扫，但不能让它变成一道卡在左边的脏边：
   扫光靠的是 40% 宽的渐变色块在动，停住后只会在左端留一小截。
   改成铺满整行后它是一条两端渐隐的细线，仍然读作「这里在更新」。
   非视觉用户由模板上的 role="status" 兜着，不依赖这条线。 */
@media (prefers-reduced-motion: reduce) {
  .detail-refreshing {
    animation: none;
    background-size: 100% 100%;
  }
}

/* 右侧一栏里的概览：外边距交给 `.detail-side`，这里只负责「铺满这一列」 */
.detail-insight {
  width: 100%;
}

/* 四个指标块：紧凑版在 216px 的侧栏里排一列（两列会把「1,240 字」折成两行）；
   手机上侧栏回到正文上方、占满整屏宽，这时候两列才省高度。 */
.stat-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-1);
}

/* 侧栏顶部：环 + 一句结论 */
/* 两个环并排：每个都自带标题与一行数字，不再共用一段说明 */
.side-rings {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-3);
}

.side-ring {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  min-width: 0;
  text-align: center;
}

.side-title {
  margin: 0;
  font-size: var(--fs-xs);
  font-weight: 600;
  color: var(--c-text-1);
}

.side-hint {
  margin: 0;
  font-size: 10px;
  line-height: 1.4;
  color: var(--c-text-3);
  font-variant-numeric: tabular-nums;
}

.side-desc {
  margin: 0;
  font-size: var(--fs-xs);
  line-height: 1.55;
  color: var(--c-text-3);
}

.truncated-note {
  flex: none;
  margin: var(--space-3) 0 0;
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--c-warning-border);
  border-radius: var(--radius-sm);
  background: var(--c-warning-soft);
  color: var(--c-warning-ink);
  font-size: var(--fs-xs);
  line-height: var(--lh-body);
}

/* 2026-12-05：正文成了有圆角的「纸面」之后，原来那条通栏下边线就多余了——
   它会横穿纸面上方的两个圆角缺口，看着像纸被线切开。页签的选中指示条自己
   就是唯一的横线，留 12px 让纸面作为独立一层浮起来。
   选择器必须走 :deep()：`Tabs` 的根节点拿不到本组件的 scope 属性，
   直接写 `.detail-tabs` 是一条永远不命中的死规则（连带原来的 margin-top 一起失效了）。 */
.detail :deep(.detail-tabs) {
  flex: none;
  margin-top: var(--space-4);
  margin-bottom: var(--space-3);
  border-bottom: 0;
}

.detail-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}

/* ── 手机档 ──
   详情在手机上是一整屏（列表让位），左右只留 12px：40px 的纸面边距在 390 宽的屏幕上
   会把正文压到 310px，中文一行不到 20 字。上下同理收一档，顶部返回条已经给了视觉留白。 */
@media (max-width: 899px) {
  .detail {
    padding: var(--space-3) var(--space-3) 0;
  }

  /* 概览在手机档改成贴底的底部抽屉（2026-12-19）：
     桌面那版是贴在右边的 320px 竖栏，390 宽的屏幕上会把正文盖掉一整条；
     底部抽屉只占下方不超过 86dvh，上面露出的部分仍看得见读到哪。
     遮罩铺满整屏（含顶部返回条）：它是模态的，点哪一块外面都收起。 */
  .ov-scrim {
    display: block;
    position: fixed;
    inset: 0;
    z-index: 45;
    padding: 0;
    border: 0;
    background: var(--overlay-scrim-soft);
  }

  .ov-drawer {
    top: auto;
    left: 0;
    right: 0;
    bottom: 0;
    width: 100%;
    max-height: 86vh;
    max-height: 86dvh;
    padding: 0 0 calc(var(--space-4) + env(safe-area-inset-bottom, 0px));
    border-left: 0;
    border-top: 1px solid var(--c-border);
    border-radius: var(--radius-lg) var(--radius-lg) 0 0;
    box-shadow: 0 -12px 36px rgb(20 18 14 / 0.22);
  }

  /* 底部抽屉从下往上滑入（桌面档是从右滑入的 18px 位移 + 淡入） */
  .ov-drawer-enter-from,
  .ov-drawer-leave-to {
    transform: translateY(100%);
    opacity: 1;
  }

  .ov-sheet-head {
    /* 内容滚很长时标题栏钉在抽屉顶部，抓手和「关闭」一直够得着 */
    position: sticky;
    top: 0;
    z-index: 2;
    display: block;
    padding: 8px var(--space-3) 0;
    background: var(--c-bg-1);
    border-radius: var(--radius-lg) var(--radius-lg) 0 0;
  }

  .ov-sheet-grip {
    display: block;
    width: 36px;
    height: 4px;
    margin: 0 auto 2px;
    border-radius: 999px;
    background: var(--c-line-strong);
  }

  .ov-sheet-bar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-2);
    min-height: 44px;
  }

  .ov-sheet-title {
    margin: 0;
    font-size: var(--fs-md);
    font-weight: 600;
    line-height: var(--lh-title);
    color: var(--c-text-1);
  }

  .ov-sheet-close {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 44px;
    height: 44px;
    margin-right: calc(var(--space-2) * -1);
    padding: 0;
    border: 0;
    border-radius: 999px;
    background: transparent;
    color: var(--c-text-2);
    cursor: pointer;
  }

  .ov-sheet-close:hover {
    background: var(--c-bg-2);
    color: var(--c-text-1);
  }

  .ov-sheet-close:focus-visible {
    outline: none;
    box-shadow: var(--focus-ring);
  }

  /* 面板在抽屉里不再套一层卡片：抽屉本身就是纸面，自带圆角与边界。
     面板头部（标题 + 折叠开关）收掉——标题已在抽屉标题栏里，抽屉里也不再折叠一次。 */
  .ov-drawer .detail-insight {
    width: auto;
    margin: 0 var(--space-3);
    border: 0;
    border-radius: 0;
    background: transparent;
  }

  .ov-drawer :deep(.insight-head) {
    display: none;
  }

  .ov-drawer :deep(.insight-body) {
    padding: var(--space-2) var(--space-1) 0;
  }

  /* 四个指标块排 2×2：320px 抽屉里两列比一列省一半高度 */
  .stat-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  /* 页签可横向滑动（AnimatedTabs 自己就是 overflow-x:auto），
     但 390 宽下四项原本只露三项：手机档改为等宽铺满、收起图标与多余内边距 */
  .detail :deep(.detail-tabs) {
    margin-top: var(--space-3);
    margin-bottom: var(--space-2);
  }

  .detail :deep(.detail-tabs .a-tab) {
    flex: 1 1 0;
    min-width: 0;
    justify-content: center;
    gap: 4px;
    padding: var(--space-2) 2px;
    font-size: var(--fs-xs);
  }

  .detail :deep(.detail-tabs .a-tab > svg) {
    display: none;
  }

  .detail :deep(.detail-tabs .a-tab-count) {
    min-width: 16px;
    padding: 0 4px;
  }

  .detail-state {
    padding-bottom: var(--space-6);
  }

  /* 正文纸面的内边距在手机上收一档：`app.css` 的 .pane 是 16/20/24 */
  .detail-body :deep(.pane) {
    padding: var(--space-3) var(--space-3) var(--space-5);
  }
}

/* ── 手机档吸底主操作条（画板 06）── */
.m-detail-cta {
  display: none;
}

@media (max-width: 899px) {
  .m-detail-cta {
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 42;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-3);
    min-height: 64px;
    padding: 10px var(--space-3) calc(10px + env(safe-area-inset-bottom, 0px));
    background: var(--c-bg-1);
    border-top: 1px solid var(--c-border);
  }

  .m-detail-cta-meta {
    font-size: var(--fs-xs);
    color: var(--c-text-2);
    font-variant-numeric: tabular-nums;
  }

  .m-detail-cta .btn {
    min-height: 44px;
    min-width: 132px;
    border-radius: 10px;
  }

  /* 正文底部给吸底条让位 */
  .detail-body {
    padding-bottom: 84px !important;
  }
}

.reorg-text {
  margin: 0;
  font-size: var(--fs-md);
  line-height: var(--lh-body);
  color: var(--c-text-2);
}

.reorg-text b {
  color: var(--c-warning-ink);
}
</style>
