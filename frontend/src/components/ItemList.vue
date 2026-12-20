<script setup>
/**
 * 内容列表栏（T7.0 → T7.2 接入 SidePanel → T9.9 加勾选与批量移入；v0.5 重做视觉）。
 *
 * - 宽度/折叠交给 SidePanel + useLayout（列宽 0 时整栏干净收起，不靠过渡样式兜）
 * - 搜索框留在顶部；空状态给「下一步」：一句话 + 最近 3 条 + 采集按钮
 * - 勾选态按 id 存，筛选变化时剔掉看不见的 id（否则会移走屏幕外的内容）
 *
 * v0.5 的改动只在表现层，props / emits / 交互一个没动：
 * 1. 搜索框从裸 input 换成「图标 + 可清空」的一体输入，清空按钮从 `×` 字符换成图标。
 * 2. 空态与错误态改用统一的 EmptyState，出路不再是一段灰字里夹一个链接。
 * 3. 骨架屏改成与真实行同构的三行（标题 + 元信息），内容到达时不再整块跳动。
 */
import { ref, watch } from 'vue'
import { vAutoAnimate } from '@formkit/auto-animate/vue'

import SidePanel from './SidePanel.vue'
import BulkBar from './list/BulkBar.vue'
import ItemRow from './list/ItemRow.vue'
import Button from '../ui/SpringButton.vue'
import EmptyState from '../ui/EmptyState.vue'
import Icon from '../ui/Icon.vue'
import Skeleton from '../ui/Loading.vue'
import { shortTime } from '../utils/format'
import { autoAnimateOptions } from '../utils/motion'

const props = defineProps({
  items: { type: Array, default: () => [] },
  total: { type: Number, default: 0 },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  activeId: { type: Number, default: null },
  q: { type: String, default: '' },
  pendingCount: { type: Number, default: 0 },
  organizing: { type: Boolean, default: false },
  filtered: { type: Boolean, default: false },
  // v0.7 筛选抽屉：是否展开（只用于按钮的 aria-expanded）
  filtersOpen: { type: Boolean, default: false },
  // 状态快筛（v0.7 画板 10）：全部 / 待整理 / 已整理，与筛选抽屉里的状态段同源
  status: { type: String, default: '' },
  counts: { type: Object, default: () => ({ total: 0, pending: 0, ready: 0 }) },
  // 最近采集的 3 条（不受当前筛选影响）：列表因筛选变空时用来「跳回去」
  recent: { type: Array, default: () => [] },
  // [{ id, name, item_count }]：批量移入的下拉用它列出目标工作区
  workspaces: { type: Array, default: () => [] },
  // { done, total }：批量移入进行中。按钮要靠它禁用并显示进度
  moving: { type: Object, default: null },
  // 批量删除在飞（一次请求，没有逐条进度，所以只要一个布尔）
  deleting: { type: Boolean, default: false },
})
const emit = defineEmits([
  'select', 'search', 'retry', 'organize-pending', 'select-recent', 'create', 'move',
  // 批量下载（打包成 zip）与批量删除：本组件只负责「选了哪些」，动作在 Knowledge 页
  'download', 'delete',
  // 「只搜标题」提示里的出路（2026-11-17）：本组件不碰路由，交给 Knowledge 跳检索页
  'open-search',
  // v0.7：打开左侧筛选抽屉（桌面档入口；手机档工具条另有按钮）
  'open-filters',
  // v0.7：列表头的状态快筛
  'status',
])

const keyword = ref(props.q)
// 勾选态由父级持有（H4）：移入失败的那几条要留在勾选里，而「清空」必须等结果回来
// 才做 —— 子组件自己拿着就只能同帧清空，失败项再也找不回来
const picked = defineModel('picked', { type: Array, default: () => [] })
let timer = null

/** 列表增删 / 筛选重排的过渡参数。时长读 --dur-enter，减少动效时归零。 */
const rowsMotion = autoAnimateOptions()

function toggle(id) {
  picked.value = picked.value.includes(id)
    ? picked.value.filter((x) => x !== id)
    : [...picked.value, id]
}

/** 批量移入：条自己只管「选哪些」，移到哪里由 BulkBar 决定。
    清空不在这里做 —— 等父级拿到结果，成功的剔掉、失败的留着，见 Knowledge.onMoveItems */
function onBulkMove(workspaceId) {
  if (!picked.value.length || props.moving) return
  emit('move', { ids: [...picked.value], workspaceId })
}

