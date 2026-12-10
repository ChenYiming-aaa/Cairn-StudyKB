<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { api, friendlyMessage } from '../api/client'
import { useToast } from '../composables/useToast'
import { useSettings } from '../composables/useSettings'
import { useUi } from '../composables/useUi'
import ProviderForm from '../components/settings/ProviderForm.vue'
import { badge, usable } from '../utils/components'
import { fileSize } from '../utils/format'

/**
 * 首次引导（T5.7）。
 *
 * 只解决"装完打不开/打开了什么都不能干"这一个问题，所以清单固定三步且**不解释原理**：
 *   1. 模型 Key —— 唯一必须由用户提供的输入（后台已经写进 %APPDATA%/Cairn/.env）
 *   2. ffmpeg  —— 安装包自带，正常就该是绿的；红了说明安装不完整
 *   3. 可选组件 —— M8 T8.4：三条勾选（向量默认勾上），不选也能用，之后在设置里装
 *
 * T6.9 改造：Key 表单换成设置窗口里那个 `ProviderForm`（两处共用一个组件，
 * 校验/提示/错误文案只有一份），「接口地址 / 模型名」的折叠直接删掉 ——
 * 那些属于设置窗口的「模型」tab，引导页只负责"把 Key 填进去、能立刻用"。
 */
const router = useRouter()
const toast = useToast()
const { envState, envLoaded, loadEnv, dismissSetup, openSettings, componentsTick } = useUi()
const { settings, load: loadSettings, update, replace } = useSettings()

const checking = ref(false)
// 引导页只暴露默认 provider 的 Key/地址；换服务商、按任务分模型都在设置里
const deepseek = computed(() => settings.value?.llm?.providers?.deepseek || null)

const env = computed(() => envState.value || {})
const envPath = computed(() => env.value.env_file || '')
const llmOk = computed(() => Boolean(env.value.llm?.ok))
const blocking = computed(() => {
  const list = []
  if (!llmOk.value) list.push('模型 Key')
  if (env.value.ffmpeg && !env.value.ffmpeg.ok) list.push('ffmpeg')
  return list
})

/** 三项的展示状态：ok / miss；whisper 这类"可自动补齐"的缺了不算问题 */
function tone(item) {
  if (!item) return 'pending'
  return item.ok ? 'ok' : 'miss'
}

async function refresh() {
  checking.value = true
  try {
    await Promise.all([loadEnv(), loadSettings(true)])
  } finally {
    checking.value = false
  }
}

/** 保存 Key 之后：配置换成服务端的新全量，再重新自检一次（顶栏黄点要跟着灭） */
async function onSaved(next) {
  if (next) replace(next)
  await loadEnv()
}

/** 改接口地址：与设置页同一条路（即时保存），避免两处行为不一致 */
function onBaseUrl(value) {
  update({ llm: { providers: { deepseek: { base_url: value } } } })
}

/** 引导页也要能「记住模型列表」：与设置页同一个动作，只是 provider 固定是 deepseek */
function onModels(list) {
  update({ llm: { providers: { deepseek: { models: list } } } })
}

// ── 第 3 步：可选组件（M8 T8.4） ─────────────────────────
// 这里**不阻塞**：勾了就起后台下载，用户可以立刻去知识库。
// 下载中心在「设置 → 下载」，装完状态会自己变。
const comps = ref([])
const picked = ref(['embed'])          // 向量默认勾上（"按意思搜"是最常被感知的一项）
const starting = ref(false)

/** 现在能不能用：组件包已装、或本机自带库，都算 —— 判据只在 utils/components.js 一处 */
function isUsable(id) {
  return usable(comps.value.find((c) => c.id === id))
}

async function loadComponents() {
  try {
    const data = await api.components()
    comps.value = data.items || []
    // 已经能用的从勾选里摘掉：勾着一个"已能用"会让用户以为还要再选一次
    picked.value = picked.value.filter((id) => !isUsable(id))
  } catch {
    // 后端没起来时引导页其余部分照常可用，组件这块空着就行
    comps.value = []
  }
}

