<script setup>
/**
 * 批量操作条：勾选若干条之后出现在列表顶部。
 *
 * 原来只有「移到」（原 BulkMoveBar）。加下载与删除时重写了一遍布局：
 * 列表栏在桌面端也只有 340px 左右宽，四颗按钮加一个下拉挤一行必然溢出，
 * 所以固定的两行 —— 第一行「选了几条 + 三个动作」，第二行「移到哪」。
 *
 * 三个纪律照旧（M12 审计 §2）：
 * ① 目标默认是「未归类」—— 移出去比移进某个工作区更常用，而且它是唯一永远存在的目标；
 * ② 选完点按钮才发请求，不做「一选就动」：误触一次就改一批内容的位置，代价太大；
 * ③ 删除必须二次确认，写清「连笔记、题目和作答记录一起删」，不说「确定要删除吗」。
 */
import { computed, ref } from 'vue'

import Button from '../../ui/SpringButton.vue'
import Dialog from '../../ui/Dialog.vue'

const props = defineProps({
  count: { type: Number, default: 0 },
  // [{ id, name }]
  workspaces: { type: Array, default: () => [] },
  // 请求在飞：按钮禁用，避免重复提交（同一批移两次 = 移两格）
  busy: { type: Boolean, default: false },
  // { done, total }：逐条请求的进度，只给数字，不做进度条（条数本来就少）
  progress: { type: Object, default: null },
  // 'move' | 'delete'：正在跑的是哪一件（两件事的文案不一样）
  busyKind: { type: String, default: '' },
})
const emit = defineEmits(['move', 'download', 'delete', 'cancel'])

const target = ref('') // '' = 未归类 | 工作区 id（select 的值是字符串）
const confirmOpen = ref(false)

const step = computed(() => {
  const done = props.progress?.done
  const total = props.progress?.total
  return done === undefined || !total ? '' : ` ${done}/${total}`
})

const label = computed(() => {
  if (props.busy && props.busyKind === 'move') return `移到中…${step.value}`
  // 按钮上带上目标名：默认值是「未归类」，光写「移到」的话，勾了 5 条想移进某个工作区
  // 却忘了改下拉，就会把这 5 条**移出**原工作区（方向正好相反，M12 审计 §2 第 5 条）
  const name = props.workspaces.find((ws) => String(ws.id) === target.value)?.name
  return name ? `移到 ${name}` : '移到 未归类'
})

const deleteLabel = computed(() =>
  props.busy && props.busyKind === 'delete' ? `删除中…${step.value}` : '删除'
)

function submit() {
  if (!props.count || props.busy) return
  emit('move', target.value === '' ? null : Number(target.value))
}

function doDelete() {
  confirmOpen.value = false
  emit('delete')
}
</script>

<template>
  <div class="bulk">
    <div class="bulk-row">
      <span class="bulk-count">已选 {{ count }} 条</span>
      <span class="bulk-spacer" />
      <!-- 文字走插槽：SpringButton 的 label 只在「纯图标」时用作 aria-label，
           两个都给才既有字又有可访问名，只给 label 会渲染出一个空按钮 -->
      <Button variant="ghost" size="sm" icon="export" :disabled="busy" @click="emit('download')">
        打包下载
      </Button>
      <Button
        variant="ghost"
        size="sm"
        icon="trash"
        :disabled="busy"
        class="bulk-danger"
        @click="confirmOpen = true"
      >
        {{ deleteLabel }}
      </Button>
      <Button
        variant="ghost"
        size="sm"
        icon="x"
        label="取消选择"
        :disabled="busy"
        @click="emit('cancel')"
      />
    </div>

    <div class="bulk-row">
      <select v-model="target" class="input bulk-select" aria-label="移到哪个工作区" :disabled="busy">
        <option value="">未归类</option>
        <option v-for="ws in workspaces" :key="ws.id" :value="String(ws.id)">{{ ws.name }}</option>
      </select>
      <Button size="sm" :disabled="busy" @click="submit">{{ label }}</Button>
    </div>

    <!-- 删除确认：写清后果与不可恢复，比 window.confirm 更容易读 -->
    <Dialog :open="confirmOpen" title="删除选中的内容？" size="sm" @close="confirmOpen = false">
      <p class="bulk-text">
        这 {{ count }} 条内容的笔记片段、题目和作答记录会一起删掉，<b>不能恢复</b>。
      </p>
      <template #footer>
        <Button @click="confirmOpen = false">取消</Button>
        <Button variant="danger" icon="trash" data-autofocus @click="doDelete">删除</Button>
      </template>
    </Dialog>
  </div>
</template>

<style scoped>
.bulk {
  flex: 0 0 auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-2) var(--space-3);
  border-bottom: 1px solid var(--c-border);
  background: var(--c-bg-1);
  font-size: var(--fs-xs);
  color: var(--c-text-2);
}

.bulk-row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  min-width: 0;
}

.bulk-count {
  flex: none;
  font-variant-numeric: tabular-nums;
}

.bulk-spacer {
  flex: 1;
  min-width: 0;
}

.bulk-select {
  flex: 1;
  min-width: 0;
  font-size: var(--fs-xs);
  /* 右边留出箭头的位置：公共层给的自绘箭头在 right 12–18px 处，
     这里要是写 var(--space-2)，字会压到箭头上 */
  padding: var(--space-1) var(--space-8) var(--space-1) var(--space-2);
}

/* 删除是唯一的破坏性动作：默认就带颜色，别让它和「打包下载」长成一个样 */
.bulk-danger {
  color: var(--c-danger-ink);
}

.bulk-text {
  margin: 0;
  font-size: var(--fs-sm);
  line-height: 1.6;
  color: var(--c-text-2);
}
</style>
