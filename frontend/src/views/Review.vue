<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { api, friendlyMessage } from '../api/client'
import QuizRunner from '../components/QuizRunner.vue'
import BulkTray from '../components/list/BulkTray.vue'
import { useImmersive } from '../composables/useImmersive'
import { useToast } from '../composables/useToast'
import { useUi } from '../composables/useUi'
import AnimatedTabs from '../ui/AnimatedTabs.vue'
import Checkbox from '../ui/Checkbox.vue'
import Icon from '../ui/Icon.vue'
import PageHeader from '../ui/PageHeader.vue'
import Skeleton from '../ui/Loading.vue'
import { shortTime } from '../utils/format'
import { TYPE_LABELS, answerText } from '../utils/quiz'

/**
 * 复习队列页（T4.7）：到期就回来找你。
 *
 * - 「今日待复习」= `due_at <= 现在`，由后端在 Python 侧比较（UTC 存储，数据契约 §3）
 * - 交卷时 `/api/quiz/submit` 已经顺手推进了间隔，本页**不再重复上报**
 *   （重复上报会把间隔推两格；`/api/review/{id}/result` 只在人工裁定待判题时用）
 * - 「错题本」是**最近一次作答明确答错**的题：复习答对后自动消失
 *
 * 空队列不是错误：答错的题 due 是明天，今天打开就该是空的（验收场景 B 第一段）。
 */
const toast = useToast()
const router = useRouter()
const { openItemAt } = useUi()

const tab = ref('due')             // due | wrong | pending
const loading = ref(true)
const error = ref('')
const items = ref([])
const total = ref(0)
const tracked = ref(0)
const wrongTotal = ref(0)
// 待人工判断（H5）：批改失败的简答既不进队列也不进错题本，只能从这里找
const pending = ref(0)
const pendingItems = ref([])
const pendingLoading = ref(false)
const pendingError = ref('')
const judging = ref({})            // questionId → 正在上报
const judgeError = ref({})         // questionId → 失败原因（就地显示，不弹 toast）
// 批量裁定的勾选（错题本 / 待人工判断）：只存 question_id，换页签清空
const picked = ref([])
const bulkBusy = ref(false)

const wrongLoading = ref(false)
const wrongError = ref('')
const wrongItems = ref([])

const practicing = ref(false)
const runKey = ref(0)
const runProgress = ref({ index: 0, total: 0, answered: 0, phase: 'answering' })
// 手机档：专注答题时收起底部导航（画板 06），只留 20px 拉手唤回
const { setImmersive } = useImmersive()

function onRunProgress(info) {
  runProgress.value = info
}

/** 左路：退出本轮（退出按钮 / Esc / 手机顶栏「退出」都走这里） */
function exitFocus() {
  if (runProgress.value.phase === 'submitting') return
  practicing.value = false
  runQuestions.value = []
  runProgress.value = { index: 0, total: 0, answered: 0, phase: 'answering' }
  if (runSource.value === 'wrong') {
    wrongItems.value = []
    loadWrong()
  } else {
    loadDue()
  }
}

watch(
  practicing,
  (on) => {
    setImmersive(on)
    if (typeof document !== 'undefined') {
      document.body.classList.toggle('in-mobile-focus', Boolean(on))
    }
  },
  { immediate: true }
)
onBeforeUnmount(() => {
  setImmersive(false)
  if (typeof document !== 'undefined') document.body.classList.remove('in-mobile-focus')
})
/**
 * 这一批题的**快照**（4-1 / 4-2）。
 *
 * 交卷会把到期题推到明天，若此刻 `loadDue()` 换掉 `items`，作答器的 props 就跟着变：
 * 到期题全在这批时 `questions` 归零 → 结果页被 `v-if` 整块卸载；
 * 队列里还有剩时题干全空（结果页按 id 在新 props 里找不到题）。所以这批题单独存一份，
 * 回列表时才清掉。
 */
const runQuestions = ref([])
const runSource = ref('due')        // due | wrong：决定交卷后回哪张列表
const restartLabel = computed(() => (runSource.value === 'wrong' ? '回到错题本' : '回到复习列表'))
/** 还没到期的题数：`tracked` 是全库排期数，减掉今天到期的就是它们（4-5 的第二个数） */
const notYet = computed(() => Math.max(0, tracked.value - total.value))

/** QuizRunner 按 `id` 索引题目，复习项的主键叫 question_id，进来时统一一下 */
function asRunnerItems(list) {
  return list.map((item) => ({ ...item, id: item.question_id }))
}

/** 头部数字统一从一次 `/review/due` 里取，避免两处各算一套（4-5） */
function applyCounts(data) {
  total.value = data.total || 0
  tracked.value = data.tracked || 0
  wrongTotal.value = data.wrong || 0
  pending.value = data.pending || 0
}

async function loadDue() {
  loading.value = true
  error.value = ''
  try {
    const data = await api.dueReviews({ limit: 20 })
    items.value = data.items || []
    applyCounts(data)
  } catch (err) {
    error.value = friendlyMessage(err)
    items.value = []
  } finally {
    loading.value = false
  }
}

