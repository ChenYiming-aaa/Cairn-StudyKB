<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import { api, friendlyMessage } from '../api/client'
import BulkTray from '../components/list/BulkTray.vue'
import RailToggle from '../components/RailToggle.vue'
import SidePanel from '../components/SidePanel.vue'
import { useMobile } from '../composables/useMobile'
import { useToast } from '../composables/useToast'
import { useUi } from '../composables/useUi'
import Badge from '../ui/Badge.vue'
import Button from '../ui/SpringButton.vue'
import Dialog from '../ui/Dialog.vue'
import Icon from '../ui/Icon.vue'
import PageHeader from '../ui/PageHeader.vue'
import SideDrawer from '../ui/SideDrawer.vue'
import Skeleton from '../ui/Loading.vue'
import { fileSize, shortTime } from '../utils/format'

/**
 * T3.10 学习页：左侧多选条目 → 填标题 → 生成 → 右侧 iframe 预览 → 下载。
 *
 * 生成是同步接口（几十毫秒），所以不用轮询任务，点完直接出图。
 * 预览走 iframe 指向 `GET /api/html/{id}`，而不是把 HTML 塞进 v-html：
 * 学习页自带 <style> 与整页结构，塞进当前文档会污染全局样式。
 * sandbox 只给 allow-same-origin（M3 §7 排障表）：不给 allow-scripts，产物里就算混进脚本也跑不起来。
 */
const PAGE_SIZE = 100
const toast = useToast()
const router = useRouter()
const { openPaste } = useUi()

/**
 * 手机档（≤899px）：选择器不再是并排的一列，而是从上面放下来的一块面板。
 * 默认收着 —— 这一页的主角是预览，勾选是「换一批内容」时才做的事。
 * 生成成功后自动收起，把整屏让给刚生成的那一页。
 */
const isMobile = useMobile()
const pickerOpen = ref(false)

const items = ref([])
const total = ref(0)
const loading = ref(false)
const listError = ref('')
const keyword = ref('')
const picked = ref([])          // 选中的条目 id，保持点击顺序
const title = ref('')
const generating = ref(false)

const current = ref(null)       // { id, title, size_bytes }
const previewKey = ref(0)
// 刚生成时这组勾选/标题的签名：对得上才把按钮叫「重新生成」，换了内容就回到「生成学习页」
const generatedSig = ref('')

const historyOpen = ref(false)
const historyLoading = ref(false)
const historyError = ref('')
const historyItems = ref([])
const historyTotal = ref(0)

const pickedCount = computed(() => picked.value.length)
const canGenerate = computed(() => pickedCount.value > 0 && !generating.value)
const currentSig = computed(() => `${picked.value.join(',')}|${title.value.trim()}`)
const regenerating = computed(
  () => Boolean(current.value) && generatedSig.value !== '' && generatedSig.value === currentSig.value
)
const generateLabel = computed(() => {
  const head = regenerating.value ? '重新生成' : '生成学习页'
  return generating.value ? '生成中…' : `${head}${pickedCount.value ? `（${pickedCount.value}）` : ''}`
})
const previewSrc = computed(() =>
  current.value ? `${api.htmlUrl(current.value.id)}?v=${previewKey.value}` : ''
)

/** 选中顺序决定章节顺序（序号直接标在左侧每一行上，见模板 .pick-no） */

async function loadItems() {
  loading.value = true
  listError.value = ''
  try {
    const data = await api.listItems({ page_size: PAGE_SIZE, q: keyword.value || undefined })
    items.value = data.items || []
    total.value = data.total || 0
    // 选过但已不在当前列表里的（换了关键词）留着没意义，清掉
    picked.value = picked.value.filter((id) => items.value.some((it) => it.id === id))
  } catch (err) {
    listError.value = friendlyMessage(err)
    items.value = []
    total.value = 0
  } finally {
    loading.value = false
  }
}

function toggle(id) {
  const at = picked.value.indexOf(id)
  if (at >= 0) picked.value.splice(at, 1)
  else picked.value.push(id)
}

function clearPicked() {
  picked.value = []
}

async function generate() {
  if (!canGenerate.value) return
  generating.value = true
  try {
    const result = await api.htmlGenerate({
      item_ids: picked.value,
      title: title.value.trim() || undefined,
    })
    current.value = result
    previewKey.value += 1
    if (!title.value.trim()) title.value = result.title
    generatedSig.value = currentSig.value
    toast.ok(`已生成「${result.title}」，${fileSize(result.size_bytes)}`)
    // 手机档：生成完把选择器收起来，整屏让给预览（桌面两栏并排，不需要）
    pickerOpen.value = false
    loadHistory()
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    generating.value = false
  }
}

