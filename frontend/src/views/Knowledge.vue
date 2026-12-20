<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import CategoryTree from '../components/CategoryTree.vue'
import ItemDetail from '../components/ItemDetail.vue'
import ItemList from '../components/ItemList.vue'
import TodayBar from '../components/TodayBar.vue'
import Button from '../ui/SpringButton.vue'
import Dialog from '../ui/Dialog.vue'
import Icon from '../ui/Icon.vue'
import { api, friendlyMessage } from '../api/client'
import { useLayout } from '../composables/useLayout'
import { useMobile } from '../composables/useMobile'
import { useToast } from '../composables/useToast'
import { useToday } from '../composables/useToday'
import { useUi } from '../composables/useUi'
import { clearDraft } from '../utils/noteDraft'
import { forgetItemScroll } from '../utils/scrollMemory'

const toast = useToast()
const route = useRoute()
const router = useRouter()
const { refreshTick, editorDirty, focusItemId, openPaste } = useUi()
// 2-1：今日条的数字与本页同源，一起刷；否则采集/整理完顶部还停在旧数字
const { loadToday } = useToday()
// T7.2：列表收起后顶栏按钮负责叫回来；窗口 < 1000 时选完条目自动收（浮层会让出屏占）
// v0.7：sidebar.collapsed 就是筛选抽屉的开合（Ctrl+B 仍走 toggle('sidebar')）
const { collapse, expand, state: layoutState, isCollapsed: isPanelCollapsed } = useLayout()
// 手机档：三栏改单栏，详情盖在列表上，筛选变成抽屉
const isMobile = useMobile()

const PAGE_SIZE = 50

// 分类树与状态计数一律来自后端聚合（GET /api/knowledge/categories），
// 不再拿最近 N 条自己数——那样条目破百后计数就偏低（M1 已知限制已消）。
const tree = ref({ categories: [], counts: { total: 0, pending: 0, organizing: 0 } })
// T9.9：工作区是左栏最上面那段；计数用后端给的 item_count / none_count，前端不自己数
const workspaces = ref([])
const noneCount = ref(0)
const items = ref([])
const total = ref(0)

const treeLoading = ref(false)
const listLoading = ref(false)
const listError = ref('')

const selectedId = ref(null)
const detail = ref(null)
const detailLoading = ref(false)
// 同一条内容的后台刷新：内容留着，只在顶部走一条细线（H3）
const detailRefreshing = ref(false)
const detailError = ref('')

/**
 * 手机档的两个「现在看哪一屏」开关。
 *
 * `inDetail` 由 `selectedId` 推出来而不是单独一个布尔：桌面与手机共用同一份选中态，
 * 尺寸变化时不需要「把详情收起来」之类的同步动作 —— 宽了自动并排，窄了自动切屏。
 * `filterOpen` 只是那个抽屉，没有选中语义，所以单独立一个。
 */
const filterOpen = ref(false)
// 列表栏收起后，列表里的「收起/展开」按钮跟着消失 → 页面上另给一颗能展开回来的入口
const listCollapsed = computed(() => isPanelCollapsed('list'))
const inDetail = computed(() => isMobile.value && Boolean(selectedId.value))

function openFilters() {
  filterOpen.value = true
  expand('sidebar')
}

function closeFilters() {
  filterOpen.value = false
  collapse('sidebar')
}

/** Esc 关抽屉：焦点回到打开它的筛选按钮 */
function onFiltersKeydown(event) {
  if (event.key !== 'Escape' || !filterOpen.value) return
  closeFilters()
  if (!isMobile.value) document.querySelector('.list-filter-btn')?.focus()
}

/** 详情返回：只清选中，不重新拉列表 —— 列表数据一直在，退回去就是刚才那一屏 */
function closeDetail() {
  selectedId.value = null
  detail.value = null
  detailError.value = ''
}

// Ctrl+B / 展开按钮都改 sidebar.collapsed：展开 = 抽屉打开，收起 = 抽屉关闭。
// 这样快捷键、状态持久化与抽屉只有一份真相，不需要在页面里再挂一套键盘监听。
watch(
  () => layoutState.sidebar.collapsed,
  (collapsed) => {
    filterOpen.value = !collapsed
  }
)

