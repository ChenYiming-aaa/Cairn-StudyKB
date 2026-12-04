<script setup>
/**
 * 工作区区块（T9.9）。左栏最上面那一段，和下面的「分类」是**两件事**：
 *
 * - 工作区是**用户自己划的抽屉**（「数据结构」「英语二」），内容只能在一个抽屉里；
 * - 分类是**机器读完给的归类**，一条内容只有一个分类。
 *
 * 所以两段必须视觉上分开（分隔线 + 不同字重），否则用户会以为是一棵树的上下两级。
 * 「全部」「未归类」是固定项，不在这份列表里（未归类 = `workspace_id IS NULL`，
 * 后端用哨兵值 `"none"` 表达，不用 0）。
 *
 * 计数一律用后端给的 `item_count` / `none_count`，前端不自己数 —— 列表只加载 50 条，
 * 自己数会偏低（M1 的已知限制，后来改由 SQL 聚合）。
 *
 * 2026-12-04：新建与改名从「左栏里的一行输入框」搬到 `WorkspaceDialog`。
 * 左栏只留一行摘要（名字 + 计数 + 颜色点），编辑动作在 232px 宽的栏里根本铺不开。
 */
import { computed, ref } from 'vue'

import WorkspaceDialog from './WorkspaceDialog.vue'
import WorkspaceRow from './WorkspaceRow.vue'

const props = defineProps({
  // [{ id, name, color, sort_order, item_count }]
  workspaces: { type: Array, default: () => [] },
  // '' = 全部 | 'none' = 未归类 | number = 某个工作区
  active: { type: [Number, String], default: '' },
  noneCount: { type: Number, default: 0 },
  total: { type: Number, default: 0 },
})
const emit = defineEmits(['select', 'changed'])

const dialogOpen = ref(false)
// 打开时正在编辑的那一格；null = 新建
const editing = ref(null)

const rows = computed(() => [
  // 「全部工作区」不是啰嗦：状态段第一行也叫「全部内容」，两者都在左栏、都叫「全部」，
  // 但一个只清工作区一维、一个清全部四维（M12 审计 §2 第 4 条）。名字得说清范围。
  { key: '', name: '全部工作区', count: props.total },
  ...props.workspaces.map((ws) => ({ key: ws.id, name: ws.name, count: ws.item_count, ws })),
  { key: 'none', name: '未归类', count: props.noneCount },
])

function pick(key) {
  emit('select', key)
}

function startNew() {
  editing.value = null
  dialogOpen.value = true
}

function startEdit(ws) {
  editing.value = ws
  dialogOpen.value = true
}

function closeDialog() {
  dialogOpen.value = false
}

function onSaved(saved) {
  const creating = !editing.value
  dialogOpen.value = false
  editing.value = null
  emit('changed')
  // 新建完直接切进去，省一次点击；改名不抢当前筛选
  if (creating && saved?.id) emit('select', saved.id)
}

function onRemoved(id) {
  dialogOpen.value = false
  editing.value = null
  // 正在看的就是被删的那个 → 回到「全部」，否则列表会停在一条空结果上
  if (props.active === id) emit('select', '')
  emit('changed')
}
</script>

<template>
  <section class="ws">
    <div class="ws-head">
      <span class="ws-title">工作区</span>
      <button class="add" type="button" aria-label="新建工作区" title="新建工作区" @click="startNew">
        <span aria-hidden="true">＋</span>
      </button>
    </div>

    <ul class="ws-list">
      <WorkspaceRow
        v-for="row in rows"
        :key="row.key || 'all'"
        :row="row"
        :active="active === row.key"
        @select="pick"
        @edit="startEdit"
      />
    </ul>

    <WorkspaceDialog
      :open="dialogOpen"
      :workspace="editing"
      @close="closeDialog"
      @saved="onSaved"
      @removed="onRemoved"
    />
  </section>
</template>

<style scoped>
.ws {
  /* 左右不再留 8：外层 .side-scroll 已经给了 16，再叠一层会让工作区行（20）
     比状态行（16）多缩进 4px，两段的选中底色错开一条缝（2026-12-04）。 */
  padding: var(--space-2) 0 var(--space-3);
  border-bottom: 1px solid var(--c-border);
}

.ws-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: var(--space-1) var(--space-2);
}

.ws-title {
  font-size: var(--fs-xs);
  letter-spacing: 0.06em;
  color: var(--c-text-2);
  font-weight: 600;
}

.add {
  width: 22px;
  height: 22px;
  padding: 0;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--c-text-3);
  font-size: var(--fs-sm);
  line-height: 1;
}

.add:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.add:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.ws-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 1px;
}
</style>
