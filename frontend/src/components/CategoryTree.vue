<script setup>
/**
 * 知识库左栏（T7.0 + T7.1 重组，T9.9 加工作区段）。
 *
 * 结构按 M7 §2：筛选框 → **工作区**（T9.9）→ 状态快筛 → 分类（默认收起，>10 折叠）
 * → 常用标签（Top 8 chip）。
 * 三件必须守住的事：
 * - **计数口径不许改**：仍用 `GET knowledge/categories` 的返回，不在前端另算一套
 * - 标签云的全库计数由 categories[].tags[] 按名字求和（一条内容只属一个分类，求和即准确）
 * - 筛选只发事件，不改数据；搜索只过滤左栏的名字，不发检索请求
 *
 * 工作区在**状态快筛之上、分类之上**：它是用户自己的抽屉，与机器给的分类不是一个层级，
 * 所以中间有分隔线、字重也不一样。两者的筛选是叠加关系（某工作区里待整理的内容）。
 */
import { computed, nextTick, ref } from 'vue'

import Icon from '../ui/Icon.vue'
import Skeleton from '../ui/Loading.vue'
import CategorySection from './filters/CategorySection.vue'
import SidebarRail from './filters/SidebarRail.vue'
import StatusFilter from './filters/StatusFilter.vue'
import TagCloud from './filters/TagCloud.vue'
import WorkspaceBar from './filters/WorkspaceBar.vue'
import RailToggle from './RailToggle.vue'
import SidePanel from './SidePanel.vue'
import { useLayout } from '../composables/useLayout'
import { scrollBehavior } from '../utils/motion'

const props = defineProps({
  // [{ name, count, tags: [{ name, count }] }]
  categories: { type: Array, default: () => [] },
  // [{ id, name, color, sort_order, item_count }]（T9.9）
  workspaces: { type: Array, default: () => [] },
  // '' = 全部 | 'none' = 未归类 | number = 某个工作区
  activeWorkspace: { type: [Number, String], default: '' },
  noneCount: { type: Number, default: 0 },
  total: { type: Number, default: 0 },
  counts: { type: Object, default: () => ({ total: 0, pending: 0, organizing: 0 }) },
  active: { type: Object, default: () => ({ category: '', tag: '' }) },
  // '' | 'pending' | 'organizing'
  status: { type: String, default: '' },
  loading: { type: Boolean, default: false },
})
const emit = defineEmits(['select', 'status', 'ingest', 'workspace', 'workspaces-changed'])

const { expand } = useLayout()

const keyword = ref('')
const catRef = ref(null)
const tagRef = ref(null)
const q = computed(() => keyword.value.trim().toLowerCase())

/** 全库标签：按名字求和后降序（同计数时按名字，和后端 ORDER BY name 的口径一致） */
const allTags = computed(() => {
  const map = new Map()
  for (const cat of props.categories || []) {
    for (const tag of cat.tags || []) {
      map.set(tag.name, (map.get(tag.name) || 0) + tag.count)
    }
  }
  return [...map.entries()]
    .map(([name, count]) => ({ name, count }))
    .sort((a, b) => b.count - a.count || a.name.localeCompare(b.name, 'zh'))
})

/** 搜索时：分类名命中 → 保留该类全部标签；只有标签命中 → 只留命中的标签 */
const shownCategories = computed(() => {
  const list = props.categories || []
  if (!q.value) return list
  return list
    .map((cat) => {
      const nameHit = String(cat.name).toLowerCase().includes(q.value)
      const tags = nameHit
        ? cat.tags || []
        : (cat.tags || []).filter((tag) => String(tag.name).toLowerCase().includes(q.value))
      return { ...cat, tags }
    })
    .filter((cat) => String(cat.name).toLowerCase().includes(q.value) || cat.tags.length > 0)
})

const shownTags = computed(() =>
  q.value ? allTags.value.filter((tag) => tag.name.toLowerCase().includes(q.value)) : allTags.value
)

const noMatch = computed(
  () => Boolean(q.value) && !shownCategories.value.length && !shownTags.value.length
)

function onAll() {
  // 「全部内容」是根节点：分类 / 标签 / 状态 / 工作区一起清，不是只清状态
  emit('select', { category: '', tag: '' })
  emit('status', '')
  emit('workspace', '')
}

function onStatus(next) {
  // 再点一次已选中的状态 = 取消（回到「全部」），但保留分类/标签
  emit('status', props.status === next ? '' : next)
}

function onSelect(payload) {
  emit('select', payload)
}

// ── 窄条（rail）：点图标先展开再落到对应视图 ──────────────
function railAll() {
  expand('sidebar')
  onAll()
}