// T7.2 空状态用：最近采集的 3 条。只在「没加筛选」的那次请求里更新，
// 这样筛到空的时候还能给出「点一条直接跳回去」的出口。
const recent = ref([])

const organizingAll = ref(false)
// 批量整理确认：一次会把当前筛选下所有待整理内容排进模型队列，先让用户看清条数
const organizeConfirmOpen = ref(false)
// 批量移入：勾中的 id 放在页面这一层，失败项要留下、成功项才剔除（H4）
const picked = ref([])
const moving = ref(null)
const deleting = ref(false)
// T7.1：状态快筛与分类/标签是叠加关系（三个条件一起进 WHERE）
// T9.9：工作区也是叠加的一维（'' = 全部 | 'none' = 未归类 | number = 某个工作区）
const filter = reactive({ category: '', tag: '', q: '', status: '', workspace_id: '' })

let busyTimer = null
let busyTicks = 0

const categories = computed(() => tree.value.categories || [])
const counts = computed(
  () => tree.value.counts || { total: 0, pending: 0, organizing: 0 }
)
const totalItems = computed(() => tree.value.counts?.total || 0)
// D-01：详情空态要区分"没选中"与"库里没内容"。只由**无筛选**的那次请求更新，
// 否则筛到空的时候 totalItems 收窄为 0，会把"筛不到"误判成"库是空的"。
const hasAnyItem = ref(true)
const pendingCount = computed(() => tree.value.counts?.pending || 0)
const isFiltered = computed(() =>
  Boolean(filter.category || filter.tag || filter.q || filter.status || filter.workspace_id !== '')
)

async function loadTree() {
  treeLoading.value = true
  try {
    // 带上当前筛选：分类树仍是全库，但状态计数收窄到当前范围（2026-11-10）
    tree.value = await api.categories({
      category: filter.category || undefined,
      tag: filter.tag || undefined,
      workspace_id: filter.workspace_id === '' ? undefined : filter.workspace_id,
    })
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    treeLoading.value = false
  }
}

// 连续搜索时旧请求可能比新请求晚回来：只认最后一次，别让旧结果盖掉新结果
let listSeq = 0

async function loadList() {
  const seq = ++listSeq
  listLoading.value = true
  listError.value = ''
  const unrefined = !(
    filter.category || filter.tag || filter.q || filter.status || filter.workspace_id !== ''
  )
  try {
    const data = await api.listItems({
      page_size: PAGE_SIZE,
      category: filter.category || undefined,
      tag: filter.tag || undefined,
      status: filter.status || undefined,
      q: filter.q || undefined,
      workspace_id: filter.workspace_id === '' ? undefined : filter.workspace_id,
    })
    if (seq !== listSeq) return
    items.value = data.items || []
    total.value = data.total || 0
    if (unrefined) {
      recent.value = items.value.slice(0, 3)
      hasAnyItem.value = total.value > 0
    }
  } catch (err) {
    if (seq !== listSeq) return
    listError.value = friendlyMessage(err)
    items.value = []
    total.value = 0
  } finally {
    if (seq === listSeq) listLoading.value = false
  }
}

/**
 * 一条内容不存在了：连同它留下的本地痕迹一起清掉。
 *
 * 草稿在 sessionStorage（`utils/noteDraft`），阅读位置在内存（`utils/scrollMemory`）。
 * 两处都是「按内容 id 认主」的，id 一旦被别的内容复用就会把旧稿/旧位置串过去。
 */
function dropLocalTraces(itemId) {
  clearDraft(itemId)
  forgetItemScroll(itemId)
}