async function loadHistory() {
  historyLoading.value = true
  historyError.value = ''
  try {
    const data = await api.htmlPages({ limit: 30, offset: 0 })
    historyItems.value = data.items || []
    historyTotal.value = data.total || 0
    // 最近生成的那份就是「当前」的：只把总数拿来显示、当前区却报「还没有生成」，
    // 是同屏两句话互相打脸（2026-12-05 真机看到「历史 1」+「还没有生成」）。
    // 只在没有当前产物时接管，生成中途返回的历史不会把用户刚看的那份换掉
    const latest = historyItems.value[0]
    if (!current.value && latest) {
      current.value = { id: latest.id, title: latest.title, size_bytes: latest.size_bytes }
      previewKey.value += 1
    }
  } catch (err) {
    historyError.value = friendlyMessage(err)
    historyItems.value = []
  } finally {
    historyLoading.value = false
  }
}

function toggleHistory() {
  historyOpen.value = !historyOpen.value
  if (historyOpen.value) loadHistory()
  // 关掉抽屉时勾选作废：下次打开是一份新列表，留着旧 id 会删到看不见的东西
  else histPicked.value = []
}

function openArtifact(entry) {
  current.value = { id: entry.id, title: entry.title, size_bytes: entry.size_bytes }
  previewKey.value += 1
  historyOpen.value = false
}

async function removeArtifact(entry) {
  // 抽屉里一行一个「×」，一点就没了 —— 与问答历史那边一致：先问一句
  if (!window.confirm(`删掉「${entry.title}」这份学习页？删了就找不回来了。`)) return
  try {
    await api.deleteHtml(entry.id)
    historyItems.value = historyItems.value.filter((h) => h.id !== entry.id)
    historyTotal.value = Math.max(0, historyTotal.value - 1)
    if (current.value?.id === entry.id) current.value = null
    histPicked.value = histPicked.value.filter((id) => id !== entry.id)
    toast.ok('已删除这份学习页')
  } catch (err) {
    toast.error(friendlyMessage(err))
  }
}

/* ── 历史里的批量操作（2026-12-11）──
 * 删除与下载各一次请求，与知识库列表同一套纪律：
 * 没删成的留在勾选里（成功的剔掉），下载走 <a download>（外壳 deny 同源 window.open）。 */
const histPicked = ref([])
const bulkBusy = ref(false)
const bulkConfirm = ref(false)

function toggleHistPick(id) {
  histPicked.value = histPicked.value.includes(id)
    ? histPicked.value.filter((x) => x !== id)
    : [...histPicked.value, id]
}

function bulkDownload() {
  if (!histPicked.value.length || bulkBusy.value) return
  const link = document.createElement('a')
  link.href = api.htmlBulkFileUrl(histPicked.value)
  link.download = ''
  document.body.appendChild(link)
  link.click()
  link.remove()
  toast.ok(`正在把 ${histPicked.value.length} 份学习页打包下载`)
}

async function bulkRemove() {
  bulkConfirm.value = false
  if (!histPicked.value.length || bulkBusy.value) return
  bulkBusy.value = true
  const ids = [...histPicked.value]
  try {
    const res = await api.bulkDeleteHtml(ids)
    const gone = new Set(res.deleted || [])
    historyItems.value = historyItems.value.filter((h) => !gone.has(h.id))
    historyTotal.value = Math.max(0, historyTotal.value - gone.size)
    // 当前预览的那份被删掉时得撤下来，否则右侧 iframe 指着一个已经 404 的地址
    if (current.value && gone.has(current.value.id)) current.value = null
    histPicked.value = ids.filter((id) => !gone.has(id))
    toast.ok(`已删除 ${gone.size} 份学习页`)
    if (histPicked.value.length) toast.info(`还有 ${histPicked.value.length} 份没删成，留在勾选里`)
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    bulkBusy.value = false
  }
}

function download() {
  if (!current.value) return
  window.open(api.htmlDownloadUrl(current.value.id), '_blank')
}

function onSearch() {
  loadItems()
}

onMounted(() => {
  loadItems()
  loadHistory()
})
</script>

