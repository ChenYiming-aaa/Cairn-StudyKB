<script setup>
/**
 * 「下载」tab（M8 T8.4）：可选组件的安装 / 取消 / 重试 / 卸载。
 * 条目不写死：后端 `components.IDS` 加一个，这里就多一张卡（T9.4 加「本地识别」时没改结构）。
 *
 * 三条设计决定：
 *
 * 1. **一个轮询拿全部卡**，不给每个组件各开一个 `progress` 轮询。
 *    `GET /api/components` 一次就带全部状态（含 `install` 明细），只在"有组件在装"
 *    时才 1 秒一次，装完立刻停 —— 设置窗口开着不动不该有后台流量。
 * 2. **状态以服务端为准**，本地只记"刚刚点了什么"用来禁用按钮。下载进度是后端的
 *    内存态，前端自己插值算出来的进度条会和真实进度对不上（还会在失败后继续爬到 100）。
 * 3. **失败一定说人话 + 给重试**。`COMPONENT_HASH_MISMATCH` 这种码用户看不懂，
 *    走 `friendlyMessage` 翻成"校验不通过，已删除，请重试"。
 */
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import { api, friendlyMessage } from '../../api/client'
import { useComponentInstall } from '../../composables/useComponentInstall'
import { useToast } from '../../composables/useToast'
import { useUi } from '../../composables/useUi'
import { badge, installed } from '../../utils/components'
import { fileSize } from '../../utils/format'
import Skeleton from '../../ui/Loading.vue'

const toast = useToast()
// 6-4：安装开始后由全局看门人接管轮询 —— 设置窗口关掉也照样会通知
const { watchNow } = useComponentInstall()
const { requestComponentsRefresh } = useUi()

const items = ref([])
const loading = ref(true)
const loadError = ref('')
/** 每张卡自己的忙碌态（安装/卸载按钮的防连点），不参与状态判断 */
const busy = ref({})
const mirror = ref('')
/** 静态演示版（VITE_DEMO）没有后端，装了也写不进磁盘：只展示，不许假装能装 */
const isDemo = ref(false)
const mirrorSaved = ref('')
const savingMirror = ref(false)

let timer = null
let stopped = false

const anyRunning = computed(() => items.value.some((i) => i.state === 'downloading'))

function canInstall(item) {
  return item.state !== 'downloading' && !busy.value[item.id]
}

async function load() {
  try {
    const data = await api.components()
    items.value = data.items || []
    isDemo.value = Boolean(data.demo)
    mirror.value = data.mirror || ''
    mirrorSaved.value = mirror.value
    loadError.value = ''
  } catch (err) {
    loadError.value = friendlyMessage(err)
  } finally {
    loading.value = false
    schedule()
  }
}

/** 只有"有东西在装"时才继续轮询；否则停（窗口开着不动不该有流量） */
function schedule() {
  if (stopped || timer) return
  if (!anyRunning.value) return
  timer = setTimeout(async () => {
    timer = null
    await load()
  }, 1000)
}

async function install(item) {
  busy.value = { ...busy.value, [item.id]: true }
  try {
    await api.installComponent(item.id)
    toast.info(`开始下载${item.name}，${fileSize(item.size, 0)}。可以关掉设置窗口，装完会通知你`)
    // 全局看门人接手：关窗/切页都还会在装好的那一刻通知（6-4）
    watchNow()
    await load()
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    busy.value = { ...busy.value, [item.id]: false }
  }
}

async function cancel(item) {
  busy.value = { ...busy.value, [item.id]: true }
  try {
    await api.cancelComponent(item.id)
    toast.info('已取消，下载了一半的文件已删除')
    await load()
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    busy.value = { ...busy.value, [item.id]: false }
    schedule()
  }
}

async function uninstall(item) {
  busy.value = { ...busy.value, [item.id]: true }
  try {
    const res = await api.uninstallComponent(item.id)
    toast.ok(`已卸载${item.name}，释放 ${fileSize(res?.freed || item.bytes, 0)}`)
    // 卸载也是「组件状态变了」：各页要重新探测，别继续按「能用」渲染
    requestComponentsRefresh()
    await load()
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    busy.value = { ...busy.value, [item.id]: false }
  }
}

async function saveMirror() {
  savingMirror.value = true
  try {
    await api.patchSettings({ components: { mirror: mirror.value.trim() } })
    mirrorSaved.value = mirror.value.trim()
    toast.ok(mirrorSaved.value ? '镜像已保存，下次安装走它' : '已改回直连 GitHub')
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    savingMirror.value = false
  }
}

onMounted(load)

onBeforeUnmount(() => {
  stopped = true
  if (timer) clearTimeout(timer)
})
</script>