/**
 * 拉详情。
 *
 * **同一条内容的后台刷新不许清屏**（H3）：详情区一旦切到骨架屏，整棵子树会被卸载 ——
 * 笔记编辑器连同未保存草稿一起没了，「已修改」标记也会被 `setEditorDirty(false)` 抹掉，
 * 之后切内容时那句「当前笔记还没保存」都不会再弹；PDF 还会因为 `:key` 重挂回第 1 页。
 * 而触发方只是整理轮询（每 2.5 s 一次）、采集新内容、批量移入这些**用户没点**的动作。
 * 所以：已有同一条 → 软刷新（保留内容 + 顶部细线）；换内容/从无到有 → 骨架屏。
 */
async function loadDetail(itemId) {
  if (!itemId) {
    detail.value = null
    return
  }
  const soft = detail.value?.id === itemId
  if (soft) detailRefreshing.value = true
  else detailLoading.value = true
  detailError.value = ''
  try {
    const next = await api.getItem(itemId)
    // 请求飞在路上时用户可能已经切到别的内容：旧请求的结果不许盖上去
    if (selectedId.value === itemId) detail.value = next
  } catch (err) {
    if (selectedId.value !== itemId) return
    // 内容被删（404）不能软着来：留着旧内容，用户会继续对着一条不存在的东西操作
    if (soft && err?.status !== 404) {
      toast.error(friendlyMessage(err))
    } else {
      // 一条内容不存在了，它留下的草稿和阅读位置也不会再有主人（H3 的清理时机第三处：前两处是
      // 保存成功、主动丢弃，都在 NoteEditor 里）。不清就会在会话里攒一堆看不见也删不掉的残稿，
      // 而且 id 被复用时会串到别的内容上。
      if (err?.status === 404) dropLocalTraces(itemId)
      detailError.value = friendlyMessage(err)
      detail.value = null
    }
  } finally {
    if (soft) detailRefreshing.value = false
    else detailLoading.value = false
  }
}

function scheduleIfBusy() {
  const busy =
    tree.value.counts?.organizing > 0 ||
    items.value.some((item) => item.status === 'organizing')
  if (!busy) {
    busyTicks = 0
    return
  }
  if (busyTimer || busyTicks >= 60) return
  busyTicks += 1
  busyTimer = setTimeout(() => {
    busyTimer = null
    refreshAll()
  }, 2500)
}

async function loadWorkspaces() {
  try {
    const data = await api.workspaces()
    workspaces.value = data.items || []
    noneCount.value = data.none_count || 0
  } catch (err) {
    toast.error(friendlyMessage(err))
  }
}

async function refreshAll() {
  await Promise.all([loadTree(), loadList(), loadWorkspaces(), loadToday()])
  if (selectedId.value) await loadDetail(selectedId.value)
  scheduleIfBusy()
}

function selectItem(itemId) {
  if (itemId === selectedId.value) return
  // 笔记改动按内容留成会话草稿（NoteEditor 负责），回来还能接着改 ——
  // 所以不再用 confirm 拦切换：拦住了也救不回任何东西，只是多一次点击
  if (editorDirty.value) toast.info('笔记改动留成草稿了，回到这条还能接着改')
  selectedId.value = itemId
  loadDetail(itemId)
  // < 1000px 时列表是浮层，选完就该让出屏占把详情露出来（M7 §3.3 第三档）
  if (window.innerWidth < 1000) collapse('list')
}

// 左栏一次操作可能连发两个事件（点「全部条目」= 清分类 + 清状态），
// 合并成一次请求，避免同一个动作打两遍列表接口
let loadQueued = false
function queueLoadList() {
  if (loadQueued) return
  loadQueued = true
  Promise.resolve().then(() => {
    loadQueued = false
    loadList()
  })
}

function onFilterSelect(payload) {
  filter.category = payload.category
  filter.tag = payload.tag
  queueLoadList()
  // 手机档：抽屉选完就收，否则用户点完分类还得自己把抽屉拉回去看列表
  if (isMobile.value) closeFilters()
}

function onStatus(next) {
  filter.status = next || ''
  queueLoadList()
  if (isMobile.value) closeFilters()
}

function onWorkspace(key) {
  // WorkspaceBar 的「全部」只清工作区这一维；要清全部用状态区的「全部内容」
  filter.workspace_id = key
  queueLoadList()
  if (isMobile.value) closeFilters()
}

