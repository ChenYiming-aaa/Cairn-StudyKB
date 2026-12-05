<script setup>
/**
 * 工作区的「新建 / 编辑」窗口（2026-12-04）。
 *
 * 之前是左栏里一行 12px 高的内联输入框：位置只有 232px 宽，名字稍长就看不全，
 * 更放不下颜色、内容数这些「一个工作区自己的信息」。左栏只留一行摘要，
 * 真正的编辑放到模态窗口里（Dialog 自带焦点圈定、Esc、点遮罩关闭）。
 *
 * 两种模式共用一套表单：
 * - create：只给名字与颜色；
 * - edit：多一行当前内容数与「删除这个工作区」。
 * 删除仍然走 `window.confirm`（写清内容不会被删），与列表里的删除是同一个口子。
 */
import { computed, ref, watch } from 'vue'

import { api, friendlyMessage } from '../../api/client'
import { useToast } from '../../composables/useToast'
import Dialog from '../../ui/Dialog.vue'
import { halfWidth } from '../../utils/format'

const props = defineProps({
  open: { type: Boolean, default: false },
  // null = 新建；否则是 { id, name, color, item_count }
  workspace: { type: Object, default: null },
})
const emit = defineEmits(['close', 'saved', 'removed'])

const toast = useToast()
const NAME_MAX = 20   // 20 个汉字宽，与标题、后端同一口径（英文按半个字算）

// 颜色只做「这一格是哪一类」的识别，不承载状态语义，所以用一组固定的识别色。
// 值存的是令牌名（`ws-3`），不是色值：m6 那条「组件里不许写死颜色」不是洁癖——
// 真把色值写进组件，暗色主题下这几个圆点就会糊在深底上。令牌在 tokens.css 里，
// 明暗各一份，由 tools/check_contrast.py 生成。
const COLORS = [
  { value: 'ws-1', name: '苔绿' },
  { value: 'ws-2', name: '墨蓝' },
  { value: 'ws-3', name: '赭石' },
  { value: 'ws-4', name: '紫灰' },
  { value: 'ws-5', name: '朱砂' },
  { value: 'ws-6', name: '松绿' },
  { value: 'ws-7', name: '橄榄' },
]

const name = ref('')
const color = ref('')
const busy = ref(false)

const editing = computed(() => Boolean(props.workspace?.id))
const title = computed(() => (editing.value ? '编辑工作区' : '新建工作区'))

watch(
  () => props.open,
  (on) => {
    if (!on) return
    name.value = props.workspace?.name || ''
    color.value = props.workspace?.color || ''
  }
)

function close() {
  if (busy.value) return
  emit('close')
}

async function submit() {
  const value = name.value.trim()
  if (!value || busy.value) return
  if (halfWidth(value) > NAME_MAX * 2) {
    toast.error(`名字最多 ${NAME_MAX} 个字`)
    return
  }
  busy.value = true
  try {
    if (editing.value) {
      const saved = await api.patchWorkspace(props.workspace.id, {
        name: value,
        // 空串 = 不设颜色（PATCH 里的 null 会被后端当成「没改」跳过）
        color: color.value || '',
      })
      toast.ok(`「${saved.name}」已更新`)
      emit('saved', saved)
    } else {
      const created = await api.createWorkspace({ name: value, color: color.value || '' })
      toast.ok(`建好了「${created.name}」`)
      emit('saved', created)
    }
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    busy.value = false
  }
}

async function remove() {
  const ws = props.workspace
  if (!ws || busy.value) return
  const inside = ws.item_count > 0 ? `里面的 ${ws.item_count} 条内容会回到「未归类」，` : ''
  if (!window.confirm(`删除工作区「${ws.name}」？${inside}内容本身不会被删掉。`)) return
  busy.value = true
  try {
    await api.deleteWorkspace(ws.id)
    toast.ok('工作区已删除，内容都还在')
    emit('removed', ws.id)
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <Dialog :open="open" :title="title" size="sm" @close="close">
    <form class="ws-form" @submit.prevent="submit">
      <label class="field">
        <span class="field-label">名字</span>
        <input
          v-model="name"
          class="input"
          :maxlength="NAME_MAX * 2"
          placeholder="比如：数据结构、英语六级"
          aria-label="工作区名字"
          data-autofocus
          spellcheck="false"
        />
      </label>

      <div class="field">
        <span class="field-label">颜色</span>
        <div class="swatches" role="group" aria-label="工作区颜色">
          <button
            v-for="swatch in COLORS"
            :key="swatch.value"
            type="button"
            class="swatch"
            :class="{ on: color === swatch.value }"
            :style="{ '--swatch': `var(--c-${swatch.value})` }"
            :aria-label="swatch.name"
            :aria-pressed="color === swatch.value"
            :title="swatch.name"
            @click="color = color === swatch.value ? '' : swatch.value"
          />
          <button
            type="button"
            class="swatch none"
            :class="{ on: color === '' }"
            :aria-pressed="color === ''"
            title="不设颜色"
            aria-label="不设颜色"
            @click="color = ''"
          />
        </div>
      </div>

      <p v-if="editing" class="ws-info">
        这个工作区里有 {{ workspace.item_count }} 条内容。
      </p>
    </form>

    <template #footer>
      <button
        v-if="editing"
        class="btn btn-sm btn-ghost danger"
        type="button"
        :disabled="busy"
        @click="remove"
      >
        删除这个工作区
      </button>
      <span class="spacer" />
      <button class="btn btn-sm" type="button" :disabled="busy" @click="close">取消</button>
      <button
        class="btn btn-sm btn-primary"
        type="button"
        :disabled="!name.trim() || busy"
        :aria-busy="busy"
        @click="submit"
      >
        {{ busy ? '保存中…' : editing ? '保存' : '建好' }}
      </button>
    </template>
  </Dialog>
</template>

<style scoped>
.ws-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
}

.field {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.field-label {
  font-size: var(--fs-sm);
  font-weight: 500;
  color: var(--c-text-1);
}

.swatches {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}

.swatch {
  width: 28px;
  height: 28px;
  padding: 0;
  border: 1px solid transparent;
  border-radius: 50%;
  background: var(--swatch);
  cursor: pointer;
  transition:
    transform var(--dur-fast) var(--ease-out),
    box-shadow var(--dur-fast) var(--ease-out);
}

.swatch:hover {
  transform: scale(1.08);
}

.swatch:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.swatch.on {
  box-shadow:
    0 0 0 2px var(--c-surface-2),
    0 0 0 4px var(--swatch);
}

/* 「不设颜色」：白底 + 一道斜线，与真实颜色区分开 */
.swatch.none {
  background:
    linear-gradient(
      to top right,
      transparent calc(50% - 1px),
      var(--c-danger) calc(50% - 1px),
      var(--c-danger) calc(50% + 1px),
      transparent calc(50% + 1px)
    ),
    var(--c-surface-1);
  border-color: var(--c-border);
}

.swatch.none.on {
  box-shadow:
    0 0 0 2px var(--c-surface-2),
    0 0 0 4px var(--c-border);
}

.ws-info {
  margin: 0;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.spacer {
  flex: 1;
}

.danger {
  color: var(--c-danger-ink);
}

.danger:hover:not(:disabled) {
  background: var(--c-danger-soft);
  color: var(--c-danger-ink);
}
</style>