<template>
  <div class="dl">
    <div class="dl-head">
      <h4 class="sec-title">COMPONENTS <i>//</i> 可选组件</h4>
      <span class="intro">用到才装，不装不影响别处</span>
    </div>

    <p v-if="isDemo" class="demo-note">演示版不能装组件，桌面版可以</p>

    <!-- 三张与 .card 同外框的占位：名字 + 体积 + 一句说明 + 按钮位。
         这一页要读本机组件状态，慢的时候页面会整块空着 -->
    <ul v-if="loading" class="cards" role="status" aria-label="正在读取组件状态">
      <li v-for="i in 3" :key="i" class="card sk-card">
        <div class="card-head">
          <Skeleton variant="text" width="86px" height="14px" :index="i" />
          <span class="sk-right"><Skeleton variant="text" width="48px" height="10px" :index="i" /></span>
        </div>
        <Skeleton variant="text" width="94%" :index="i" />
        <Skeleton variant="text" width="66%" :index="i" />
        <Skeleton variant="text" width="72px" height="26px" :index="i" />
      </li>
    </ul>
    <p v-else-if="loadError" class="state bad">{{ loadError }}</p>

    <ul v-else class="cards">
      <li v-for="item in items" :key="item.id" class="card" :class="item.state">
        <div class="card-head">
          <h4 class="name">
            {{ item.name }}
            <span class="badge" :class="badge(item).tone">{{ badge(item).text }}</span>
          </h4>
          <span class="size">{{ installed(item) ? fileSize(item.bytes, 0) : fileSize(item.size, 0) }}</span>
        </div>

        <p class="why">{{ item.why }}</p>

        <!-- 下载中：进度 + 取消。百分比与字节都来自后端，前端不自己插值 -->
        <div v-if="item.state === 'downloading'" class="progress">
          <div class="progress-bar"><i :style="{ '--p': (item.install?.pct || 0) / 100 }" /></div>
          <div class="progress-meta">
            <span class="phase">{{ item.install?.phase === 'verify' ? '校验文件…' : item.install?.phase === 'extract' ? '解压中…' : `${fileSize(item.install?.got, 0)} / ${fileSize(item.install?.total, 0)}` }}</span>
            <button
              class="btn btn-sm btn-ghost"
              type="button"
              :disabled="busy[item.id]"
              @click="cancel(item)"
            >
              取消
            </button>
          </div>
        </div>

        <!-- 失败：原因 + 重试。原因来自后端错误码，不拼英文内部细节 -->
        <p v-else-if="item.install?.status === 'failed'" class="err">
          {{ item.install.error_msg || '上次没装成' }}
        </p>

        <div class="actions">
          <template v-if="installed(item)">
            <span class="hint">
              {{ item.mode === 'component' ? '运行中' : item.mode === 'local' ? '用本机已安装的版本' : '已安装' }}
              <template v-if="item.version"> · v{{ item.version }}</template>
            </span>
            <button
              class="btn btn-sm btn-ghost"
              type="button"
              :disabled="busy[item.id]"
              @click="uninstall(item)"
            >
              卸载
            </button>
          </template>

          <template v-else-if="item.state === 'downloading'">
            <span class="hint">关掉窗口也会继续下载</span>
          </template>

          <template v-else>
            <span v-if="!isDemo" class="hint">{{ item.state === 'broken' ? '重装一次通常能修' : `下载 ${fileSize(item.size, 0)}` }}</span>
            <button
              class="btn btn-sm btn-primary"
              type="button"
              :disabled="isDemo || !canInstall(item)"
              @click="install(item)"
            >
              {{ busy[item.id] ? '启动中…' : item.install?.status === 'failed' ? '重试' : item.install?.status === 'cancelled' ? '继续' : '安装' }}
            </button>
          </template>
        </div>
      </li>
    </ul>

    <!-- 下载源：默认直连 GitHub；镜像要用户自己填（不偷偷改流量）。
         标题做成行内标签而不是上方的 h5 —— 设置窗口固定 620px 高，多一行就会被
         底栏压掉半句（2026-11-10 实测截图确认过）。 -->
    <section class="mirror">
      <div class="mirror-row">
        <label class="mirror-label" for="mirror-input">下载源</label>
        <input
          id="mirror-input"
          v-model="mirror"
          class="mirror-input"
          type="text"
          inputmode="url"
          placeholder="留空 = 直连 GitHub"
        />
        <button
          class="btn btn-sm"
          type="button"
          :disabled="savingMirror || mirror.trim() === mirrorSaved"
          @click="saveMirror"
        >
          {{ savingMirror ? '保存中…' : '保存' }}
        </button>
      </div>
      <p class="mirror-note">
        留空 = 直连 GitHub；填第三方镜像（如 <code>ghfast.top</code>）能加速，但它能看到你的下载请求。
      </p>
    </section>
  </div>
</template>

<style scoped>
.dl {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.dl-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 4px 12px;
}

.sec-title {
  margin: 0;
  font-family: var(--tac-mono);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.1em;
  color: var(--tac-text-2);
}