function onSearch(keyword) {
  filter.q = keyword
  loadList()
}

// 分类 / 标签 / 工作区变了才需要重取计数（状态快筛不影响那三个数字）；分类树本身还是全库
watch(
  [() => filter.category, () => filter.tag, () => filter.workspace_id],
  () => loadTree()
)

function askOrganizePending() {
  if (organizingAll.value || !pendingCount.value) return
  organizeConfirmOpen.value = true
}

async function organizePending() {
  organizeConfirmOpen.value = false
  if (organizingAll.value) return
  organizingAll.value = true
  try {
    const result = await api.organizePending({
      category: filter.category || undefined,
      tag: filter.tag || undefined,
      workspace_id: filter.workspace_id === '' ? undefined : filter.workspace_id,
    })
    if (result.total) {
      toast.ok(`开始整理了，${result.total} 条排队中`)
      // 还在读字的那几条被跳过：不说清楚会让用户以为「点了没反应」
      if (result.skipped?.length) {
        toast.info(`${result.skipped.length} 条还在读字，读完再整理`)
      }
      await refreshAll()
    } else if (result.skipped?.length) {
      toast.info(`${result.skipped.length} 条还在读字，读完再整理`)
      await refreshAll()
    } else {
      toast.info('没有待整理的内容')
    }
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    organizingAll.value = false
  }
}

/**
 * 批量移入：列表勾选后点「移到」。逐条 PATCH —— 没有批量端点，几十条的规模不值得加一个。
 *
 * H4：三条纪律，缺一条用户就看不出成没成
 * ① 失败项留在勾选里（成功的剔掉），否则只能整批重来；
 * ② 完成前按钮保持禁用并显示「移到中 3/20」，否则会重复提交、同一批移两格；
 * ③ 汇总句必须给出成功数与第一个失败项的标题，别用一句通用 toast 把 19/1 吞掉。
 */
async function onMoveItems(payload) {
  const ids = payload.ids || []
  const target = payload.workspaceId === '' ? null : payload.workspaceId
  if (!ids.length || moving.value) return
  moving.value = { done: 0, total: ids.length }
  const results = await Promise.allSettled(
    ids.map((id) =>
      api.patchItem(id, { workspace_id: target }).finally(() => {
        moving.value.done += 1
      })
    )
  )
  const failed = ids.filter((_, index) => results[index].status === 'rejected')
  const okCount = ids.length - failed.length
  // 标题要在刷新前取：移走之后这一条可能已经不在当前筛选的列表里
  const hint = failed.length ? items.value.find((item) => item.id === failed[0])?.title || '' : ''
  picked.value = failed
  moving.value = null
  if (failed.length) {
    toast.error(`成功 ${okCount} 条，${failed.length} 条没移成${hint ? `（${hint}）` : ''}`)
  } else {
    toast.ok(target === null ? `已把 ${okCount} 条移到「未归类」` : `已移入 ${okCount} 条`)
  }
  await refreshAll()
}

/**
 * 批量下载：让浏览器/外壳去下载一个 zip 直链。
 *
 * 用 <a download> 而不是 window.open：桌面外壳的 setWindowOpenHandler 会把同源
 * window.open 一律 deny，点了不会有任何反应；而 <a download> 走下载通道，
 * Electron 会弹系统保存框，浏览器会存进「下载」目录。
 * 下载有没有开始这件事界面感知不到，所以只给一句「正在打包」——
 * 那句「已下载」是假的，文件可能还在写。
 */
function onBulkDownload(ids) {
  if (!ids.length) return
  const link = document.createElement('a')
  link.href = api.bulkFileUrl(ids)
  link.download = ''
  document.body.appendChild(link)
  link.click()
  link.remove()
  toast.ok(`正在把 ${ids.length} 条打包下载`)
}

/**
 * 批量删除：一次请求，服务端逐条删。
 *
 * 与移入同一套纪律：**没删成的留在勾选里**，成功的剔掉 —— 否则用户只能整批重来，
 * 而那几条已经没了。`missing`（另一处刚删过）算删掉，不该留在勾选里吓人。
 */