// 筛选换了以后，屏幕上没有的 id 不该还留着选中（会移走用户看不见的内容）
watch(
  () => props.items.map((item) => item.id).join(','),
  () => {
    const alive = new Set(props.items.map((item) => item.id))
    picked.value = picked.value.filter((id) => alive.has(id))
  }
)

watch(
  () => props.q,
  (value) => {
    if (value !== keyword.value) keyword.value = value
  }
)

function onInput() {
  clearTimeout(timer)
  timer = setTimeout(() => emit('search', keyword.value.trim()), 200)
}

function clearKeyword() {
  keyword.value = ''
  clearTimeout(timer)
  emit('search', '')
}
</script>

<template>
  <SidePanel target="list" class="list-panel" title="内容列表">
    <!-- v0.7 画板 10：列表列自己的页头（知识库 + 条数 + 今日胶囊）
         桌面档没有横顶栏，标题与今日入口都收进这一列 -->
    <div class="list-head">
      <div class="list-head-row">
        <h1 class="list-title">知识库</h1>
        <div class="list-meta">
          <span>{{ total }} 条{{ filtered ? '（已筛选）' : '' }}</span>
        </div>
      </div>
      <slot name="header" />
    </div>
    <div class="list-toolbar">
      <div class="list-search-row">
        <!-- 搜索：图标在左、清空在右，标签对屏幕阅读器可见即可（搜索框的用途由占位符与图标共同表达） -->
        <div class="search" :aria-busy="loading && Boolean(keyword) ? 'true' : undefined">
          <progress v-if="loading && keyword" class="spin search-spin" aria-hidden="true" />
          <Icon v-else name="search" :size="16" class="search-icon" />
          <input
            v-model="keyword"
            class="input search-input"
            type="search"
            placeholder="搜索标题"
            aria-label="搜索标题"
            @input="onInput"
          />
          <button
            v-if="keyword"
            class="search-clear"
            type="button"
            title="清空"
            aria-label="清空搜索"
            @click="clearKeyword"
          >
            <Icon name="x" :size="16" />
          </button>
        </div>

        <!-- v0.7：筛选不再常驻一列，从这里打开左侧抽屉；有筛选生效时带主色点 -->
        <button
          class="list-filter-btn"
          :class="{ 'is-on': filtered }"
          type="button"
          title="筛选分类、标签与状态"
          aria-label="筛选分类、标签与状态"
          aria-controls="kb-filters"
          :aria-expanded="filtersOpen"
          @click="emit('open-filters')"
        >
          <Icon name="filter" :size="16" />
          <span v-if="filtered" class="list-filter-dot" aria-hidden="true" />
        </button>
      </div>

      <!-- 状态快筛（画板 10）：全部 / 待整理 / 已整理 —— 与筛选抽屉同口径，
           点一下只改这一维，不打开抽屉 -->
      <div class="status-chips" role="group" aria-label="按状态快筛">
        <button
          class="status-chip"
          :class="{ on: !status }"
          type="button"
          :aria-pressed="!status"
          @click="emit('status', '')"
        >全部</button>
        <button
          class="status-chip"
          :class="{ on: status === 'pending' }"
          type="button"
          :aria-pressed="status === 'pending'"
          @click="emit('status', status === 'pending' ? '' : 'pending')"
        >待整理 {{ counts.pending ?? 0 }}</button>
        <button
          class="status-chip"
          :class="{ on: status === 'ready' }"
          type="button"
          :aria-pressed="status === 'ready'"
          @click="emit('status', status === 'ready' ? '' : 'ready')"
        >已整理 {{ counts.ready ?? 0 }}</button>
      </div>

      <div v-if="pendingCount > 0" class="list-organize">
        <Button
          variant="ghost"
          size="sm"
          :loading="organizing"
          @click="emit('organize-pending')"
        >
          {{ organizing ? '整理中…' : `开始整理 ${pendingCount} 条` }}
        </Button>
      </div>
    </div>

    <BulkBar
      v-if="picked.length"
      :count="picked.length"
      :workspaces="workspaces"
      :busy="Boolean(moving) || deleting"
      :progress="moving"
      :busy-kind="deleting ? 'delete' : 'move'"
      @move="onBulkMove"
      @download="emit('download', [...picked])"
      @delete="emit('delete', [...picked])"
      @cancel="picked = []"
    />

    <div class="list-body">
      <!-- 骨架与真实行同构：两行文字 + 一行元信息 -->
      <div v-if="loading && !items.length" class="skeletons">
        <div v-for="i in 5" :key="i" class="skeleton-item">
          <Skeleton variant="text" width="72%" :index="i" />
          <Skeleton variant="text" width="44%" height="10px" :index="i" />
        </div>
      </div>

      <EmptyState
        v-else-if="error"
        icon="alert"
        title="列表没加载出来"
        :description="`${error}。内容还在，重试一次通常就好。`"
      >
        <Button size="sm" icon="refresh" @click="emit('retry')">重试</Button>
      </EmptyState>

      <template v-else-if="!items.length">
        <!-- 搜了词却没结果：标题说的是「标题里」，出路就在下一行，不再另起一段解释
             「这个框只搜标题」——2026-11-22 把那一整段（SearchScopeHint）并进这里。 -->
        <EmptyState
          :icon="filtered ? 'search' : 'inbox'"
          :title="filtered ? `标题里没有「${keyword}」` : '这里放你的内容'"
          :description="filtered ? '' : '还没有采集过内容。粘一条链接、传一个文件，或者记一段笔记，整理之后就在这里了。'"
          compact
        >
          <!-- 按钮与前面的字写在一行：跨行会在「或者」和链接之间留一个空格，中文里不该有 -->
          <span v-if="filtered" class="empty-inline">
            换个词，或者<button class="link-btn" type="button" @click="emit('open-search')">去检索正文</button>
          </span>
          <Button v-else variant="primary" size="sm" icon="plus" @click="emit('create')">
            采集内容
          </Button>
        </EmptyState>

        <ul v-if="recent.length" class="recent">
          <li class="recent-label">最近采集的</li>
          <li v-for="item in recent" :key="item.id">
            <button class="recent-row" type="button" @click="emit('select-recent', item.id)">
              <span class="recent-title">{{ item.title }}</span>
              <span class="recent-time">{{ shortTime(item.created_at) }}</span>
            </button>
          </li>
        </ul>
      </template>

      <ul v-else v-auto-animate="rowsMotion" class="rows">
        <ItemRow
          v-for="item in items"
          :key="item.id"
          :item="item"
          :active="item.id === activeId"
          :picked="picked.includes(item.id)"
          @select="emit('select', $event)"
          @toggle="toggle"
        />
      </ul>
    </div>

    <!-- 列表底部：说清「当前列出多少 / 总共多少」（画板 10：最近 6 条 · 共 41 条内容） -->
    <p v-if="!loading && items.length" class="list-foot">
      最近 {{ items.length }} 条 · 共 {{ total }} 条内容
    </p>
  </SidePanel>