.sec-title i {
  font-style: normal;
  color: var(--tac-accent-ink);
}

.intro {
  margin: 0;
  font-size: var(--fs-xs);
  color: var(--tac-text-3);
  line-height: 1.5;
}

.demo-note {
  margin: 0;
  padding: 8px 10px;
  border: 1px solid var(--tac-amber-line);
  border-left: 3px solid var(--tac-amber);
  border-radius: 0;
  background: var(--tac-amber-soft);
  color: var(--tac-warning-ink);
  font-size: var(--fs-xs);
  line-height: 1.55;
}

.state {
  margin: 0;
  padding: var(--space-4);
  border: 1px dashed var(--tac-line);
  border-radius: 0;
  font-size: var(--fs-sm);
  color: var(--tac-text-3);
}

.state.bad {
  color: var(--tac-warning-ink);
  border-color: var(--tac-amber-line);
  background: var(--tac-amber-soft);
}

.cards {
  list-style: none;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin: 0;
  padding: 0;
}

.card {
  position: relative;
  padding: 11px 14px 12px;
  border: 1px solid var(--tac-line);
  border-radius: 0;
  background: var(--tac-panel-bg);
  transition: border-color var(--dur-fast) var(--ease-out);
}

.card::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 34px;
  height: 2px;
  background: linear-gradient(90deg, var(--tac-accent), transparent);
}

.card.installed {
  border-color: var(--tac-green-line);
}

.card.installed::before {
  background: linear-gradient(90deg, var(--tac-green), transparent);
}

.card.downloading {
  border-color: var(--tac-accent-line);
}

.card-head {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
}

/* 骨架卡：真实卡里是「标题行 / 说明 / 进度或按钮」三段，竖向同距 */
.card.sk-card {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.sk-right {
  margin-left: auto;
}

.name {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: 0;
  font-size: var(--fs-md);
  font-weight: 700;
  color: var(--tac-text);
}

.badge {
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

.badge.ok {
  border-color: var(--tac-green-line);
  background: var(--tac-green-soft);
  color: var(--tac-green-ink);
}

.badge.run {
  border-color: var(--tac-accent-line);
  background: var(--tac-accent-soft);
  color: var(--tac-accent-ink);
}

.badge.bad {
  border-color: var(--tac-amber-line);
  background: var(--tac-amber-soft);
  color: var(--tac-warning-ink);
}

.size {
  margin-left: auto;
  font-family: var(--tac-mono);
  font-size: 11px;
  color: var(--tac-text-3);
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.why {
  margin: 5px 0 0;
  font-size: var(--fs-xs);
  color: var(--tac-text-2);
  line-height: 1.55;
}

.progress {
  margin-top: 10px;
}

.progress-meta {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin-top: 6px;
}

.phase {
  font-family: var(--tac-mono);
  font-size: 11px;
  color: var(--tac-text-3);
  font-variant-numeric: tabular-nums;
}

.progress-meta .btn {
  margin-left: auto;
}

.err {
  margin: 8px 0 0;
  padding: 8px 10px;
  border-left: 3px solid var(--tac-amber);
  border-radius: 0;
  background: var(--tac-amber-soft);
  color: var(--tac-warning-ink);
  font-size: var(--fs-xs);
  line-height: 1.55;
}

.actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin-top: 10px;
}

.hint {
  font-size: var(--fs-xs);
  color: var(--tac-text-3);
}

.actions .btn {
  margin-left: auto;
}

.mirror {
  margin-top: 2px;
  padding: 10px 12px;
  border: 1px solid var(--tac-line);
  background: var(--tac-panel);
}

.mirror-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2);
}

.mirror-label {
  flex: none;
  font-family: var(--tac-mono);
  font-size: 10px;
  font-weight: 600;
  letter-spacing: 0.1em;
  color: var(--tac-text-2);
}

.mirror-input {
  flex: 1;
  min-width: 140px;
  padding: 5px 8px;
  border: 1px solid var(--tac-line);
  border-radius: 0;
  background: var(--tac-inset);
  color: var(--tac-text);
  font-family: var(--tac-mono);
  font-size: var(--fs-xs);
}

.mirror-input::placeholder {
  color: var(--tac-text-3);
}

.mirror-input:focus {
  border-color: var(--tac-accent);
  outline: none;
  box-shadow: 0 0 0 2px var(--tac-accent-soft);
}

.mirror-note {
  margin: 8px 0 0;
  font-size: var(--fs-xs);
  color: var(--tac-text-3);
  line-height: 1.55;
}

.mirror-note code {
  padding: 0 3px;
  border-radius: 2px;
  background: var(--tac-panel-3);
  font-family: var(--tac-mono);
  /* 与「关于」页的路径同一条：单个域名超宽才断，不在中间腰斩 */
  overflow-wrap: anywhere;
  word-break: normal;
}

@media (max-width: 899px) {
  .cards {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