async function onBulkDelete(ids) {
  if (!ids.length || deleting.value) return
  deleting.value = true
  try {
    const res = await api.bulkDeleteItems(ids)
    const gone = new Set([...(res.deleted || []), ...(res.missing || [])])
    picked.value = picked.value.filter((id) => !gone.has(id))
    // 与单条删除（onDeleted）同一套收尾：草稿和阅读位置跟着走，
    // 正在看的那条要是被删了就先放开选中 —— 否则 refreshAll 会拿它再问一次，
    // 界面虽然会自己收掉，但控制台会多一条 404
    for (const id of gone) dropLocalTraces(id)
    if (gone.has(selectedId.value)) {
      selectedId.value = null
      detail.value = null
    }
    if (gone.size) toast.ok(`已删除 ${gone.size} 条`)
    if (picked.value.length) toast.error(`还有 ${picked.value.length} 条没删成，留在勾选里了`)
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    deleting.value = false
    await refreshAll()
  }
}

/** 详情里的下拉：只改这一条，不刷新整个列表（列表那条的工区标签要跟着变，所以还是刷） */
async function onMoveOne(payload) {
  try {
    await api.patchItem(payload.id, { workspace_id: payload.workspaceId })
    await refreshAll()
  } catch (err) {
    toast.error(friendlyMessage(err))
  }
}

async function onDetailRefresh(itemId) {  await refreshAll()
  if (itemId) await loadDetail(itemId)
}

function onDeleted(itemId) {
  dropLocalTraces(itemId)
  if (selectedId.value === itemId) {
    selectedId.value = null
    detail.value = null
  }
  refreshAll()
}

watch(refreshTick, () => {
  refreshAll()
})

/** 采集完成点「去看看」：跳过来时可能还带着筛选条件，条目不在当前列表里就看不到它，
 *  所以先清筛选再选中（清完列表必然包含最新入库的那条）。 */
async function focusOnItem(itemId) {
  if (filter.category || filter.tag || filter.q || filter.status || filter.workspace_id !== '') {
    filter.category = ''
    filter.tag = ''
    filter.q = ''
    filter.status = ''
    filter.workspace_id = ''
    // 计数由上面的 watch 重取（清空筛选后回到全库口径），这里只等列表
    await loadList()
  }
  selectItem(itemId)
}

watch(focusItemId, (itemId) => {
  if (!itemId) return
  focusItemId.value = null          // 消费掉，避免重复触发
  focusOnItem(itemId)
})

/**
 * 进来时接住外面带过来的筛选（M1）：「今日」条的「待整理 12」、仪表盘的「今日待整理」
 * 都落到 `/?status=pending`，而不是落在一个未筛选的首页上。
 *
 * 用完立刻把 query 清掉：否则用户手动清掉筛选后再刷新，旧条件又从地址栏回来，
 * 看起来像「清不掉」。清的时候不新增历史（replace）。
 */
function applyRouteQuery() {
  const query = route.query || {}
  let used = false
  if (typeof query.status === 'string' && ['pending', 'organizing', 'ready', 'failed'].includes(query.status)) {
    filter.status = query.status
    used = true
  }
  if (typeof query.q === 'string') {
    filter.q = query.q
    used = true
  }
  if (typeof query.category === 'string') {
    filter.category = query.category
    used = true
  }
  if (typeof query.workspace === 'string') {
    filter.workspace_id = query.workspace
    used = true
  }
  if (used) router.replace({ path: route.path, query: {} })
  return used
}

// 「今日」条就在本页顶部：从 `/` 点到 `/?status=pending` 是同一个路由，
// 组件不会重新挂载 → 只靠 onMounted 那次读不到新条件，数字看起来「点了没反应」。
// 筛选是显式重载的（`queueLoadList`），所以这里必须自己叫一次，不然条件变了列表没变。
watch(() => route.query, () => {
  if (applyRouteQuery()) {
    queueLoadList()
    loadTree()
  }
})