<template>
  <div class="html-page" :class="{ 'with-drawer': historyOpen, 'is-picker-open': pickerOpen }">
    <PageHeader
      title="学习页"
      sub="把几条内容装订成一份离线 HTML"
      icon="export"
    >
      <Button
        class="hist-btn"
        :class="{ 'is-on': historyOpen }"
        size="sm"
        variant="ghost"
        icon="clock"
        @click="toggleHistory"
      >
        历史
        <Badge v-if="historyTotal" tone="neutral">{{ historyTotal }}</Badge>
      </Button>
    </PageHeader>

    <div class="html-body">
      <!-- 手机档：选择器默认收着，这一行说明「已选几条」并给出展开入口 -->
      <div v-if="isMobile" class="m-pick-bar">
        <button
          class="m-pick-btn"
          type="button"
          :aria-expanded="pickerOpen"
          aria-label="内容选择"
          @click="pickerOpen = !pickerOpen"
        >
          <Icon name="filter" :size="16" />
          <span>选内容</span>
          <span v-if="pickedCount" class="m-pick-count">{{ pickedCount }}</span>
          <Icon :name="pickerOpen ? 'chevron-down' : 'chevron-right'" :size="14" />
        </button>
        <span class="m-pick-hint">
          {{ pickedCount ? `已选 ${pickedCount} 条` : '还没选内容' }}
        </span>
      </div>

      <SidePanel target="picker" class="picker" rail title="内容选择">
        <div class="picker-body">
          <div class="picker-head">
            <div class="panel-bar">
              <span class="panel-name">内容选择</span>
              <RailToggle target="picker" />
            </div>
            <input
              v-model="keyword"
              class="input picker-search"
              type="search"
              placeholder="搜标题…"
              @keydown.enter="onSearch"
            />
            <div class="picker-meta">
              <span>已选 {{ pickedCount }} 条</span>
              <button v-if="pickedCount" class="link-btn" type="button" @click="clearPicked">
                清空
              </button>
            </div>
          </div>

          <!-- 内容还没到时先铺六行：勾选框 + 标题条 + 分类条，与 .pick-row 同一套排布。
               等一下就要在这里勾选，灰条直接长成「可勾选的行」，比一句「加载中…」更像这一栏该有的样子 -->
          <ul v-if="loading" class="picker-list" role="status" aria-label="正在加载内容">
            <li v-for="i in 6" :key="i" class="pick-row sk-row">
              <Skeleton variant="text" width="15px" height="15px" :index="i" />
              <Skeleton variant="text" :width="`${56 + (i % 3) * 12}%`" :index="i" />
              <Skeleton variant="text" width="40px" height="10px" :index="i" />
            </li>
          </ul>
          <ul v-else-if="!listError" class="picker-list">
            <li v-if="!items.length" class="picker-empty">
              <!-- 搜了词却没结果时不能说「还没有内容」：库里可能有一堆，
                   只是标题里没这个词（这个框只搜标题） -->
              <span v-if="keyword">标题里没有「{{ keyword }}」。换个词，或者<button class="link-btn" type="button" @click="router.push('/ask')">去检索正文</button></span>
              <span v-else>还没有内容。先采一条，这里就能选了。</span>
              <!-- 空态只说"先去采集"却不给按钮，用户得自己回顶栏找 —— 采集面板本来就是全局的 -->
              <Button v-if="!keyword" size="sm" icon="plus" @click="openPaste()">采集内容</Button>
            </li>
            <template v-else>
              <li v-for="item in items" :key="item.id">
                <!-- 勾选顺序就是成页顺序：序号直接长在勾选框里（勾上 = 变成第几个），
                     比在预览上方再列一串标题省两行，也不用「将按此顺序成页」那句话 -->
                <label class="pick-row" :class="{ on: picked.includes(item.id) }">
                  <input
                    class="pick-native"
                    type="checkbox"
                    :checked="picked.includes(item.id)"
                    @change="toggle(item.id)"
                  />
                  <span class="pick-box" aria-hidden="true">
                    {{ picked.includes(item.id) ? picked.indexOf(item.id) + 1 : '' }}
                  </span>
                  <span class="pick-title">{{ item.title }}</span>
                  <span class="pick-tag">{{ item.category || '未分类' }}</span>
                </label>
              </li>
            </template>
          </ul>
          <p v-else class="picker-empty">{{ listError }}</p>
          <p v-if="!loading && !listError && total > items.length" class="picker-more">
            仅显示前 {{ items.length }} / {{ total }} 条
          </p>
        </div>

        <template #rail>
          <RailToggle target="picker" />
          <span v-if="pickedCount" class="rail-count" :title="`已选 ${pickedCount} 条`">
            {{ pickedCount }}
          </span>
          <span class="rail-label">内容选择</span>
        </template>
      </SidePanel>

      <section class="stage">
        <div class="stage-bar">
          <input
            v-model="title"
            class="input stage-title"
            type="text"
            maxlength="40"
            placeholder="标题（留空用第一条的标题）"
          />
          <div class="stage-actions">
            <Button v-if="current" size="sm" @click="download">下载 HTML</Button>
            <Button
              variant="primary"
              size="sm"
              :disabled="!canGenerate"
              :title="regenerating ? '按当前勾选再生成一份；上一份会留在历史里' : ''"
              @click="generate"
            >
              {{ generateLabel }}
            </Button>
          </div>
        </div>

        <div v-if="current" class="stage-frame-wrap">
          <div class="frame-head">
            <span class="frame-title">{{ current.title }}</span>
            <span class="frame-meta">
              {{ fileSize(current.size_bytes) }} · 单文件 · 可打印
            </span>
          </div>
          <div class="stage-frame-clip">
            <iframe
              :key="previewKey"
              class="stage-frame"
              :src="previewSrc"
              sandbox="allow-same-origin"
              title="学习页预览"
            />
          </div>
        </div>
        <div v-else class="stage-empty state">
          <Icon name="export" :size="28" class="state-icon" />
          <p class="state-title">还没有生成</p>
          <p>{{ isMobile ? '点「选内容」勾几条，再点「生成学习页」' : '在左侧勾选内容，再点「生成学习页」' }}</p>
        </div>
      </section>
    </div>

    <!-- 历史抽屉：与问答页同一个组件（ui/SideDrawer.vue），标题、条数、行间距、
         骨架、空态都共用一套，不再各写一份 -->
    <SideDrawer
      :open="historyOpen"
      title="已生成的学习页"
      :total="historyTotal"
      :items="historyItems"
      :loading="historyLoading"
      :error="historyError"
      empty="还没有生成过学习页"
      del-title="删除这份学习页"
      selectable
      :picked="histPicked"
      @close="historyOpen = false"
      @open="openArtifact"
      @remove="removeArtifact"
      @pick="toggleHistPick"
    >
      <template #bulk>
        <BulkTray
          v-if="histPicked.length"
          :count="histPicked.length"
          unit="份"
          :busy="bulkBusy"
          @cancel="histPicked = []"
        >
          <template #default="{ busy }">
            <Button variant="ghost" size="sm" icon="export" :disabled="busy" @click="bulkDownload">
              打包下载
            </Button>
            <Button
              variant="ghost"
              size="sm"
              icon="trash"
              class="bulk-danger"
              :disabled="busy"
              @click="bulkConfirm = true"
            >
              {{ busy ? '删除中…' : '删除' }}
            </Button>
          </template>
        </BulkTray>
      </template>
      <template #meta="{ item }">
        {{ shortTime(item.created_at) }} · {{ item.item_count }} 条 ·
        {{ fileSize(item.size_bytes) }}
      </template>
    </SideDrawer>

    <Dialog :open="bulkConfirm" title="删除选中的学习页？" size="sm" @close="bulkConfirm = false">
      <p class="bulk-text">
        这 {{ histPicked.length }} 份学习页会一起删掉，<b>不能恢复</b>。
        内容本身还在知识库里，需要时能重新生成。
      </p>
      <template #footer>
        <Button @click="bulkConfirm = false">取消</Button>
        <Button variant="danger" icon="trash" data-autofocus @click="bulkRemove">删除</Button>
      </template>
    </Dialog>
  </div>