function railStatus(next) {
  expand('sidebar')
  onStatus(next)
}

function focusSection(which) {
  expand('sidebar')
  nextTick(() => {
    const el = which === 'tag' ? tagRef.value : catRef.value
    el?.scrollIntoView({ block: 'start', behavior: scrollBehavior() })
  })
}
</script>

<template>
  <SidePanel target="sidebar" rail title="知识库导航">
    <div class="side-search">
      <div class="field">
        <input
          v-model="keyword"
          class="input"
          type="search"
          placeholder="筛选分类或标签"
          aria-label="筛选分类或标签"
        />
        <button
          v-if="keyword"
          class="clear"
          type="button"
          title="清空筛选"
          aria-label="清空筛选"
          @click="keyword = ''"
        >
          <Icon name="x" :size="14" />
        </button>
      </div>
    </div>

    <div class="side-scroll">
      <WorkspaceBar
        :workspaces="workspaces"
        :active="activeWorkspace"
        :none-count="noneCount"
        :total="total"
        @select="emit('workspace', $event)"
        @changed="emit('workspaces-changed')"
      />

      <StatusFilter :counts="counts" :active="status" @all="onAll" @pick="onStatus" />

      <!-- 骨架与分类行同构：三角位（18px）+ 名字条 + 计数条。
           原来是三根不同宽度的通栏灰条，读起来像一段正文而不是「马上要出现的一列分类」 -->
      <div v-if="loading && !categories.length" class="side-loading" role="status">
        <span class="sr-only">正在加载分类</span>
        <div v-for="i in 6" :key="i" class="side-loading-row">
          <Skeleton variant="text" width="18px" height="10px" :index="i" />
          <Skeleton variant="text" :width="`${58 + (i % 3) * 9}%`" :index="i" />
          <Skeleton variant="text" width="20px" height="10px" :index="i" />
        </div>
      </div>

      <div v-else-if="!categories.length" class="side-empty">
        <p>这里放你的内容。还没有采集过。</p>
        <button class="btn btn-sm" type="button" @click="emit('ingest')">采集第一条</button>
      </div>

      <p v-else-if="noMatch" class="side-empty">没有匹配的分类或标签。换个词，或清空上面的筛选。</p>

      <template v-else>
        <div ref="catRef">
          <CategorySection
            :categories="shownCategories"
            :active="active"
            :keyword="q"
            :total-categories="categories.length"
            @select="onSelect"
          />
        </div>
        <div ref="tagRef">
          <TagCloud :tags="shownTags" :active="active" :keyword="q" @select="onSelect" />
        </div>
      </template>
    </div>

    <template #rail>
      <RailToggle target="sidebar" />
      <SidebarRail
        :counts="counts"
        :status="status"
        :active="active"
        @all="railAll"
        @status="railStatus"
        @section="focusSection"
      />
    </template>
  </SidePanel>
</template>

<style scoped>
.side-search {
  position: relative;
  flex: 0 0 auto;
  /* 左栏内容从 12px 提到 16px：搜索框、工作区名、分类名共用同一条左基线，
     贴着栏边时整列字读起来像溢出而不是「在面板里」（2026-12-04）。 */
  padding: var(--space-4) var(--space-4) var(--space-3);
  border-bottom: 1px solid var(--c-border);
}

.field {
  position: relative;
}

.side-search .input {
  padding-right: var(--space-6);
  font-size: var(--fs-sm);
}

.clear {
  position: absolute;
  right: var(--space-1);
  top: 50%;
  display: grid;
  place-items: center;
  transform: translateY(-50%);
  border: none;
  background: none;
  padding: 0 var(--space-1);
  color: var(--c-text-3);
  line-height: 1;
}

.side-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  /* 2026-12-04：左右 12 → 16，与搜索框同一条基线。
     之前工作区行在 20、状态行在 16、分类行在 12 —— 三块的悬停底色左边界各不相同，
     右边界也差 5px，整列看起来像没对齐的表格。 */
  padding: var(--space-3) var(--space-4) var(--space-10);
}

.side-loading {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3) var(--space-2);
}

/* 一行 = 三角位 + 名字 + 计数，与 CategorySection 的 .cat-row 同一套排布。
   行高按真实分类行（28px）给，骨架换成内容时这一屏不跳。 */
.side-loading-row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  min-height: 28px;
  padding: 0 var(--space-2);
}

.side-empty {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-3);
  margin: var(--space-4) var(--space-2);
  font-size: var(--fs-xs);
  line-height: 1.7;
  color: var(--c-text-3);
}

.side-empty p {
  margin: 0;
}

.side-total {
  margin: var(--space-4) var(--space-2) 0;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}
</style>