async function loadPending() {
  pendingLoading.value = true
  pendingError.value = ''
  try {
    const data = await api.pendingReviews({ limit: 50 })
    pendingItems.value = data.items || []
    pending.value = data.total ?? pendingItems.value.length
  } catch (err) {
    pendingError.value = friendlyMessage(err)
    pendingItems.value = []
  } finally {
    pendingLoading.value = false
  }
}

/**
 * 人工裁定一道「待判」题（H5）。
 *
 * 上报完立刻从列表里移除，并让头部计数跟着减：这道题已经从「不知道」变成明确的
 * 对/错，再留在待判列表里只会让人以为没生效。答错进明天的队列；答对则往后推
 * （2026-11-17 起首次答对也排期——2 天后回来，不再是「不进队列」）。
 */
async function judge(item, correct) {
  const id = item.question_id
  if (judging.value[id]) return
  judging.value = { ...judging.value, [id]: true }
  judgeError.value = { ...judgeError.value, [id]: '' }
  try {
    await api.reportReview(id, { correct })
    pendingItems.value = pendingItems.value.filter((row) => row.question_id !== id)
    pending.value = Math.max(0, pending.value - 1)
    toast.ok(correct ? '已记为答对，下次复习往后推' : '已记为答错，明天回到复习队列')
  } catch (err) {
    judgeError.value = { ...judgeError.value, [id]: friendlyMessage(err) }
  } finally {
    const next = { ...judging.value }
    delete next[id]
    judging.value = next
  }
}

/**
 * 「看原文」：行上只有标题，想核对内容时不该让用户自己去知识库搜一遍标题（M4）。
 *
 * 走的是全站同一条通道（`openItemAt` + 回知识库），所以焦点高亮、页签归位
 * 都与从检索结果跳过去时一致。
 */
function openSource(item) {
  if (!item?.source_item_id) return
  openItemAt(item.source_item_id)
  router.push('/')
}

/** 队列空了想养题：给一句话一个落点，而不是让用户自己找「练习」在哪 */
function goPractice() {
  router.push('/practice')
}

async function loadWrong() {
  wrongLoading.value = true
  wrongError.value = ''
  try {
    const data = await api.wrongQuestions({ limit: 50, offset: 0 })
    wrongItems.value = data.items || []
  } catch (err) {
    wrongError.value = friendlyMessage(err)
    wrongItems.value = []
  } finally {
    wrongLoading.value = false
  }
}

/**
 * 页签走 `ui/AnimatedTabs`，与检索页、详情页同一套滑动指示器。
 * 「待人工判断」只在真有题时出现：不给一个永远空着的页签。
 */
const TABS = computed(() => {
  const list = [
    { id: 'due', label: '今日待复习' },
    { id: 'wrong', label: '错题本' },
  ]
  if (pending.value) list.push({ id: 'pending', label: '待人工判断', count: pending.value })
  return list
})

// v-model 直接改 tab，所以「切到哪一页才拉数据」放 watch，不放点击回调
watch(tab, (key) => {
  // 勾选是「这一页里」的，换页就作废 —— 否则会把上一页看不见的题一起判掉
  picked.value = []
  if (key === 'wrong' && !wrongItems.value.length) loadWrong()
  if (key === 'pending') loadPending()
})

/**
 * 批量裁定（2026-12-11）：错题本与待人工判断两个页签里勾几条一起判。
 *
 * 逐条调用那一版也能用，但一屏 30 道错题就是 30 个请求、30 次 toast；
 * 后端那条批量接口是同一套写库逻辑，一次事务序列。
 * 「算我答对」= 移出错题本 / 判过的题按答对排期（2026-11-17 起首次答对也排 2 天后）。
 */
async function bulkJudge(correct) {
  if (!picked.value.length || bulkBusy.value) return
  bulkBusy.value = true
  try {
    const res = await api.reportReviewBulk({ question_ids: [...picked.value], correct })
    const done = new Set(res.updated || [])
    if (tab.value === 'wrong') {
      wrongItems.value = wrongItems.value.filter((row) => !done.has(row.question_id))
      wrongTotal.value = Math.max(0, wrongTotal.value - done.size)
    } else {
      pendingItems.value = pendingItems.value.filter((row) => !done.has(row.question_id))
      pending.value = Math.max(0, pending.value - done.size)
    }
    picked.value = []
    toast.ok(correct
      ? `已把 ${done.size} 道题记为答对，下次复习往后推`
      : `已把 ${done.size} 道题记为答错，明天回到复习队列`)
    // 题可能已被删掉：不编「全部成功」，也不整批回滚
    if (res.missing?.length) toast.info(`有 ${res.missing.length} 道题已经不在了，没算进这一批`)
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    bulkBusy.value = false
  }
}

function togglePick(questionId) {
  picked.value = picked.value.includes(questionId)
    ? picked.value.filter((id) => id !== questionId)
    : [...picked.value, questionId]
}

function startPractice() {
  if (!items.value.length) return
  runQuestions.value = asRunnerItems(items.value)
  runSource.value = 'due'
  practicing.value = true
  runKey.value += 1
}

/**
 * 错题本「练这些错题」（4-4）：直接把这批错题喂给作答器。
 *
 * 原来这里的「去练习」跳到练习页，由模型**另出一组新题** —— 那 6 道错题一道都不出现，
 * 用户做完以为练过了。这条通道不调 `generate`，交卷照样落作答记录、推进排期。
 */