</template>

<style scoped>
.html-page {
  position: relative;
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  padding: var(--space-4) var(--space-6) var(--space-4);
  background: var(--c-bg-0);
  /* 与问答页同一节奏：抽屉出场时内容列同时滑开 140ms（与抽屉的淡入同一时长），
     而不是瞬间跳到让位后的宽度。两页抽屉是同一个组件、同一段淡入，差别只剩这一条 ——
     少了它，学习页的历史看起来像「闪出来」，问答页才是「切出来」（2026-12-06 统一）。 */
  transition: padding-right var(--dur-overlay) var(--ease-out);
}

.html-body {
  flex: 1;
  min-height: 0;
  display: grid;
  /* T7.3：选择器接入 SidePanel，宽度归 useLayout（可拖可记），收起留 44px 窄条 */
  grid-template-columns: var(--w-picker) minmax(0, 1fr);
  gap: var(--space-4);
  margin-top: var(--space-4);
  /* 收起/展开与知识库左栏同一节奏（180ms）；拖动中由 body.is-resizing 关掉，
     否则指针和边界之间会有延迟，像在拉橡皮筋 */
  transition: grid-template-columns var(--dur-enter) ease;
}

body.is-resizing .html-body {
  transition: none;
}

/* 边框与底色由 SidePanel 给，这里只管内部排列 */
.picker-body {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.rail-count {
  margin-top: var(--space-2);
  min-width: 20px;
  padding: 0 4px;
  border-radius: 999px;
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
  font-size: 11px;
  line-height: 18px;
  text-align: center;
  font-variant-numeric: tabular-nums;
}

.picker-head {
  padding: var(--space-3);
  border-bottom: 1px solid var(--c-border);
}

.picker-search {
  width: 100%;
}

.picker-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-top: var(--space-2);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.picker-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  margin: 0;
  padding: var(--space-2);
  list-style: none;
}