</template>

<style scoped>
/* 根节点是 SidePanel 的 .side-panel：背景与右边框它已经给了，这里只管内容排列。
   .list-panel 这个类同时是 <1000px 浮层化的 CSS 钩子（见 styles/app.css）。 */
.list-panel {
  min-height: 0;
  width: 100%;
}

/* ── 列表列页头（v0.7 画板 10）── */
.list-head {
  flex: 0 0 auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-4) var(--space-3) 0;
}

.list-head-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-2);
}

.list-title {
  margin: 0;
  font-size: 22px;
  font-weight: 600;
  line-height: var(--lh-title);
  letter-spacing: var(--ls-title);
  color: var(--c-text-1);
}

.list-head .list-meta {
  min-height: 0;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  font-variant-numeric: tabular-nums;
}

.list-toolbar {
  flex: 0 0 auto;
  padding: var(--space-2) var(--space-3) var(--space-2);
  border-bottom: 1px solid var(--c-border);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

/* 状态快筛：与左栏抽屉同口径，但只占一行，点一下只改状态这一维 */
.status-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.status-chip {
  height: 26px;
  padding: 0 10px;
  border: 1px solid var(--c-border);
  border-radius: 999px;
  background: transparent;
  color: var(--c-text-2);
  font-family: var(--font-ui);
  font-size: var(--fs-xs);
  white-space: nowrap;
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    border-color var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.status-chip:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.status-chip.on {
  border-color: var(--c-primary-border);
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
  font-weight: 600;
}

.status-chip:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.list-organize {
  display: flex;
  justify-content: flex-end;
  margin-top: -2px;
}

.list-foot {
  flex: 0 0 auto;
  margin: 0;
  padding: var(--space-2) var(--space-3) var(--space-3);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  font-variant-numeric: tabular-nums;
}

/* ── 搜索框 ── */
.list-search-row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.search {
  position: relative;
  display: flex;
  align-items: center;
  flex: 1;
  min-width: 0;
}

.list-filter-btn {
  position: relative;
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  padding: 0;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-bg-1);
  color: var(--c-text-2);
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    border-color var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.list-filter-btn:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.list-filter-btn.is-on {
  border-color: var(--c-primary-border);
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
}

.list-filter-btn:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.list-filter-dot {
  position: absolute;
  top: 5px;
  right: 5px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--c-primary);
}

.search-icon {
  position: absolute;
  left: var(--space-3);
  color: var(--c-text-3);
  pointer-events: none;
}

.search-input {
  width: 100%;
  padding-left: calc(var(--space-3) + 16px + var(--space-2));
  padding-right: var(--space-8);
}

.search-input::-webkit-search-cancel-button {
  display: none;
}

.search-clear {
  position: absolute;
  right: var(--space-2);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  padding: 0;
  border: none;
  border-radius: 4px;
  background: transparent;
  color: var(--c-text-3);
  cursor: pointer;
}

.search-clear:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.search-clear:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* ── 计数行 ── */
.list-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  min-height: 28px;
  font-size: var(--fs-sm);
  color: var(--c-text-3);
}