/** 勾了就起下载：失败只提示，不拦着用户进知识库 */
async function startPicked() {
  const todo = comps.value.filter(
    (c) => picked.value.includes(c.id) && !usable(c) && c.state !== 'downloading'
  )
  if (!todo.length) return
  starting.value = true
  const started = []
  for (const comp of todo) {
    try {
      await api.installComponent(comp.id)
      started.push(comp.name)
    } catch (err) {
      toast.error(friendlyMessage(err))
    }
  }
  starting.value = false
  if (started.length) {
    toast.info(`已开始下载 ${started.join('、')}。在「设置 → 下载」能看进度，装完就能用`)
  }
}

async function finish() {
  await startPicked()
  router.push('/')
}

/**
 * 「稍后再说」＝ 先不配，但要能自己走回去（M3）。
 *
 * 两处以前的毛病：① 提示写「点顶栏的齿轮回到这里」，齿轮打开的是设置窗口，
 * 里面没有引导页 —— 照着提示找不到；② 这条路顺手调了 `startPicked()`，
 * 于是"稍后"当场开始下 118 MB，前后两句 toast 还互相打脸。
 * 现在下载只留给明确勾选后点「去知识库」的人；这里只负责退出。
 */
function later() {
  if (starting.value) return
  dismissSetup()
  toast.info('没配好也能先用：顶栏会留一个「还差一步」，随时点它回来')
  router.push('/')
}

onMounted(async () => {
  if (!envLoaded.value) await loadEnv()
  await loadSettings()
  await loadComponents()
})

// 装完组件回到引导页，清单要跟着变（6-1）：原来只在 onMounted 取一次
watch(componentsTick, loadComponents)
</script>

