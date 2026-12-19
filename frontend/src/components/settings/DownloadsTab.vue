<script setup>
/**
 * 「组件」tab（原「下载」tab，M8 T8.4；v0.10 按设计稿改成纸感卡片，名称与设计稿对齐为「组件」）。
 * 可选组件的安装 / 取消 / 重试 / 卸载。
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
// 一屏只留一颗实心主按钮：第一张可安装的卡用主按钮，其余用次按钮
const primaryInstall = computed(
  () =>
    (items.value.find(
      (i) => i.state !== 'downloading' && !installed(i) && i.install?.status !== 'failed',
    ) || {}).id,
)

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
    <div class="section-row">
      <h4 class="section-title">可选组件 <span class="section-en">COMPONENTS</span></h4>
      <span class="section-note">用到再装 · 状态以服务端为准，不装不影响其它功能</span>
    </div>

    <p v-if="isDemo" class="demo-note">演示版不能装组件，桌面版可以</p>

    <!-- 四张与 .card 同外框的占位：名字 + 体积 + 一句说明 + 按钮位。
         这一页要读本机组件状态，慢的时候页面会整块空着 -->
    <ul v-if="loading" class="cards" role="status" aria-label="正在读取组件状态">
      <li v-for="i in 4" :key="i" class="card sk-card">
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
          <div class="progress-bar">
            <i :style="{ '--p': (item.install?.pct || 0) / 100 }" />
          </div>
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
              class="btn btn-sm"
              :class="{ 'btn-primary': item.id === primaryInstall }"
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

    <!-- 下载源：默认直连 GitHub；镜像要用户自己填（不偷偷改流量） -->
    <section class="mirror">
      <div class="mirror-head">
        <h4 class="mirror-title">下载源 <span class="section-en">MIRROR</span></h4>
        <span class="mirror-note">留空 = 直连 GitHub</span>
      </div>
      <div class="mirror-row">
        <label class="sr-only" for="mirror-input">下载源</label>
        <input
          id="mirror-input"
          v-model="mirror"
          class="input mono mirror-input"
          type="text"
          inputmode="url"
          placeholder="https://…（第三方镜像地址，可留空）"
        />
        <button
          class="btn mirror-save"
          type="button"
          :disabled="savingMirror || mirror.trim() === mirrorSaved"
          @click="saveMirror"
        >
          {{ savingMirror ? '保存中…' : '保存' }}
        </button>
      </div>
      <p class="mirror-tip">
        填第三方镜像（如 <code>ghfast.top</code>）能加速，但它能看到你的下载请求；镜像要自己填，应用不会偷偷改流量。
      </p>
    </section>
  </div>
</template>

<style scoped>
.dl {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.section-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: var(--fs-sm);
  font-weight: 600;
  line-height: 20px;
  color: var(--c-text-1);
  white-space: nowrap;
}

.section-en {
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 0.08em;
  line-height: 20px;
  color: var(--c-text-3);
}

.section-note {
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
  text-align: right;
}

.demo-note {
  margin: 0;
  padding: 8px 12px;
  border: 1px solid var(--c-warning-border);
  border-radius: 10px;
  background: var(--c-warning-soft);
  color: var(--c-warning-ink);
  font-size: var(--fs-xs);
  line-height: 18px;
}

.state {
  margin: var(--space-4) 0;
  color: var(--c-text-3);
  font-size: var(--fs-sm);
}

.state.bad {
  color: var(--c-danger-ink);
}

/* ── 卡片网格：桌面 2 列 ── */
.cards {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.card {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 14px;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-surface-1);
}

.card-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.name {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin: 0;
  font-size: var(--fs-md);
  font-weight: 600;
  line-height: 20px;
  color: var(--c-text-1);
}

.size {
  flex: none;
  font-family: var(--font-mono);
  font-size: 11px;
  line-height: 16px;
  color: var(--c-text-3);
  white-space: nowrap;
}

.why {
  margin: 0;
  min-height: 36px;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
}

/* ── 状态徽标：只标完成 / 进行 / 失败 ── */
.badge {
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

.badge.ok {
  border-color: var(--c-success-border);
  background: var(--c-success-soft);
  color: var(--c-success-ink);
}

.badge.run {
  border-color: var(--c-warning-border);
  background: var(--c-warning-soft);
  color: var(--c-warning-ink);
}

.badge.bad {
  border-color: var(--c-danger-border);
  background: var(--c-danger-soft);
  color: var(--c-danger-ink);
}

/* ── 进度条 ── */
.progress {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.progress-bar {
  height: 6px;
  border-radius: 3px;
  background: var(--c-bg-2);
  overflow: hidden;
}

.progress-bar > i {
  display: block;
  height: 100%;
  width: calc(var(--p, 0) * 100%);
  border-radius: 3px;
  background: var(--c-primary);
  transition: width var(--dur-progress) var(--ease-out);
}

.progress-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
}

.phase {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.err {
  margin: 0;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-danger-ink);
}

.actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: auto;
  min-height: 32px;
}

.hint {
  min-width: 0;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
}

.actions .btn {
  flex: none;
  min-height: 32px;
  padding: 0 12px;
  border-radius: var(--radius-sm);
  font-size: var(--fs-sm);
  font-weight: 600;
}

/* ── 下载源卡 ── */
.mirror {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 11px 14px;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-surface-1);
}

.mirror-head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.mirror-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: var(--fs-sm);
  font-weight: 600;
  line-height: 20px;
  color: var(--c-text-1);
}

.mirror-note {
  margin-left: auto;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
  white-space: nowrap;
}

.mirror-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.sr-only {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
  border: 0;
}

.mirror-input {
  flex: 1;
  min-width: 0;
  height: 34px;
  min-height: 34px;
  padding: 0 10px;
  border-radius: var(--radius-sm);
  font-family: var(--font-mono);
  font-size: var(--fs-xs);
}

.mirror-save {
  flex: none;
  min-height: 34px;
  padding: 0 14px;
  border-radius: var(--radius-sm);
  font-size: var(--fs-sm);
  font-weight: 600;
}

.mirror-tip {
  margin: 0;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
}

.mirror-tip code {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--c-text-2);
}

/* ── 手机档：单列、按钮 44 高、输入全宽 ── */
@media (max-width: 899px) {
  .section-note {
    display: none;
  }

  .cards {
    grid-template-columns: minmax(0, 1fr);
    gap: 10px;
  }

  .card {
    padding: 12px;
  }

  .why {
    min-height: 0;
  }

  .actions .btn {
    min-height: 44px;
    padding: 0 16px;
  }

  .mirror-row {
    flex-direction: column;
    align-items: stretch;
    gap: 8px;
  }

  .mirror-input {
    height: 36px;
    min-height: 36px;
    font-size: 14px;
  }

  .mirror-save {
    min-height: 44px;
  }
}
</style>