// 手机档阅读详情是一屏专注（画板 06）：隐藏全局顶栏与底部五格导航
watch(
  inDetail,
  (open) => {
    if (typeof document === 'undefined') return
    document.body.classList.toggle('in-mobile-detail', Boolean(open))
  },
  { immediate: true }
)

onMounted(async () => {
  // 抽屉默认收起（老版本存过「左栏展开」的也在这里归位）
  if (!layoutState.sidebar.collapsed) collapse('sidebar')
  filterOpen.value = false
  window.addEventListener('keydown', onFiltersKeydown)
  applyRouteQuery()
  await refreshAll()
  // 从「任务」页跳过来时组件刚挂载，watch 注册前值就已写入，这里补一次
  if (focusItemId.value) {
    const itemId = focusItemId.value
    focusItemId.value = null
    await focusOnItem(itemId)
  }
})

onBeforeUnmount(() => {
  if (typeof document !== 'undefined') document.body.classList.remove('in-mobile-detail')
  if (busyTimer) clearTimeout(busyTimer)
  busyTimer = null
  window.removeEventListener('keydown', onFiltersKeydown)
})
</script>

<template>
  <div
    class="knowledge-page"
    :class="{ 'is-detail': inDetail, 'is-filter-open': filterOpen }"
  >
    <!-- 手机档：今日条在列表上方通栏（画板 06）；桌面档它收进列表列页头（画板 10） -->
    <TodayBar v-if="isMobile" />

    <div class="workspace">
      <!-- 抽屉的遮罩：点它关掉。放在 .workspace 里而不是页面根上，
           这样它只盖住列表/详情，不会把今日条和工具条也压暗。
           包 `<Transition>` 是为了关的时候也淡出 180ms：早先是 `v-if` + 入场 keyframes，
           节点在关闭同一帧被摘掉，抽屉还要滑 180ms —— 最后那段是「没有遮罩的抽屉」在滑。 -->
      <Transition name="m-scrim">
        <button
          v-if="filterOpen"
          class="m-scrim kb-scrim"
          type="button"
          aria-label="关闭筛选"
          @click="closeFilters"
        />
      </Transition>

      <!-- 列表栏收起后（Ctrl+Shift+B），列表里的按钮跟着不可见 —— 在详情列左上角给一颗可见入口 -->
      <button
        v-if="!isMobile && listCollapsed"
        class="kb-list-reopen"
        type="button"
        title="展开列表（Ctrl+Shift+B）"
        aria-label="展开列表"
        @click="expand('list')"
      >
        <Icon name="panel-list" :size="16" />
        <span>展开列表</span>
      </button>

      <!-- 手机档收起时分类树只是被 translateX 推到屏幕外，仍在文档里 ——
           读屏能一路读到屏幕外的分类树，Tab 键也会跳进去 22 次。
           `inert` + `aria-hidden` 把它从两棵树里同时摘掉（与底栏 `:inert="tucked"` 同一做法）。
           桌面档这颗分类树是常驻可见的，不能加。 -->
      <CategoryTree
        id="kb-filters"
        class="kb-filters"
        :categories="categories"
        :workspaces="workspaces"
        :active-workspace="filter.workspace_id"
        :none-count="noneCount"
        :total="totalItems"
        :counts="counts"
        :active="{ category: filter.category, tag: filter.tag }"
        :status="filter.status"
        :loading="treeLoading"
        :inert="!filterOpen ? true : undefined"
        :aria-hidden="!filterOpen ? 'true' : undefined"
        @select="onFilterSelect"
        @status="onStatus"
        @workspace="onWorkspace"
        @workspaces-changed="refreshAll"
        @ingest="openPaste"
        :result-total="total"
        @close="closeFilters"
      />

      <ItemList
        :items="items"
        :total="total"
        :status="filter.status"
        :counts="counts"
        :loading="listLoading"
        :error="listError"
        :active-id="selectedId"
        :q="filter.q"
        :pending-count="pendingCount"
        :organizing="organizingAll"
        :filtered="isFiltered"
        :filters-open="filterOpen"
        :recent="recent"
        :workspaces="workspaces"
        :moving="moving"
        :deleting="deleting"
        v-model:picked="picked"
        @select="selectItem"
        @move="onMoveItems"
        @download="onBulkDownload"
        @delete="onBulkDelete"
        @search="onSearch"
        @retry="loadList"
        @organize-pending="askOrganizePending"
        @select-recent="focusOnItem"
        @create="openPaste"
        @open-search="router.push('/ask')"
        @open-filters="openFilters"
        @status="onStatus"
      >
        <template v-if="!isMobile" #header>
          <TodayBar class="kb-today" />
        </template>
      </ItemList>

      <!-- 详情包一层：手机档在它上面加一条「返回列表」，桌面档这层是透明的，
           栅格列仍然是第三列，宽度行为不变 -->
      <div class="detail-col">
        <div v-if="isMobile" class="m-detail-bar">
          <button class="m-back" type="button" aria-label="返回内容列表" @click="closeDetail">
            <Icon name="arrow-left" :size="18" />
            <span>列表</span>
          </button>
        </div>

        <ItemDetail
          :item="detail"
          :loading="detailLoading"
          :refreshing="detailRefreshing"
          :error="detailError"
          :has-items="hasAnyItem"
          :workspaces="workspaces"
          @refresh="onDetailRefresh"
          @move="onMoveOne"
          @deleted="onDeleted"
          @create="openPaste"
        />
      </div>
    </div>

    <Dialog
      :open="organizeConfirmOpen"
      title="开始整理这些内容？"
      size="sm"
      @close="organizeConfirmOpen = false"
    >
      <p class="organize-confirm">
        会把当前筛选下的 <b>{{ pendingCount }}</b> 条内容交给模型逐条整理，生成标题、摘要、笔记和要点；
        每条大约几秒到十几秒，期间可以继续看别的内容，进度在「任务」里看。
      </p>
      <template #footer>
        <Button @click="organizeConfirmOpen = false">取消</Button>
        <Button variant="primary" icon="refresh" data-autofocus @click="organizePending">
          开始整理 {{ pendingCount }} 条
        </Button>
      </template>
    </Dialog>
  </div>
