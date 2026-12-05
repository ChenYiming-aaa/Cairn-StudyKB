<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import { api, friendlyMessage } from '../api/client'
import { useToast } from '../composables/useToast'
import {
  answerText,
  difficultyLabel,
  judgeLocal,
  letterOf,
  typeLabel,
} from '../utils/quiz'

/**
 * 作答器（T4.5）：一题一屏 → 答完立刻知道对错与解析 → 全部答完一次性交卷 → 结果页。
 *
 * - **作答时不能回看已答题目**（M4 §6.6），只有结果页能全览
 * - 客观题用题目事件里带的 `answer` 本地即时判（`utils/quiz.judgeLocal`），
 *   交卷后以后端判分为准；简答本地不判，交卷后由 grader 批改
 * - `is_correct === null` 显示成「待人工判断」，**不许显示成答错**（M4 §1 约束 3）
 *
 * 父组件换题组时改 `:key`，本组件不监听 questions 变化（避免答题中途被打断）。
 */
const props = defineProps({
  questions: { type: Array, required: true },
  label: { type: String, default: '练习' },
  // 按卷练（T10.5）：题干上方显示原卷题号。材料出题的题没有 number，所以默认关
  numbered: { type: Boolean, default: false },
  // 出结果后那个按钮的落点说法由调用方给：练习页回配置再出一组、复习页回队列。
  // 原来两处都写「再来一组」，复习的人点下去不知道会重做同一批还是回列表。
  restartLabel: { type: String, default: '' },
  // 父组件已经替用户问过「是否继续」时置真：这里静默接上草稿，不再弹第二次
  autoResume: { type: Boolean, default: false },
})
const emit = defineEmits(['finished', 'restart'])

const toast = useToast()

const phase = ref('answering')        // answering | submitting | result
const idx = ref(0)
const picked = ref([])                // 单选用 [letter]；多选用 letters
const typed = ref('')                 // 简答
const revealed = ref(false)
const verdict = ref(null)             // 本题本地判定：true/false/null
const answers = ref([])               // [{question_id, user_answer, duration_ms}]
const result = ref(null)
const error = ref('')
let startedAt = Date.now()

const current = computed(() => props.questions[idx.value] || null)
const total = computed(() => props.questions.length)

/**
 * 中途离开的草稿（4-3）。
 *
 * 进度只在本组件里，切一下导航就全没了：已答的题连作答记录都没有（`quiz_attempt`
 * 只在交卷时写）。这里照 `NoteEditor` 那套存 `sessionStorage`，但**不自动续上** ——
 * 进来先问一句「是否继续上次答题」，避免用户以为这是一轮新的。
 * 键里带题组签名：换了题组（练习页重新出题）就与草稿无关，直接丢掉。
 */
const DRAFT_KEY = 'cairn.quiz.draft'
const resumed = ref(false)
let draftReady = false

const draftSign = computed(() => props.questions.map((q) => q.id).join(','))

function hasProgress() {
  return Boolean(answers.value.length || revealed.value || picked.value.length || typed.value.trim())
}