<template>
  <div class="setup">
    <header class="hero">
      <img class="hero-mark" src="/logo.svg" alt="" width="56" height="56" />
      <div>
        <h1>把 Cairn 准备好</h1>
        <p class="hero-sub">
          三件事，缺哪件补哪件。都配好之后就不用再来了。
          <span v-if="blocking.length" class="hero-flag">现在卡在：{{ blocking.join('、') }}</span>
          <span v-else class="hero-done">已全部配好 ✓</span>
        </p>
      </div>
    </header>

    <p v-if="!envLoaded" class="state">正在检查配置…</p>

    <ol v-else class="steps">
      <!-- 1. 模型 Key -->
      <li class="step" :class="tone(env.llm)">
        <div class="step-head">
          <span class="step-no">1</span>
          <h2 class="step-title">模型 Key</h2>
          <span class="chip" :class="tone(env.llm)">
            {{ env.llm?.ok ? '已配置' : '必需' }}
          </span>
        </div>
        <p class="step-desc">
          问答、整理、出题全靠它。填一次就够，卸载重装也不会丢。
        </p>

        <!-- 与设置窗口共用同一个表单（M6 §4 T6.9 明令禁止两处各写一套） -->
        <ProviderForm
          v-if="deepseek"
          pid="deepseek"
          :conf="deepseek"
          default-open
          @base-url="onBaseUrl"
          @models="onModels"
          @saved="onSaved"
        />
        <p v-else class="step-foot">配置还没读出来，稍等一秒或点下面的「重新检查」。</p>

        <p class="step-foot">
          想换服务商、或者给整理/问答/出题/批改分别挑模型？点这里
          <button class="link-btn" type="button" @click="openSettings('model')">打开设置</button>
        </p>

        <p v-if="env.llm?.ok" class="step-foot ok-line">
          当前模型：{{ env.llm.detail }}。已经生效，不用重启。
        </p>
        <p v-else-if="env.llm?.hint" class="step-foot">{{ env.llm.hint }}</p>
        <p v-if="envPath" class="step-foot">
          保存位置 <code>{{ envPath }}</code>
        </p>
      </li>

      <!-- 2. ffmpeg -->
      <li class="step" :class="tone(env.ffmpeg)">
        <div class="step-head">
          <span class="step-no">2</span>
          <h2 class="step-title">视频转录引擎（ffmpeg）</h2>
          <span class="chip" :class="tone(env.ffmpeg)">
            {{ env.ffmpeg?.ok ? '已安装' : '没装' }}
          </span>
        </div>
        <p class="step-desc">
          只有视频转录用它，网页采集和问答都不用。安装包自带，这里通常显示「已安装」。
        </p>
        <p v-if="env.ffmpeg" class="step-foot">
          {{ env.ffmpeg.ok ? `版本 ${env.ffmpeg.detail}` : env.ffmpeg.hint || env.ffmpeg.detail }}
        </p>
      </li>

      <!-- 3. 可选组件（M8 T8.4）：从"告诉你模型会下多少"改成"让你现在选要不要" -->
      <li class="step optional">
        <div class="step-head">
          <span class="step-no">3</span>
          <h2 class="step-title">可选组件</h2>
          <span class="chip optional">都可以跳过</span>
        </div>
        <p class="step-desc">
          这三样占了安装包的大头，所以拆出来按需装。不装也能用，只是对应功能降一级。
        </p>

        <ul v-if="comps.length" class="picks">
          <li v-for="comp in comps" :key="comp.id" class="pick">
            <label class="pick-main">
              <input
                v-model="picked"
                type="checkbox"
                :value="comp.id"
                :disabled="isUsable(comp.id) || comp.state === 'downloading'"
              />
              <span class="pick-name">
                {{ comp.name }}
                <span v-if="comp.id === 'embed'" class="rec">推荐</span>
              </span>
            </label>
            <span class="pick-size">
              {{ isUsable(comp.id) || comp.state === 'downloading' ? badge(comp).text : fileSize(comp.size, 0) }}
            </span>
            <p class="pick-why">{{ comp.why }}</p>
          </li>
        </ul>
        <p v-else class="step-foot">组件清单还没读出来；不影响先填 Key，之后在「设置 → 下载」里装。</p>

        <p class="step-foot">
          都可以跳过，之后在「设置 → 下载」里还能装。现在勾选就开始后台下载，不用等它。
        </p>
        <p class="step-foot">
          模型文件（向量约 90MB、语音约 500MB）不在组件包里，第一次真正用到时才下载。
        </p>
      </li>
    </ol>

    <!-- 配置来源（S-3）：正常情况下这里什么都不显示；出现说明配置被两处拼起来了 -->
    <p v-if="env.config && !env.config.ok" class="src-warn">
      配置并不完全来自本数据目录：<code>{{ env.config.legacy_keys.join('、') }}</code>
      是从 <code>{{ env.config.legacy_file }}</code> 补进来的。
    </p>

    <footer class="setup-foot">
      <button class="btn" type="button" :disabled="checking" @click="refresh">
        {{ checking ? '检查中…' : '重新检查' }}
      </button>
      <div class="grow" />
      <!-- 两个按钮都回知识库，但一个会开始下勾选的组件、一个不会 —— 差别写在按钮上，不让人猜 -->
      <button class="btn btn-ghost" type="button" :disabled="starting" @click="later">
        {{ picked.length ? '先不下载，稍后再说' : '稍后再说' }}
      </button>
      <button class="btn btn-primary" type="button" :disabled="starting" @click="finish">
        {{ starting ? '开始下载…' : (picked.length ? `下载 ${picked.length} 项并进入` : '去知识库') }}
      </button>
    </footer>
    <p v-if="picked.length" class="foot-note">
      两条都能进去用。走左边：顶栏会留一个「还差一步」，随时点它回来再下。
    </p>
  </div>
</template>

<style scoped>
.setup {
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: var(--space-6) var(--space-6) var(--space-8);
  max-width: 760px;
  width: 100%;
  margin: 0 auto;
}

.hero {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

.hero-mark {
  flex: none;
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-sm);
}

.hero h1 {
  margin: 0 0 var(--space-1);
  font-size: var(--fs-xl);
  font-weight: 600;
}

.hero-sub {
  margin: 0;
  font-size: var(--fs-sm);
  color: var(--c-text-2);
  line-height: var(--lh-body);
}

.hero-flag {
  color: var(--c-warning-ink);
}

.hero-done {
  color: var(--c-success-ink);
}

.steps {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.step {
  padding: var(--space-4);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-bg-1);
  border-left: 3px solid var(--c-border);
}

.step.ok {
  border-left-color: var(--c-success);
}

.step.miss {
  border-left-color: var(--c-warning);
}

.step.optional {
  border-left-color: var(--c-text-3);
}

.step-head {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.step-no {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--c-bg-2);
  color: var(--c-text-2);
  font-size: var(--fs-xs);
  font-variant-numeric: tabular-nums;
}

.step-title {
  margin: 0;
  font-size: var(--fs-md);
  font-weight: 600;
}