function startWrongPractice() {
  if (!wrongItems.value.length) return
  runQuestions.value = asRunnerItems(wrongItems.value)
  runSource.value = 'wrong'
  practicing.value = true
  runKey.value += 1
}

async function onFinished(result) {
  toast.ok(`本轮复习完成：${result.correct_count}/${result.total}`)
  // 交卷已经把间隔推进了；错题本可能变短，下次切过去再拉
  wrongItems.value = []
  // **只更新头部数字，不动这一批题**：一 reload 队列，作答器的 props 就变了，
  // 到期题全在这批时结果页会被整块卸载（4-1），有剩余时每行题干会变空（4-2）
  try {
    const data = await api.dueReviews({ limit: 20 })
    applyCounts(data)
  } catch {
    // 数字没刷上不影响结果页；回列表时还会再拉一次
  }
}

function onRestart() {
  practicing.value = false
  runQuestions.value = []
  if (runSource.value === 'wrong') {
    wrongItems.value = []
    loadWrong()
    return
  }
  loadDue()
}

onMounted(loadDue)
</script>

<template>
  <div class="review" :class="{ 'is-focus': practicing && runQuestions.length }">
    <!-- ══ 复习专注舞台（v0.7 画板 05 / 06）：一题一屏，卡 680 + 侧栏 360 ══ -->
    <template v-if="practicing && runQuestions.length">
      <header class="focus-top">
        <span v-if="runProgress.phase === 'result'" class="focus-done">本轮完成</span>
        <template v-else>
          <button class="focus-exit-m" type="button" aria-label="退出本轮" @click="exitFocus">
            <Icon name="arrow-left" :size="16" />
            <span>退出</span>
          </button>
          <span class="focus-crumb">复习 <span aria-hidden="true">/</span> 今日待复习</span>
          <span class="focus-count-m">{{ runProgress.index + 1 }} / {{ runProgress.total }}</span>
          <button class="btn btn-sm focus-exit" type="button" @click="exitFocus">退出本轮</button>
        </template>
      </header>

      <div v-if="runProgress.phase !== 'result'" class="focus-progress">
        <span class="focus-step">第 {{ runProgress.index + 1 }} 题 <span aria-hidden="true">/</span> 共 {{ runProgress.total }} 题</span>
        <span class="focus-bar" aria-hidden="true">
          <i :style="{ width: `${runProgress.total ? Math.round((runProgress.index / runProgress.total) * 100) : 0}%` }" />
        </span>
        <span class="focus-left">
          还剩 {{ Math.max(0, runProgress.total - runProgress.index - 1) }} 题 · 约 {{ Math.max(1, Math.round(Math.max(0, runProgress.total - runProgress.index - 1) * 0.6)) }} 分钟
        </span>
      </div>

      <div class="focus-grid" :class="{ 'is-result': runProgress.phase === 'result' }">
        <section class="focus-card" aria-label="答题">
          <QuizRunner
            :key="runKey"
            :questions="runQuestions"
            :restart-label="restartLabel"
            focus
            @progress="onRunProgress"
            @exit="exitFocus"
            @finished="onFinished"
            @restart="onRestart"
          />
        </section>

        <aside v-if="runProgress.phase !== 'result'" class="focus-side" aria-label="本轮节奏与键盘提示">
          <section class="side-card">
            <h2 class="side-title">本轮节奏</h2>
            <ol class="rhythm" aria-label="每题状态">
              <li
                v-for="(q, i) in runQuestions"
                :key="q.id"
                class="rhythm-dot"
                :class="{ done: i < runProgress.answered, current: i === runProgress.index }"
                :aria-current="i === runProgress.index ? 'step' : undefined"
              >{{ i + 1 }}</li>
            </ol>
            <div class="rhythm-meta">
              <span>已答 <b>{{ runProgress.answered }}</b></span>
              <span>当前第 <b>{{ runProgress.index + 1 }}</b> 题</span>
              <span>待答 <b>{{ runProgress.total - runProgress.answered }}</b></span>
            </div>
            <div class="side-rule" />
            <p class="side-sub">这道题之后</p>
            <div class="sched-chips">
              <span class="sched-chip wrong">答错</span>
              <span class="sched-chip">2 天</span>
              <span class="sched-chip">4 天</span>
              <span class="sched-chip">7 天</span>
              <span class="sched-chip">15 天</span>
            </div>
            <p class="side-note">按本次作答重新排期；答错不会清空之前的记录。</p>
          </section>

          <section class="side-card side-keys">
            <h2 class="side-title">键盘</h2>
            <dl class="keys">
              <div><dt><kbd>1 – 4</kbd></dt><dd>选择选项</dd></div>
              <div><dt><kbd>Enter</kbd></dt><dd>提交答案</dd></div>
              <div><dt><kbd>Esc</kbd></dt><dd>退出本轮</dd></div>
            </dl>
          </section>
        </aside>
      </div>
    </template>

    <!-- ══ 复习队列（非作答态）══ -->
    <template v-else>
    <PageHeader title="复习" sub="答错的明天回来，答对的往后推" icon="review">
      <div class="stats">
        <!-- 一个数只有一个名字（4-5）：今日待复习 / 还没到期 / 错题 / 待人工判断 -->
        <span class="stat" :class="{ hot: total > 0 }">
          <b>{{ total }}</b> 今日待复习
        </span>
        <span class="stat"><b>{{ notYet }}</b> 还没到期</span>
        <span class="stat"><b>{{ wrongTotal }}</b> 错题</span>
        <span v-if="pending" class="stat"><b>{{ pending }}</b> 待人工判断</span>
      </div>
    </PageHeader>

    <AnimatedTabs v-model="tab" :tabs="TABS" class="review-tabs" />

    <!-- 复习模式：吃 `runQuestions` 快照，交卷后队列变化不影响这一屏 -->
    <section v-if="practicing && runQuestions.length" class="panel">
      <QuizRunner
        :key="runKey"
        :questions="runQuestions"
        :restart-label="restartLabel"
        @finished="onFinished"
        @restart="onRestart"
      />
    </section>

    <!-- 待复习列表 -->
    <section v-else-if="tab === 'due'" class="panel" :class="{ 'is-empty': !items.length && !loading && !error }">
      <!-- 空态时整条 bar 不出现：否则顶部留下一个禁用的「开始复习」和一段空白，
           与下面居中空态里的「去练习」重复 -->
      <div v-if="items.length" class="panel-bar">
        <span class="panel-note">一次最多 20 题</span>
        <button class="btn btn-primary btn-sm" type="button" @click="startPractice">
          开始复习（{{ items.length }}）
        </button>
      </div>

      <!-- 骨架直接长在 .rows 里：.row 本来就是 5 列网格（标签 / 题干 / 出处 / 间隔 / 时间），
           灰条按同样的列摆，题目到达时只有文字替换掉灰条，没有一行挪位 -->
      <ul v-if="loading" class="rows" role="status" aria-label="正在加载待复习的题">
        <li v-for="i in 8" :key="i" class="row sk-row">
          <Skeleton variant="text" width="28px" height="10px" :index="i" />
          <Skeleton variant="text" :width="`${52 + (i % 4) * 10}%`" :index="i" />
          <Skeleton variant="text" width="92px" height="10px" :index="i" />
          <Skeleton variant="text" width="86px" height="10px" :index="i" />
          <Skeleton variant="text" width="48px" height="10px" :index="i" />
        </li>
      </ul>
      <p v-else-if="error" class="panel-note pad error">{{ error }}</p>
      <div v-else-if="!items.length" class="state">
        <Icon name="review" :size="28" class="state-icon" />
        <p class="state-title">今天没有待复习的题</p>
        <p>去练习做几道，答过的题会按间隔回到这里。</p>
        <!-- 队列空但错题本有货时，直接给出口：否则用户得自己摸到上面那个页签 -->
        <div class="state-btns">
          <button class="btn btn-sm" type="button" @click="goPractice">去练习</button>
          <button
            v-if="wrongTotal"
            class="btn btn-sm btn-ghost"
            type="button"
            @click="tab = 'wrong'"
          >看错题（{{ wrongTotal }}）</button>
        </div>
      </div>
      <ul v-else class="rows rows-due">
        <li v-for="item in items" :key="item.question_id" class="row">
          <span class="row-tag">{{ TYPE_LABELS[item.type] || item.type }}</span>
          <span class="row-main">{{ item.question }}</span>
          <button
            class="row-sub row-link"
            type="button"
            title="回知识库看这道题出自哪份内容"
            @click="openSource(item)"
          >{{ item.source_title || '未命名内容' }}</button>
          <span class="row-meta">
            间隔 {{ item.interval_days }} 天
            <template v-if="item.lapses"> · 忘过 {{ item.lapses }} 次</template>
          </span>
          <span class="row-time">{{ shortTime(item.due_local || item.due_at) }}</span>
        </li>
      </ul>
    </section>

    <!-- 错题本 -->
    <section
      v-else-if="tab === 'wrong'"
      class="panel"
      :class="{ 'is-empty': !wrongItems.length && !wrongLoading && !wrongError }"
    >
      <div class="panel-bar">
        <span class="panel-note">只算最近一次答错的题</span>
        <!-- 错题本的作用是「再练一遍」，所以有数据时也要给出口：此前只有空态才有「去练习」，
             翻着一屏错题却没有下一步，用户只能自己回导航找。
             两个出口要能分清：左边练**这些**错题（4-4），右边按内容重新出题。 -->
        <span class="panel-actions">
          <button
            v-if="wrongItems.length"
            class="btn btn-sm btn-primary"
            type="button"
            @click="startWrongPractice"
          >练这些错题（{{ wrongItems.length }}）</button>
          <button class="btn btn-sm" type="button" title="按选中的内容重新出一组题" @click="goPractice">
            去练习出新题
          </button>
          <button class="btn btn-sm" type="button" @click="loadWrong">刷新</button>
        </span>
      </div>
      <!-- 勾选后出现的一行：错题本只需要「算我答对」（移出），不提供「算我答错」——
           本来就是错的题再判一次错没有意义 -->
      <BulkTray v-if="picked.length" :count="picked.length" unit="题" :busy="bulkBusy" @cancel="picked = []">
        <template #default="{ busy }">
          <button class="btn btn-sm" type="button" :disabled="busy" @click="bulkJudge(true)">
            {{ busy ? '正在记…' : '算我答对' }}
          </button>
        </template>
      </BulkTray>
      <ul v-if="wrongLoading" class="rows" role="status" aria-label="正在加载错题">
        <li v-for="i in 8" :key="i" class="row sk-row">
          <Skeleton variant="text" width="28px" height="10px" :index="i" />
          <Skeleton variant="text" :width="`${52 + (i % 4) * 10}%`" :index="i" />
          <Skeleton variant="text" width="92px" height="10px" :index="i" />
          <Skeleton variant="text" width="86px" height="10px" :index="i" />
          <Skeleton variant="text" width="48px" height="10px" :index="i" />
        </li>
      </ul>
      <p v-else-if="wrongError" class="panel-note pad error">{{ wrongError }}</p>
      <div v-else-if="!wrongItems.length" class="state">
        <Icon name="review" :size="28" class="state-icon" />
        <p class="state-title">错题本是空的</p>
        <p>没有「最近一次答错」的题，或者都已经复习对了。</p>
        <button class="btn btn-sm state-actions" type="button" @click="goPractice">去练习</button>
      </div>
      <ul v-else class="rows">
        <li
          v-for="item in wrongItems"
          :key="item.question_id"
          class="row has-pick"
          :class="{ 'is-picked': picked.includes(item.question_id) }"
        >
          <Checkbox
            class="row-pick"
            input-class="pick"
            :label="`选择「${item.question}」`"
            :model-value="picked.includes(item.question_id)"
            @update:model-value="togglePick(item.question_id)"
          />
          <span class="row-tag">{{ TYPE_LABELS[item.type] || item.type }}</span>
          <span class="row-main">{{ item.question }}</span>
          <button
            class="row-sub row-link"
            type="button"
            title="回知识库看这道题出自哪份内容"
            @click="openSource(item)"
          >{{ item.source_title || '未命名内容' }}</button>
          <span class="row-meta">
            错 {{ item.wrong_count }} 次
            <template v-if="item.due_at"> · 下次 {{ shortTime(item.due_at) }}</template>
            <template v-else> · 未排期</template>
          </span>
          <span class="row-time">{{ shortTime(item.last_wrong_at) }}</span>
        </li>
      </ul>
    </section>

    <!-- 待人工判断（H5）：批改失败的简答，只有这里能裁定 -->
    <section v-else class="panel" :class="{ 'is-empty': !pendingItems.length && !pendingLoading && !pendingError }">
      <div class="panel-bar">
        <span class="panel-note">
          模型没判出来的简答。你看过之后算它对或错，判完就按正常规则排下一次复习。
        </span>
        <button class="btn btn-sm" type="button" @click="loadPending">刷新</button>
      </div>

      <!-- 同一批里对错混着也能用：判完就按正常规则排下一次复习，页面会各走各的 -->
      <BulkTray v-if="picked.length" :count="picked.length" unit="题" :busy="bulkBusy" @cancel="picked = []">
        <template #default="{ busy }">
          <button class="btn btn-sm" type="button" :disabled="busy" @click="bulkJudge(true)">
            {{ busy ? '正在记…' : '算我答对' }}
          </button>
          <button class="btn btn-sm" type="button" :disabled="busy" @click="bulkJudge(false)">
            算我答错
          </button>
        </template>
      </BulkTray>

      <ul v-if="pendingLoading" class="rows" role="status" aria-label="正在加载待人工判断的题">
        <li v-for="i in 5" :key="i" class="row sk-row">
          <Skeleton variant="text" width="28px" height="10px" :index="i" />
          <Skeleton variant="text" :width="`${52 + (i % 4) * 10}%`" :index="i" />
          <Skeleton variant="text" width="92px" height="10px" :index="i" />
          <Skeleton variant="text" width="86px" height="10px" :index="i" />
          <Skeleton variant="text" width="48px" height="10px" :index="i" />
        </li>
      </ul>
      <p v-else-if="pendingError" class="panel-note pad error">{{ pendingError }}</p>
      <div v-else-if="!pendingItems.length" class="state">
        <Icon name="alert" :size="28" class="state-icon" />
        <p class="state-title">没有待人工判断的题</p>
        <p>模型没判出来的简答会先留在这里，等你定对错。</p>
      </div>
      <ul v-else class="rows">
        <li
          v-for="item in pendingItems"
          :key="item.question_id"
          class="row row-pending has-pick"
          :class="{ 'is-picked': picked.includes(item.question_id) }"
        >
          <Checkbox
            class="row-pick"
            input-class="pick"
            :label="`选择「${item.question}」`"
            :model-value="picked.includes(item.question_id)"
            @update:model-value="togglePick(item.question_id)"
          />
          <span class="row-tag">{{ TYPE_LABELS[item.type] || item.type }}</span>
          <span class="row-main">{{ item.question }}</span>
          <button
            class="row-sub row-link"
            type="button"
            title="回知识库看这道题出自哪份内容"
            @click="openSource(item)"
          >{{ item.source_title || '未命名内容' }}</button>
          <span class="row-meta">{{ shortTime(item.last_pending_at) }} 判不出来</span>
          <span class="row-actions">
            <button
              class="btn btn-sm"
              type="button"
              :disabled="Boolean(judging[item.question_id])"
              @click="judge(item, true)"
            >算我对</button>
            <button
              class="btn btn-sm"
              type="button"
              :disabled="Boolean(judging[item.question_id])"
              @click="judge(item, false)"
            >算我错</button>
          </span>
          <span v-if="judgeError[item.question_id]" class="row-error">{{ judgeError[item.question_id] }}</span>
          <!-- 判「算我对 / 算我错」时得看见自己写了什么：只看题干和出处，用户只能靠回忆裁决。
               正确答案一直跟着接口回来（`answer`），此前只是没渲染；`user_answer` 由 M12 补进
               `_PENDING_SQL`。措辞与作答结果页统一（你的答案 / 正确答案）。 -->
          <span class="row-answer">
            <span class="ans"><b>你的答案</b>{{ answerText(item, item.user_answer) }}</span>
            <span class="ans">
              <b>正确答案</b>{{ item.answer ? answerText(item, item.answer) : '这题没存答案' }}
            </span>
          </span>
        </li>
      </ul>
    </section>
    </template>
  </div>