function readDraft() {
  try {
    const raw = sessionStorage.getItem(DRAFT_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

function clearDraft() {
  try {
    sessionStorage.removeItem(DRAFT_KEY)
  } catch {
    // 存储被禁只影响「下次还能不能接着答」，不该让作答报错
  }
}

function saveDraft() {
  if (!draftReady || phase.value !== 'answering') return
  // 一道都没答就别存：否则下次进来会为一份空草稿弹确认
  if (!hasProgress()) {
    clearDraft()
    return
  }
  try {
    sessionStorage.setItem(DRAFT_KEY, JSON.stringify({
      sign: draftSign.value,
      idx: idx.value,
      answers: answers.value,
      picked: picked.value,
      typed: typed.value,
      revealed: revealed.value,
      verdict: verdict.value,
    }))
  } catch {
    // 同上：草稿是补救措施，不能因为它失败把答题卡住
  }
}

function restore(draft) {
  idx.value = Math.min(Math.max(0, Number(draft.idx) || 0), Math.max(0, total.value - 1))
  answers.value = Array.isArray(draft.answers) ? draft.answers : []
  picked.value = Array.isArray(draft.picked) ? draft.picked : []
  typed.value = typeof draft.typed === 'string' ? draft.typed : ''
  revealed.value = Boolean(draft.revealed)
  verdict.value = draft.verdict ?? null
  startedAt = Date.now()
  resumed.value = true
}

/** 关窗/刷新时的兜底：浏览器只让说一句通用话，具体进度靠 sessionStorage 带回来 */
function onBeforeUnload(event) {
  if (phase.value !== 'answering' || !hasProgress()) return
  event.preventDefault()
  event.returnValue = ''
}

onMounted(() => {
  const draft = readDraft()
  if (draft && draft.sign === draftSign.value && (draft.answers || []).length) {
    if (props.autoResume) {
      // 上层已经问过了（练习页要先恢复题组才有东西可答），这里不再弹第二次
      restore(draft)
    } else {
      const at = Math.min(Math.max(0, Number(draft.idx) || 0), Math.max(0, total.value - 1))
      const resume = window.confirm(`发现您上次中途退出答题（第 ${at + 1} / ${total.value} 题），是否继续上次答题？`)
      if (resume) restore(draft)
      else clearDraft()
    }
  } else if (draft) {
    // 题组已经换了（或草稿是空的）：留着只会在下一次误弹
    clearDraft()
  }
  draftReady = true
  window.addEventListener('beforeunload', onBeforeUnload)
})

onBeforeUnmount(() => {
  saveDraft()
  window.removeEventListener('beforeunload', onBeforeUnload)
})

watch([idx, answers, picked, typed, revealed], saveDraft, { deep: true })

const isShort = computed(() => current.value?.type === 'short')
const canConfirm = computed(() => {
  if (!current.value) return false
  if (isShort.value) return typed.value.trim().length > 0
  return picked.value.length > 0
})
const isLast = computed(() => idx.value >= total.value - 1)

const drafts = computed(() => {
  const question = current.value
  if (!question) return null
  if (question.type === 'multiple') return picked.value
  if (question.type === 'boolean') return picked.value[0] === 'true'
  if (question.type === 'short') return typed.value.trim()
  return picked.value[0] || ''
})

const pendingManual = computed(
  () => (result.value?.items || []).filter((item) => item.is_correct === null).length
)

function choose(letter) {
  if (revealed.value) return
  if (current.value?.type === 'multiple') {
    const at = picked.value.indexOf(letter)
    if (at >= 0) picked.value.splice(at, 1)
    else picked.value.push(letter)
    picked.value.sort()
  } else {
    picked.value = [letter]
  }
}

function chooseBool(flag) {
  if (revealed.value) return
  picked.value = [flag ? 'true' : 'false']
}

function pickedLetters() {
  // 判断题用 'true'/'false' 占位，不能当成选项字母
  if (current.value?.type === 'boolean') return []
  return picked.value
}

function confirm() {
  if (!canConfirm.value || revealed.value) return
  const question = current.value
  const userAnswer = drafts.value
  answers.value.push({
    question_id: question.id,
    user_answer: userAnswer,
    duration_ms: Date.now() - startedAt,
  })
  verdict.value = judgeLocal(question, userAnswer)
  revealed.value = true
}

function next() {
  if (isLast.value) return submitAll()
  idx.value += 1
  picked.value = []
  typed.value = ''
  revealed.value = false
  verdict.value = null
  startedAt = Date.now()
}

async function submitAll() {
  phase.value = 'submitting'
  error.value = ''
  try {
    result.value = await api.quizSubmit({ answers: answers.value })
    // 已经交卷：这一轮不再有「未完成的进度」，草稿留着只会在下次误弹
    clearDraft()
    phase.value = 'result'
    emit('finished', result.value)
  } catch (err) {
    error.value = friendlyMessage(err)
    phase.value = 'answering'
  }
}

function restart() {
  idx.value = 0
  picked.value = []
  typed.value = ''
  revealed.value = false
  verdict.value = null
  answers.value = []
  result.value = null
  error.value = ''
  phase.value = 'answering'
  startedAt = Date.now()
  resumed.value = false
  clearDraft()
  emit('restart')
}

const questionOf = (questionId) =>
  props.questions.find((q) => q.id === questionId) || {}

/** 结果页要回显「我答了什么」：答案在本地 answers 里，后端响应只回判定 */
function lastAnswer(questionId) {
  const hit = answers.value.find((item) => item.question_id === questionId)
  return hit ? hit.user_answer : null
}

/**
 * 正确数按**当前**判定算，而不是照抄交卷时那个数字（H5）。
 * 人工把「待判」判成对/错之后，如果分数还停在「2 题待人工判断」那一版，
 * 页面上的 ✓ 和总分就会互相打脸；用户会以为裁定没生效。
 */
const correctCount = computed(
  () => (result.value?.items || []).filter((item) => item.is_correct === true).length
)

const accuracyText = computed(() => {
  const value = Number(result.value?.total || 0)
  if (!value) return '—'
  return `${Math.round((correctCount.value / value) * 100)}%`
})

/** 错题数：待人工判断的不算错（那是不确定，不是答错，M4 约束 3） */
const wrongCount = computed(
  () => (result.value?.items || []).filter((item) => item.is_correct === false).length
)

// 人工裁定（H5）：按 question_id 记「正在提交」与失败原因，逐行就地反馈
const judging = ref({})
const judgeError = ref({})
const judgeNote = ref({})

async function judge(item, correct) {
  const id = item.question_id
  if (item.is_correct !== null || judging.value[id]) return
  judging.value = { ...judging.value, [id]: true }
  judgeError.value = { ...judgeError.value, [id]: '' }
  try {
    await api.reportReview(id, { correct })
    // 就地改状态：按钮消失、徽标变 ✓/✗、上面的待判计数跟着减（computed 自动）
    item.is_correct = correct
    judgeNote.value = {
      ...judgeNote.value,
      // 2026-11-17 起答对也会排期（首次答对 2 天后回来），不再有「这题不用复习」
      [id]: correct ? '已记为答对，下次复习往后推' : '已记为答错，明天回到复习队列',
    }
    toast.ok(judgeNote.value[id])
  } catch (err) {
    judgeError.value = { ...judgeError.value, [id]: friendlyMessage(err) }
  } finally {
    const next = { ...judging.value }
    delete next[id]
    judging.value = next
  }
}
</script>

<template>
  <div class="runner">
    <!-- 作答 -->
    <template v-if="phase === 'answering' && current">
      <div class="q-head">
        <span class="q-step">第 {{ idx + 1 }} / {{ total }} 题</span>
        <span v-if="resumed" class="q-tag ghost">接着上次</span>
        <span v-if="numbered && current.number" class="q-tag ghost">原卷 {{ current.number }} 题</span>
        <span class="q-tag">{{ typeLabel(current.type) }}</span>
        <span v-if="difficultyLabel(current.difficulty)" class="q-tag ghost">
          {{ difficultyLabel(current.difficulty) }}
        </span>
        <span v-if="current.source_title" class="q-src">{{ current.source_title }}</span>
      </div>

      <p class="q-text">{{ current.question }}</p>

      <div v-if="current.type === 'short'" class="q-body">
        <textarea
          v-model="typed"
          class="textarea"
          rows="6"
          :disabled="revealed"
          placeholder="凭记忆写下来，不用照抄原文。交卷后由模型指出漏掉的要点"
        />
      </div>

      <div v-else-if="current.type === 'boolean'" class="q-body opts">
        <button
          v-for="flag in [true, false]"
          :key="String(flag)"
          class="opt"
          type="button"
          :class="{ on: picked[0] === String(flag), right: revealed && verdict === flag,
                   wrong: revealed && picked[0] === String(flag) && verdict !== flag }"
          :disabled="revealed"
          @click="chooseBool(flag)"
        >
          <span class="opt-key">{{ flag ? '√' : '×' }}</span>
          <span class="opt-text">{{ flag ? '正确' : '错误' }}</span>
        </button>
      </div>

      <div v-else class="q-body opts">
        <button
          v-for="(option, index) in current.options"
          :key="index"
          class="opt"
          type="button"
          :class="{
            on: pickedLetters().includes(letterOf(index)),
            right: revealed && (current.answer || []).includes(letterOf(index)),
            wrong: revealed && pickedLetters().includes(letterOf(index))
              && !(current.answer || '').includes(letterOf(index)),
          }"
          :disabled="revealed"
          @click="choose(letterOf(index))"
        >
          <span class="opt-key">{{ letterOf(index) }}</span>
          <span class="opt-text">{{ option }}</span>
        </button>
        <p v-if="current.type === 'multiple'" class="opt-hint">多选题：选出所有正确项再确认</p>
      </div>

      <div v-if="revealed" class="verdict" :class="verdict === true ? 'ok' : verdict === false ? 'bad' : 'hold'">
        <strong v-if="verdict === true">答对了</strong>
        <strong v-else-if="verdict === false">
          答错了<template v-if="!isShort">，正确答案 {{ answerText(current, current.answer) }}</template>
        </strong>
        <strong v-else>已记录，交卷后由模型批改</strong>
        <p v-if="current.explanation" class="verdict-exp">{{ current.explanation }}</p>
      </div>

      <p v-if="error" class="runner-error">{{ error }}</p>

      <div class="q-actions">
        <button v-if="!revealed" class="btn btn-primary" type="button" :disabled="!canConfirm" @click="confirm">
          答完了
        </button>
        <button v-else class="btn btn-primary" type="button" @click="next">
          {{ isLast ? '交卷并看结果' : '下一题' }}
        </button>
        <span v-if="!revealed && !canConfirm" class="q-hint">
          {{ isShort ? '先写点什么再答' : '先选一个再答' }}
        </span>
      </div>
    </template>

    <!-- 交卷中 -->
    <div v-else-if="phase === 'submitting'" class="state">
      <p class="state-title">正在判分…</p>
      <p>客观题很快。有简答题时要等模型批改，最多一分钟。</p>
    </div>

    <!-- 结果 -->
    <div v-else-if="phase === 'result' && result" class="result">
      <div class="score">
        <div class="score-main">
          <b>{{ correctCount }}</b><span>/ {{ result.total }}</span>
        </div>
        <div class="score-side">
          <p class="score-acc">正确率 {{ accuracyText }}</p>
          <p v-if="result.items" class="score-acc">错 {{ wrongCount }} 题</p>
          <p v-if="pendingManual" class="score-hold">
            待人工判断 {{ pendingManual }} 题（模型超时或没给出结果），往下翻可以自己判
          </p>
          <button class="btn btn-sm" type="button" @click="restart">
            {{ restartLabel || (numbered ? '再做一遍' : '再来一组') }}
          </button>
        </div>
      </div>

      <ul class="review-list">
        <li v-for="(item, index) in result.items" :key="item.question_id" class="review-item">
          <div class="review-head">
            <span
              class="mark"
              :class="item.is_correct === true ? 'ok' : item.is_correct === false ? 'bad' : 'hold'"
            >
              {{ item.is_correct === true ? '✓' : item.is_correct === false ? '✗' : '待人工判断' }}
            </span>
            <span class="review-index">{{ index + 1 }}.</span>
            <span class="review-q">{{ questionOf(item.question_id).question }}</span>
          </div>
          <p class="review-line">
            <span>你的答案：<b>{{ answerText(questionOf(item.question_id), lastAnswer(item.question_id)) }}</b></span>
            <span v-if="questionOf(item.question_id).type !== 'short'">
              正确答案：<b>{{ answerText(questionOf(item.question_id), item.correct_answer) }}</b>
            </span>
          </p>
          <p v-if="item.feedback" class="review-feedback">{{ item.feedback }}</p>
          <p v-if="item.explanation" class="review-exp">{{ item.explanation }}</p>

          <!-- 待人工判断（H5）：模型没判出来的，当场让你定；判完就按对错排下一次复习 -->
          <div v-if="item.is_correct === null" class="review-judge">
            <span class="judge-hint">对着答案看看，然后定一下：</span>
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
            <span v-if="judgeError[item.question_id]" class="judge-error">{{ judgeError[item.question_id] }}</span>
          </div>
          <p v-else-if="judgeNote[item.question_id]" class="judge-note">{{ judgeNote[item.question_id] }}</p>
        </li>
      </ul>
    </div>

    <div v-else class="state">
      <p class="state-title">没有题目</p>
      <p>题组是空的，换个内容或稍后再试</p>
    </div>
  </div>
</template>

<style scoped>
.runner {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow-y: auto;
  padding: var(--space-4) var(--space-6);
}

.q-head {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.q-step {
  font-variant-numeric: tabular-nums;
  color: var(--c-text-2);
}

.q-tag {
  padding: 0 6px;
  border-radius: 999px;
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
}

.q-tag.ghost {
  background: var(--c-bg-2);
  color: var(--c-text-2);
}

.q-src {
  margin-left: auto;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 40%;
}

.q-text {
  margin: var(--space-3) 0 var(--space-4);
  font-family: var(--font-reading);
  font-size: var(--fs-lg);
  line-height: var(--lh-title);
  color: var(--c-text-1);
}

.q-body {
  margin-bottom: var(--space-4);
}

.opts {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.opt {
  display: flex;
  align-items: flex-start;
  gap: var(--space-3);
  padding: var(--space-3);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-bg-1);
  text-align: left;
  font-size: var(--fs-md);
  color: var(--c-text-1);
  cursor: pointer;
  /* 选中 / 对错的高亮淡过去：答题是最频繁的交互，原来是硬切 */
  transition:
    background var(--dur-fast) var(--ease-out),
    border-color var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.opt:hover:not(:disabled) {
  border-color: var(--c-primary);
}

.opt.on {
  border-color: var(--c-primary);
  background: var(--c-primary-soft);
}

.opt.right {
  border-color: var(--c-success);
  background: var(--c-success-soft);
}

.opt.wrong {
  border-color: var(--c-danger);
  background: var(--c-danger-soft);
}

.opt:disabled {
  cursor: default;
}

.opt-key {
  flex: none;
  width: 20px;
  color: var(--c-text-3);
  font-family: var(--font-mono);
}

.opt-text {
  flex: 1;
  min-width: 0;
  white-space: pre-wrap;
}

.opt-hint {
  margin: 0;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.verdict {
  padding: var(--space-3);
  border-left: 3px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-bg-1);
  font-size: var(--fs-sm);
}

.verdict.ok {
  border-left-color: var(--c-success);
}

.verdict.bad {
  border-left-color: var(--c-danger);
}

.verdict.hold {
  border-left-color: var(--c-warning);
}

.verdict-exp {
  margin: var(--space-2) 0 0;
  color: var(--c-text-2);
  line-height: var(--lh-body);
  white-space: pre-wrap;
}

.q-actions {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  margin-top: var(--space-4);
}

.q-hint {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.runner-error {
  margin: var(--space-3) 0 0;
  color: var(--c-danger-ink);
  font-size: var(--fs-sm);
}

.score {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  padding: var(--space-4);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-bg-1);
}

.score-main {
  font-size: var(--fs-xl);
  color: var(--c-text-1);
  font-variant-numeric: tabular-nums;
}

.score-main b {
  font-size: 32px;
  color: var(--c-primary-ink);
}

.score-main span {
  margin-left: var(--space-1);
  color: var(--c-text-3);
}

.score-side {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.score-acc {
  margin: 0;
  font-size: var(--fs-sm);
  color: var(--c-text-2);
}

.score-hold {
  margin: 0;
  font-size: var(--fs-xs);
  color: var(--c-warning-ink);
}

.review-list {
  margin: var(--space-3) 0 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.review-item {
  padding: var(--space-3);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-bg-1);
}

.review-head {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
  font-size: var(--fs-md);
  color: var(--c-text-1);
}

.mark {
  flex: none;
  font-family: var(--font-mono);
  font-size: var(--fs-sm);
}

.mark.ok {
  color: var(--c-success-ink);
}

.mark.bad {
  color: var(--c-danger-ink);
}

.mark.hold {
  color: var(--c-warning-ink);
}

.review-index {
  flex: none;
  color: var(--c-text-3);
}

.review-q {
  flex: 1;
  min-width: 0;
}

.review-line,
.review-feedback,
.review-exp {
  margin: var(--space-1) 0 0;
  font-size: var(--fs-sm);
  color: var(--c-text-2);
  line-height: var(--lh-body);
}

.review-line {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1) var(--space-4);
}

.review-exp {
  color: var(--c-text-3);
}

.review-feedback {
  color: var(--c-primary-ink);
}

/* 待判行的裁定区：一行放下「提示 + 两个按钮」，失败原因跟在后面 */
.review-judge {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin-top: var(--space-2);
}

.judge-hint {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.judge-error {
  font-size: var(--fs-xs);
  color: var(--c-danger-ink);
}

.judge-note {
  margin: var(--space-1) 0 0;
  font-size: var(--fs-xs);
  color: var(--c-primary-ink);
}
</style>