.pick-row {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-2);
  border-radius: var(--radius-sm);
  font-size: var(--fs-sm);
  cursor: pointer;
}

.pick-row:hover {
  background: var(--c-bg-2);
}

.pick-row.on {
  background: var(--c-primary-soft);
}

.pick-title {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--c-text-1);
}

/* 骨架行：第二根灰条吃掉剩余宽度（真实行由 .pick-title 的 flex:1 撑开），
   勾选框位置与真实行同为 15px */
.pick-row.sk-row > :nth-child(2) {
  flex: 1;
}

.pick-tag {
  flex: none;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.picker-empty,
.picker-more {
  margin: 0;
  padding: var(--space-3);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

/* ── 抽屉里的批量删除确认 ── */
.bulk-text {
  margin: 0;
  font-size: var(--fs-sm);
  line-height: 1.6;
  color: var(--c-text-2);
}

/* 删除是唯一的破坏性动作：默认就带颜色（与知识库列表那条批量条同一做法） */
.bulk-danger {
  color: var(--c-danger-ink);
}

/* 空态里的「＋ 采集内容」：跟说明句分两行，别挤成一句话 */
.picker-empty .btn {
  display: block;
  margin-top: var(--space-2);
}

.picker-more {
  border-top: 1px solid var(--c-border);
}

.stage {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.stage-bar {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

/* 输入框只到 520px：它原本 flex:1 撑满整行，成为这一页最宽、最亮的东西 ——
   而它只是「填个标题（可留空）」的次要字段，真正的主按钮被推到 770px 之外。
   收紧之后按钮紧跟着它作用的对象，视线不必横穿整屏去配对。 */
.stage-title {
  flex: 1;
  max-width: 520px;
}

.stage-actions {
  display: flex;
  gap: var(--space-2);
  flex: none;
}

/* 勾选框自己就是序号：勾上之后框里显示这是第几条 */
.pick-native {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
  pointer-events: none;
}

.pick-box {
  flex: none;
  display: grid;
  place-items: center;
  width: 16px;
  height: 16px;
  border: 1px solid var(--c-border);
  border-radius: 3px;
  background: var(--c-bg-1);
  font-size: 10px;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
  color: var(--c-on-primary);
  line-height: 1;
}

/* 原生 checkbox 被视觉上藏掉了（1px + 透明），但键盘仍然 Tab 得到：
   焦点环必须落在整行上，否则键盘用户只看到「有个看不见的东西在动」 */
.pick-row:has(.pick-native:focus-visible) {
  box-shadow: var(--focus-ring);
}

/* 选中态要一眼看出来：浅底 + 细字在 16px 的框里读不出「已勾上」 */
.pick-row .pick-box {
  transition:
    background var(--dur-fast) var(--ease-out),
    border-color var(--dur-fast) var(--ease-out);
}

.pick-row.on .pick-box {
  border-color: var(--c-primary);
  background: var(--c-primary);
}

.pick-native:focus-visible + .pick-box {
  outline: 2px solid var(--c-primary);
  outline-offset: 1px;
}

.stage-frame-wrap {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  margin-top: var(--space-3);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-bg-1);
  overflow: hidden;
}

.frame-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-bottom: 1px solid var(--c-border);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.frame-title {
  color: var(--c-text-2);
  font-size: var(--fs-sm);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.frame-meta {
  flex: none;
}

/* 学习页固定浅色排版（导出/打印友好），深色界面里给它一圈「桌面」，
   让白底看起来是刻意的一张纸，而不是没加载完的空白 */
.stage-frame-clip {
  flex: 1;
  min-height: 0;
  display: flex;
  padding: var(--space-3);
  background: var(--c-bg-2);
}

.stage-frame {
  flex: 1;
  min-height: 0;
  width: 100%;
  border: none;
  border-radius: var(--radius-sm);
  background: var(--c-page);
  box-shadow: var(--shadow-md);
}

.stage-empty {
  flex: 1;
  margin-top: var(--space-3);
  border: 1px dashed var(--c-border);
  border-radius: var(--radius-md);
  /* 垂直居中：原来贴顶，虚线框下面空出一大片（框是被 flex 撑满的） */
  justify-content: center;
}

/* ── 手机档 ──
   选择器 280 + 预览 在 390 宽下会把预览压成一条缝，而这一页的主角恰恰是预览。
   改成上下：选择器是一块可收展的面板（默认收着），预览吃掉剩下的高度。 */
@media (max-width: 899px) {
  .html-page {
    padding: var(--space-2) var(--space-3) var(--space-2);
  }

  /* 手机档：页头只留「学习页」与「历史」，说明句让给下面的选择器、标题与预览 */
  .html-page :deep(.u-ph-sub) {
    display: none;
  }

  .html-body {
    display: flex;
    flex-direction: column;
    gap: var(--space-2);
    margin-top: var(--space-2);
  }

  .m-pick-bar {
    flex: none;
    display: flex;
    align-items: center;
    gap: var(--space-2);
    min-width: 0;
  }

  .m-pick-btn {
    flex: none;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    min-height: 34px;
    padding: 0 var(--space-3);
    border: 1px solid var(--c-border);
    border-radius: 999px;
    background: var(--c-bg-1);
    color: var(--c-text-1);
    font-family: var(--font-ui);
    font-size: var(--fs-sm);
    font-weight: 500;
    white-space: nowrap;
  }

  .m-pick-btn:active {
    background: var(--c-bg-2);
  }

  .m-pick-count {
    min-width: 18px;
    padding: 0 5px;
    border-radius: 999px;
    background: var(--c-primary);
    color: var(--c-on-primary);
    font-size: 11px;
    line-height: 16px;
    text-align: center;
    font-variant-numeric: tabular-nums;
  }

  .m-pick-hint {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: var(--fs-xs);
    color: var(--c-text-3);
  }

  .html-page .picker {
    display: none;
  }

  .html-page.is-picker-open .picker {
    display: flex;
    flex: 0 0 auto;
    max-height: 48vh;
    border: 1px solid var(--c-border);
    border-radius: var(--radius-md);
  }

  /* 收起成窄条的按钮在手机上没有对应的窄条 */
  .html-page .picker :deep(.rail-toggle) {
    display: none;
  }

  /* 标题 + 两个按钮在 390 宽下排不进一行：标题单独一行，按钮在下一行靠右 */
  .stage-bar {
    flex-wrap: wrap;
    gap: var(--space-2);
  }

  .stage-title {
    flex: 1 1 100%;
    max-width: none;
  }

  .stage-actions {
    margin-left: auto;
  }

  /* 手机上 .html-body 从栅格变成竖排 flex：`.stage` 不再被网格撑满，
     预览框只占内容高度，下面留出一大片空背景（看起来像页面没渲染完）。
     这里让它吃掉剩下的高度，预览就在框里滚 —— 高度是算出来的，不是写死的。 */
  .stage {
    flex: 1;
    min-height: 0;
  }

  .stage-frame-clip {
    padding: var(--space-2);
  }

  /* 预览是一张 A4 比例的纸，手机上按屏宽缩放就好，别给它固定高度 */
  .stage-frame-wrap {
    margin-top: var(--space-2);
  }
}

/* 抽屉是浮层，会盖住页面右侧 —— 那里有「历史」按钮本身和「下载 HTML」，
   都是要点的东西。宽窗下整页让出抽屉的宽度（问答页同一做法），
   让位的是预览那一栏，选择器宽度不变；窄窗放不下，就让它盖上去 */
@media (min-width: 1100px) {
  .html-page.with-drawer {
    padding-right: calc(var(--space-6) + min(420px, 40vw));
  }
}

</style>