</template>

<style scoped>
/* 页面从「一个 .workspace」变成「今日条 + .workspace」，外壳只负责把剩余高度给 workspace */
.knowledge-page {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

/* 桌面档：详情栏只是一层直通的壳，不能改变栅格列的行为。
   2026-12-11：这一列同时是容器 —— 详情页要按**自己的宽度**（而不是视口）决定
   「总体概览」放右侧一栏还是回到正文上方：960–999 列表是浮层、详情很宽，
   1000–1279 列表归位后详情只有 449 宽，同一段视口媒体查询分不开这两件事。 */
.detail-col {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
  container-type: inline-size;
  container-name: detailcol;
}

/* ── 桌面档（≥900）：筛选不再是栅格第一列 ──
   workspace 只剩「列表 + 正文」两列；筛选从左侧抽屉滑出（fixed，不占列）。
   900–999 时列表仍是浮层（app.css 的 <1000 规则），但左边不再有侧栏，起点改为 0。 */
@media (min-width: 900px) {
  .knowledge-page .workspace {
    grid-template-columns: var(--w-list) minmax(0, 1fr);
  }

  .knowledge-page :deep(.kb-filters) {
    position: fixed;
    top: 0;
    bottom: 0;
    /* 桌面导航轨 64px 留在外面：抽屉从轨右边滑出，不盖住一级导航 */
    left: 64px;
    z-index: 46;
    /* 宽度跟 useLayout 的 --w-sidebar 走：抽屉也能拖宽并记住（默认 232） */
    width: min(var(--w-sidebar), 86vw);
    border-right: 1px solid var(--c-border);
    box-shadow: var(--shadow-md);
    transform: translateX(-102%);
    visibility: hidden;
    transition:
      transform var(--dur-enter) var(--ease-out),
      visibility 0s linear var(--dur-enter);
  }

  .knowledge-page.is-filter-open :deep(.kb-filters) {
    transform: none;
    visibility: visible;
    transition:
      transform var(--dur-enter) var(--ease-out),
      visibility 0s;
  }

  .kb-scrim {
    position: fixed;
    top: var(--h-topbar);
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 45;
    border: 0;
    padding: 0;
    background: var(--overlay-scrim-soft);
    transition: opacity var(--dur-enter) var(--ease-out);
  }

  .kb-scrim.m-scrim-enter-from,
  .kb-scrim.m-scrim-leave-to {
    opacity: 0;
  }
}

@media (min-width: 900px) and (max-width: 999px) {
  /* 这一档列表仍是浮层（app.css 的 <1000 规则）：栅格只剩详情一列，别让 absolute 列表占掉第一列 */
  .knowledge-page .workspace {
    grid-template-columns: minmax(0, 1fr);
  }

  .knowledge-page :deep(.workspace > .list-panel) {
    left: 0;
  }
}

/* 手机档专用件在桌面不占位 */
.m-kb-bar,
.m-detail-bar {
  display: none;
}

@media (prefers-reduced-motion: reduce) {
  .knowledge-page :deep(.kb-filters),
  .kb-scrim {
    transition: none;
  }
}

@media (max-width: 899px) {
  /* ── 工具条 ── */
  .m-kb-bar {
    flex: none;
    display: flex;
    align-items: center;
    gap: var(--space-2);
    padding: var(--space-2) var(--space-3);
    border-bottom: 1px solid var(--c-border);
    background: var(--c-bg-0);
  }

  .m-kb-btn {
    position: relative;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    min-height: 44px;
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

  .m-kb-btn:active {
    background: var(--c-bg-2);
  }

  .m-kb-btn-primary {
    margin-left: auto;
    border-color: var(--c-primary);
    background: var(--c-primary);
    color: var(--c-on-primary);
  }

  .m-kb-btn-primary:active {
    background: var(--c-primary-hover);
  }

  /* 有筛选在生效时按钮上点一个主色圆点：手机上抽屉是关着的，
     用户看不到左栏的选中态，得有个「现在不是全库」的痕迹 */
  .m-kb-dot {
    position: absolute;
    top: 4px;
    right: 4px;
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--c-primary);
  }

  .m-kb-count {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: var(--fs-xs);
    color: var(--c-text-3);
    font-variant-numeric: tabular-nums;
  }

  /* ── 详情顶部返回条 ── */
  .m-detail-bar {
    flex: none;
    display: flex;
    align-items: center;
    gap: var(--space-2);
    min-height: 48px;
    padding: 0 var(--space-2);
    border-bottom: 1px solid var(--c-border);
    background: var(--c-bg-0);
  }

  .m-back {
    display: inline-flex;
    align-items: center;
    gap: var(--space-1);
    min-height: 44px;
    padding: 0 var(--space-2);
    border: 0;
    border-radius: var(--radius-sm);
    background: transparent;
    color: var(--c-text-2);
    font-family: var(--font-ui);
    font-size: var(--fs-sm);
  }

  .m-back:active {
    background: var(--c-bg-2);
  }
}

/* ── 画板 10：列表列里的今日胶囊（画板里胶囊嵌在列表列页头内）── */
.kb-today {
  padding: 0;
}

.kb-today :deep(.today-pill) {
  width: 100%;
  border-radius: 14px;
}

/* 列表栏收起后：详情列左上角的「展开列表」 */
.kb-list-reopen {
  position: absolute;
  left: var(--space-4);
  top: var(--space-4);
  z-index: 12;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 32px;
  padding: 0 var(--space-3);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-bg-1);
  color: var(--c-text-2);
  font-family: var(--font-ui);
  font-size: var(--fs-sm);
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.kb-list-reopen:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.kb-list-reopen:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

@media (max-width: 899px) {
  .kb-list-reopen {
    display: none;
  }
}

.organize-confirm {
  margin: 0;
  font-size: var(--fs-md);
  line-height: var(--lh-body);
  color: var(--c-text-2);
}

.organize-confirm b {
  color: var(--c-text-1);
  font-variant-numeric: tabular-nums;
}
</style>