.list-count {
  font-variant-numeric: tabular-nums;
}

.list-truncated {
  flex: 0 0 auto;
  margin: 0;
  padding: var(--space-1) var(--space-3);
  border-bottom: 1px solid var(--c-border);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.list-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
}

/* ── 空态里的行内出路 ── */
.empty-inline {
  font-size: var(--fs-sm);
  color: var(--c-text-3);
}

/* ── 最近采集 ── */
.recent {
  width: 100%;
  list-style: none;
  margin: 0 0 var(--space-4);
  padding: 0 var(--space-2);
  display: flex;
  flex-direction: column;
  gap: 2px;
  text-align: left;
}

.recent-label {
  padding: 0 var(--space-2) var(--space-1);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.recent-row {
  width: 100%;
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
  padding: var(--space-2);
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  background: transparent;
  text-align: left;
  font-family: var(--font-ui);
  font-size: var(--fs-sm);
  color: var(--c-text-1);
  cursor: pointer;
}

.recent-row:hover {
  background: var(--c-bg-0);
  border-color: var(--c-border);
}

.recent-row:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.recent-title {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.recent-time {
  flex: none;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  font-variant-numeric: tabular-nums;
}

/* ── 行列表 ── */
.rows {
  list-style: none;
  margin: 0;
  padding: var(--space-2) var(--space-2) var(--space-6);
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

/* ── 骨架 ── */
.skeletons {
  padding: var(--space-3);
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.skeleton-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

/* ── 手机档 ──
   列表现在贴满整屏宽（不再是一条 320px 的栏），所以左右内边距要收到 12px：
   原来 8px 的列表内边距 + 12px 的工具栏内边距，在桌面是两栏之间的呼吸，
   在手机上会变成「内容比标题还靠里」的错位。 */
@media (max-width: 899px) {
  /* 手机档（画板 06）：筛选按钮在搜索框右侧，44×44 触控 */
  .list-filter-btn {
    width: 44px;
    height: 44px;
  }

  .search-input {
    min-height: 44px;
  }

  .list-head {
    padding: var(--space-2) var(--space-3) 0;
    gap: 0;
  }

  .list-head-row {
    display: none;
  }

  /* 手机档：状态快筛收进筛选抽屉 —— 顶上的今日胶囊已经给了待整理 / 待复习，
     搜索框下面再排三颗胶囊就把列表首屏压到只剩 4 行。状态筛选仍在筛选抽屉里。 */
  .status-chips {
    display: none;
  }

  .list-toolbar {
    padding: var(--space-2) var(--space-3) var(--space-2);
    gap: var(--space-2);
  }

  .status-chip {
    height: 34px;
  }

  .list-foot {
    padding: var(--space-2) var(--space-3) calc(var(--space-3) + var(--tabbar-h));
  }

  .rows {
    padding: var(--space-1) var(--space-2) var(--space-4);
  }

  .list-truncated {
    padding: var(--space-1) var(--space-3);
  }
}

/* 搜索请求在飞时，放大镜换成小转环：输入到结果有几百毫秒，不给等待信号会像没搜 */
.search-spin {
  position: absolute;
  left: calc(var(--space-3) + 2px);
  color: var(--c-text-3);
  pointer-events: none;
}
</style>