</template>

<style scoped>
.review {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: var(--space-4) var(--space-6);
  background: var(--c-bg-0);
}

.stats {
  display: flex;
  gap: var(--space-3);
  flex: none;
}

.stat {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.stat b {
  font-size: var(--fs-lg);
  color: var(--c-text-1);
  font-variant-numeric: tabular-nums;
  margin-right: var(--space-1);
}

.stat.hot b {
  color: var(--c-primary-ink);
}

/* 页签栏与面板之间留一格；AnimatedTabs 自带下边线，不再画一条 */
.review :deep(.review-tabs) {
  margin-top: var(--space-4);
}

/* 空态不要那张撑满的白纸：面板高度由 flex 撑满，画上边框与底色就变成
   「一整页空白中间两行字」。去掉之后空态直接站在页面背景上，同样的高度看着不空。 */
.panel.is-empty {
  border-color: transparent;
  background: transparent;
}

/* 空态在面板里垂直居中：原来顶对齐，下面空出几百像素 */
.panel > .state {
  flex: 1;
  justify-content: center;
}

.state-btns {
  display: flex;
  gap: var(--space-2);
  margin-top: var(--space-3);
}

.panel {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  margin-top: var(--space-2);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-bg-1);
  overflow: hidden;
}

.panel-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-4);
  border-bottom: 1px solid var(--c-border);
}