.chip {
  margin-left: auto;
  padding: 2px var(--space-2);
  border-radius: 999px;
  font-size: var(--fs-xs);
  background: var(--c-bg-2);
  color: var(--c-text-2);
}

.chip.ok {
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
}

.chip.miss {
  background: var(--c-warning-soft);
  color: var(--c-warning-ink);
}

.chip.optional {
  background: var(--c-bg-2);
  color: var(--c-text-3);
}

.step :deep(.pcard) {
  margin-top: var(--space-3);
}

.step-desc {
  margin: var(--space-2) 0 0;
  font-size: var(--fs-sm);
  color: var(--c-text-2);
  line-height: var(--lh-body);
}

.step-desc code {
  padding: 1px 4px;
  border-radius: 4px;
  background: var(--c-bg-2);
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
  word-break: break-all;
}

/* .link-btn 在 styles/app.css：全站只有一处定义 */

.step-foot {
  margin: var(--space-2) 0 0;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  line-height: var(--lh-body);
}

.ok-line {
  color: var(--c-success-ink);
}

.picks {
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  margin: var(--space-3) 0 0;
  padding: 0;
}

.pick {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0 var(--space-2);
  padding: var(--space-2);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-bg-0);
}

.pick-main {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--fs-sm);
  color: var(--c-text-1);
  cursor: pointer;
}

.pick-name {
  display: flex;
  align-items: center;
  gap: var(--space-1);
}

.rec {
  padding: 0 6px;
  border-radius: 999px;
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
  font-size: var(--fs-xs);
}

.pick-size {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  font-variant-numeric: tabular-nums;
}

.pick-why {
  grid-column: 1 / -1;
  margin: var(--space-1) 0 0;
  padding-left: 22px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  line-height: var(--lh-body);
}

.rows {
  margin-top: var(--space-3);
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.row {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
  padding: var(--space-1) var(--space-2);
  border-radius: var(--radius-sm);
  background: var(--c-bg-0);
  font-size: var(--fs-xs);
}

.row-name {
  color: var(--c-text-1);
}

.row-name-sub {
  color: var(--c-text-3);
}

.row-value {
  margin-left: auto;
  color: var(--c-text-2);
}

.row.ok .row-value {
  color: var(--c-success-ink);
}

.row.miss .row-value {
  color: var(--c-text-3);
}

.setup-foot {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin-top: var(--space-6);
}

.foot-note {
  margin: var(--space-2) 0 0;
  text-align: right;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.src-warn {
  margin: var(--space-4) 0 0;
  padding: var(--space-2) var(--space-3);
  border: 1px solid var(--c-warning-border);
  border-radius: var(--radius-sm);
  background: var(--c-warning-soft);
  color: var(--c-text-2);
  font-size: var(--fs-xs);
  line-height: var(--lh-body);
}

.src-warn code {
  padding: 0 3px;
  border-radius: 3px;
  background: var(--c-bg-1);
  font-family: var(--font-mono);
  word-break: break-all;
}

.grow {
  flex: 1;
}

/* ── 手机档 ──
   底部那三个按钮在桌面上靠 `.grow` 分成「左一个 / 右两个」；
   390 宽下三颗并排每个只剩 110px，「先不下载，稍后再说」会被压成两行。
   改成竖排、各占满宽：主按钮落在最下面，正好是拇指的位置。 */
@media (max-width: 899px) {
  .setup {
    padding: var(--space-4) var(--space-3) var(--space-6);
  }

  .hero {
    gap: var(--space-3);
    margin-bottom: var(--space-4);
  }

  .hero-mark {
    width: 44px;
    height: 44px;
  }

  .hero h1 {
    font-size: var(--fs-lg);
  }

  .step {
    padding: var(--space-3);
  }

  /* 步骤序号与标题在窄屏会顶到 chip 上：让 chip 自己换行到右下方 */
  .step-head {
    flex-wrap: wrap;
  }

  .setup-foot {
    flex-wrap: wrap;
    gap: var(--space-2);
    margin-top: var(--space-4);
  }

  .setup-foot .grow {
    display: none;
  }

  .setup-foot .btn {
    flex: 1 1 100%;
    justify-content: center;
  }

  .foot-note {
    text-align: left;
  }
}
</style>