.panel-note {
  margin: 0;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

/* 面板条右侧两个按钮要成组：`space-between` 会把它们各自撑到中间和右边 */
.panel-actions {
  display: flex;
  gap: var(--space-2);
  margin-left: auto;
}

.panel-note.pad {
  padding: var(--space-4);
}

.panel-note.error {
  color: var(--c-danger-ink);
}

.rows {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  margin: 0;
  padding: var(--space-2);
  list-style: none;
}

.row {
  display: grid;
  grid-template-columns: 44px minmax(0, 1fr) 150px 175px 84px;
  align-items: baseline;
  gap: var(--space-2);
  padding: var(--space-2);
  border-radius: var(--radius-sm);
  font-size: var(--fs-sm);
}

.row:hover {
  background: var(--c-bg-2);
}

/* 骨架行不跟着鼠标高亮、也不按 baseline 对齐（灰条没有文字基线，会各自贴底） */
.row.sk-row {
  align-items: center;
}

.row.sk-row:hover {
  background: none;
}

.row-tag {
  font-size: var(--fs-xs);
  color: var(--c-primary-ink);
}

.row-main {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--c-text-1);
}

.row-sub,
.row-meta,
.row-time {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.row-time {
  text-align: right;
}

/* 出处做成按钮：颜色与普通副文本一致，hover 才显出可点，避免整行看起来像一堆链接 */
.row-link {
  padding: 0;
  border: 0;
  background: transparent;
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.row-link:hover,
.row-link:focus-visible {
  color: var(--c-primary-ink);
  text-decoration: underline;
}

/* 待判行多一列按钮：多出来的宽度从题干列挤，别让按钮把标题顶成两行 */
.row-pending {
  grid-template-columns: 44px minmax(0, 1fr) 150px 130px auto;
  align-items: center;
}

/* ── 勾选列（2026-12-11）──
   只有「错题本 / 待人工判断」两个页签加这一列：待复习页签的动作是「去作答」，
   不是「判对错」，给它勾选会让人以为能批量跳过今天的队列。 */
.row.has-pick {
  grid-template-columns: 18px 44px minmax(0, 1fr) 150px 175px 84px;
}

.row-pending.has-pick {
  grid-template-columns: 18px 44px minmax(0, 1fr) 150px 130px auto;
}

.row-pick {
  justify-self: center;
  align-self: center;
}

.row.is-picked {
  background: var(--c-primary-soft);
}

.row-actions {
  display: flex;
  gap: var(--space-1);
  justify-self: end;
}

.row-error {
  grid-column: 2 / -1;
  font-size: var(--fs-xs);
  color: var(--c-danger-ink);
}

/* 待判行的「你的答案 / 正确答案」：单独占一行，左缘与题干列对齐。
   简答可能是好几行，允许换行；别用 nowrap，否则第二次裁定时只看得见前半句。 */
.row-answer {
  grid-column: 1 / -1;
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1) var(--space-4);
  padding-left: calc(44px + var(--space-2));
  font-size: var(--fs-xs);
  line-height: 1.5;
  color: var(--c-text-2);
}

.row-answer b {
  margin-right: var(--space-1);
  font-weight: 500;
  color: var(--c-text-3);
}

/* ── 手机档 ──
   桌面这一行是五列网格（标签 44 / 题干 / 出处 150 / 间隔 175 / 时间 84）。
   390 宽下五列加起来 460px，每列都被压到只剩几个字，题干全变成「…」。
   改成卡片：第一行标签与时间分居两端，题干独占一行（允许两行），
   出处与间隔各占一行。行与行之间用细线分开，不再靠 hover 高亮 —— 触屏没有 hover。 */
@media (max-width: 899px) {
  .review {
    padding: var(--space-3);
  }

  /* 顶栏已经写着「复习」：页头的大标题与说明收掉，把「今日待复习 / 还没到期 / 错题」
     那行数字留在原位当头行 —— 这一页的重点是「开始复习」与题目列表。 */
  .review :deep(.u-ph-main) {
    display: none;
  }

  /* 待复习列表的「间隔 7 天 · 忘过 1 次」是排期内部细节，每行都挂一遍只是噪音；
     错题本 / 待人工判断两页的元信息是有用的（错几次、判不出来），不藏。 */
  .rows-due .row-meta {
    display: none;
  }

  .stats {
    flex-wrap: wrap;
    gap: var(--space-1) var(--space-3);
  }

  .stat b {
    font-size: var(--fs-md);
  }

  .review :deep(.review-tabs) {
    margin-top: var(--space-2);
  }

  .panel-bar {
    flex-wrap: wrap;
    gap: var(--space-2);
    padding: var(--space-2) var(--space-3);
  }

  /* 三个按钮在 390 宽下排不进一行：整组换行到第二行，靠左对齐 */
  .panel-actions {
    width: 100%;
    margin-left: 0;
    flex-wrap: wrap;
  }

  .rows {
    padding: 0;
  }

  .row,
  .row-pending {
    grid-template-columns: auto minmax(0, 1fr);
    gap: 2px var(--space-2);
    padding: var(--space-3);
    border-radius: 0;
    border-bottom: 1px solid var(--c-border);
  }

  /* 带勾选的行：勾选框自己占第一列，标签与时间往后挪一格 ——
     不挪的话三样东西都落在 1/1，叠成一团（桌面是六列，各有各的格子） */
  .row.has-pick,
  .row-pending.has-pick {
    grid-template-columns: 18px auto minmax(0, 1fr);
  }

  .row.has-pick > .row-pick,
  .row-pending.has-pick > .row-pick {
    grid-column: 1;
    grid-row: 1;
    justify-self: start;
  }

  .row.has-pick > .row-tag,
  .row-pending.has-pick > .row-tag {
    grid-column: 2;
  }

  .row.has-pick > .row-time,
  .row-pending.has-pick > .row-time {
    grid-column: 3;
  }

  .row:last-child {
    border-bottom: 0;
  }

  /* 触屏没有 hover，去掉它反而少一次「点了没反应」的困惑 */
  .row:hover {
    background: none;
  }

  .row-tag {
    grid-column: 1;
    grid-row: 1;
  }

  .row-time {
    grid-column: 2;
    grid-row: 1;
    text-align: right;
  }

  /* 题干是这一行的主体：手机上允许折到两行，截断点交给 line-clamp */
  .row-main {
    grid-column: 1 / -1;
    grid-row: 2;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    white-space: normal;
    font-size: var(--fs-md);
    line-height: 1.5;
  }

  .row-sub {
    grid-column: 1 / -1;
    grid-row: 3;
  }

  .row-meta {
    grid-column: 1 / -1;
    grid-row: 4;
  }

  .row-actions {
    grid-column: 1 / -1;
    grid-row: 5;
    justify-self: start;
    margin-top: var(--space-1);
  }

  /* 「你的答案 / 正确答案」：桌面为了与题干列对齐缩进 52px，手机上题干已经顶格 */
  .row-answer {
    grid-column: 1 / -1;
    grid-row: 6;
    padding-left: 0;
    flex-direction: column;
    gap: 2px;
  }

  .row-error {
    grid-column: 1 / -1;
    grid-row: 7;
  }

  /* 骨架行只有灰条，没有要分栏的内容：只留「标签 + 题干」两根，
     多出来的三根在手机档会各自占一行，看起来像加载出了五行空行 */
  .sk-row > :nth-child(n + 3) {
    display: none;
  }
}

/* ══ 复习专注舞台（v0.7 画板 05）══
   非作答态保留原 PageHeader + 页签 + 列表；一旦开始作答整页切成舞台：
   顶部一行（面包屑 + 退出本轮）、进度条、680 卡片 + 360 侧栏（本轮节奏 / 键盘）。
   作答判定与交卷逻辑仍在 QuizRunner 里，这里只换外框与节奏。 */
.review.is-focus {
  padding: 18px 32px 24px;
  gap: 0;
}

.focus-top {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  min-height: 32px;
}

.focus-crumb {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.focus-crumb span {
  margin: 0 4px;
  color: var(--c-text-3);
}

.focus-exit-m {
  display: none;
}

.focus-count-m {
  display: none;
}

.focus-progress {
  flex: none;
  display: grid;
  grid-template-columns: auto minmax(0, 1fr) auto;
  align-items: center;
  gap: var(--space-3);
  margin: var(--space-3) 0 var(--space-4);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.focus-step {
  color: var(--c-text-2);
  font-variant-numeric: tabular-nums;
}

.focus-bar {
  height: 3px;
  border-radius: 999px;
  background: var(--c-bg-2);
  overflow: hidden;
}

.focus-bar i {
  display: block;
  height: 100%;
  border-radius: inherit;
  background: var(--c-primary);
  transition: width var(--dur-enter) var(--ease-out);
}

.focus-left {
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.focus-grid {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 680px) minmax(0, 360px);
  gap: var(--space-4);
  justify-content: center;
  align-items: start;
}

.focus-grid.is-result {
  grid-template-columns: minmax(0, 880px);
}

.focus-card {
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: 100%;
  max-height: 100%;
  padding: 24px 28px 18px;
  border: 1px solid var(--c-border);
  border-radius: 20px;
  background: var(--c-bg-1);
  overflow: hidden;
}

.focus-card :deep(.runner) {
  flex: 1 1 auto;
  min-height: 0;
}

/* 侧栏两张卡：本轮节奏 + 键盘 */
.focus-side {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  min-height: 0;
  max-height: 100%;
  overflow-y: auto;
}

.side-card {
  flex: none;
  padding: 18px 18px 16px;
  border: 1px solid var(--c-border);
  border-radius: 16px;
  background: var(--c-bg-1);
}

.side-title {
  margin: 0 0 var(--space-3);
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--c-text-1);
}

.rhythm {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0 0 var(--space-3);
  padding: 0;
  list-style: none;
}

.rhythm-dot {
  width: 28px;
  height: 28px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--c-border);
  border-radius: 8px;
  background: var(--c-bg-1);
  color: var(--c-text-3);
  font-family: var(--font-mono);
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}

.rhythm-dot.done {
  border-color: var(--c-primary);
  background: var(--c-primary);
  color: var(--c-on-primary);
}

.rhythm-dot.current {
  border-color: var(--c-primary);
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
  font-weight: 600;
}

.rhythm-meta {
  display: flex;
  justify-content: space-between;
  gap: var(--space-2);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.rhythm-meta b {
  color: var(--c-text-1);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.side-rule {
  height: 1px;
  margin: var(--space-3) 0;
  background: var(--c-border);
}

.side-sub {
  margin: 0 0 var(--space-2);
  font-size: var(--fs-xs);
  font-weight: 600;
  color: var(--c-text-2);
}

.sched-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.sched-chip {
  padding: 2px 8px;
  border-radius: 6px;
  background: var(--c-bg-2);
  color: var(--c-text-2);
  font-size: 11px;
  line-height: 18px;
}

.sched-chip.wrong {
  background: var(--c-warning-soft);
  color: var(--c-warning-ink);
}

.side-note {
  margin: var(--space-2) 0 0;
  font-size: var(--fs-xs);
  line-height: 1.6;
  color: var(--c-text-3);
}

.keys {
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.keys > div {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}

.keys dt {
  margin: 0;
}

.keys dd {
  margin: 0;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.keys kbd {
  display: inline-block;
  min-width: 44px;
  padding: 3px 8px;
  border: 1px solid var(--c-border);
  border-radius: 6px;
  background: var(--c-bg-2);
  color: var(--c-text-2);
  font-family: var(--font-mono);
  font-size: 11px;
  text-align: center;
}

/* 手机档（画板 06）：一题一屏、顶部只留「退出」+ 3/12、选项更大、提交吸底 */
@media (max-width: 899px) {
  .review.is-focus {
    padding: 10px var(--space-3) 0;
    height: 100%;
  }

  .focus-top {
    min-height: 40px;
  }

  .focus-crumb,
  .focus-exit {
    display: none;
  }

  .focus-exit-m {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    min-height: 44px;
    padding: 0 var(--space-2);
    border: 0;
    background: transparent;
    color: var(--c-text-2);
    font-family: var(--font-ui);
    font-size: var(--fs-sm);
    cursor: pointer;
  }

  .focus-count-m {
    display: inline-block;
    font-size: var(--fs-sm);
    color: var(--c-text-2);
    font-variant-numeric: tabular-nums;
  }

  .focus-progress {
    grid-template-columns: auto minmax(0, 1fr);
    margin: var(--space-2) 0 var(--space-3);
  }

  .focus-left {
    display: none;
  }

  .focus-grid {
    display: block;
    min-height: 0;
  }

  .focus-card {
    height: 100%;
    padding: 0;
    border: 0;
    border-radius: 0;
    background: transparent;
  }

  .focus-side {
    display: none;
  }
}

/* 结算态页头：题号、进度条与 ETA 都已结束，只留一句「本轮完成」 */
.focus-done {
  font-size: var(--fs-sm);
  font-weight: 600;
  color: var(--c-text-1);
}
</style>
