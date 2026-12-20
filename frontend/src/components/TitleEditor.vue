<script setup>
import { computed, nextTick, ref } from 'vue'

import { api, friendlyMessage } from '../api/client'
import { useToast } from '../composables/useToast'
import { halfWidth } from '../utils/format'

const props = defineProps({
  itemId: { type: Number, required: true },
  title: { type: String, default: '' },
  disabled: { type: Boolean, default: false },
})
const emit = defineEmits(['saved'])

// 20 个汉字宽，与整理 Agent、PATCH 同一口径（2026-11-06 裁决，2026-12-05 改按宽度算）。
// 不数 `length`：13 个汉字 + 9 个英文字符是合法标题，按字符数会误判超长
const MAX = 20
const toast = useToast()
const editing = ref(false)
const draft = ref('')
const saving = ref(false)
const inputEl = ref(null)
/** 已用掉多少个「字」：英文按半个字算，向上取整只为计数好看 */
const used = computed(() => Math.ceil(halfWidth(draft.value) / 2))
const tooLong = computed(() => halfWidth(draft.value) > MAX * 2)

async function start() {
  if (props.disabled || saving.value) return
  draft.value = props.title
  editing.value = true
  await nextTick()
  inputEl.value?.focus()
  inputEl.value?.select()
}

function cancel() {
  if (saving.value) return
  editing.value = false
}

async function save() {
  if (saving.value || !editing.value) return
  const next = draft.value.trim()
  if (!next) return cancel()
  if (next === props.title) return cancel()
  if (halfWidth(next) > MAX * 2) return toast.error(`标题最多 ${MAX} 个字，先截短一点再保存`)
  saving.value = true
  try {
    await api.patchItem(props.itemId, { title: next })
    editing.value = false
    toast.ok('标题已更新')
    emit('saved', next)
  } catch (err) {
    toast.error(friendlyMessage(err))
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="title-wrap">
    <input
      v-if="editing"
      ref="inputEl"
      v-model="draft"
      class="title-input"
      type="text"
      :disabled="saving"
      @keyup.enter="save"
      @keyup.esc="cancel"
      @blur="save"
    />
    <h1 v-else class="title" :title="title" @dblclick="start">{{ title }}</h1>

    <button v-if="!editing" class="edit" type="button" :disabled="disabled" title="改标题（双击标题也行）" @click="start">改</button>
    <span v-else class="count" :class="{ over: tooLong }">{{ used }}/{{ MAX }} · 回车保存</span>
  </div>
</template>

<style scoped>
.title-wrap {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: flex-start;
  justify-content: flex-start;
  gap: var(--space-2);
}

.title {
  flex: 0 1 auto;
  min-width: 0;
  max-width: 100%;
  font-family: var(--font-reading);
  font-size: 28px;
  font-weight: 600;
  line-height: 1.35;
  letter-spacing: 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  cursor: text;
}

.title-input {
  flex: 1;
  min-width: 0;
  font-family: var(--font-reading);
  font-size: 28px;
  font-weight: 600;
  color: var(--c-text-1);
  background: var(--c-bg-2);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  padding: 2px var(--space-2);
}

.edit {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 28px;
  min-height: 28px;
  margin-top: 4px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  background: none;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  padding: 2px 8px;
  cursor: pointer;
}

/* 手机档（390×844）：原先「改」实测只有 26×23，低于 44×44 触控标准 */
@media (max-width: 899px) {
  .edit {
    min-width: 44px;
    min-height: 44px;
    margin-top: 0;
    font-size: var(--fs-sm);
  }
}

.edit:hover {
  color: var(--c-text-1);
}

.count {
  flex: none;
  margin-top: 8px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  white-space: nowrap;
}

.count.over {
  color: var(--c-danger-ink);
}
</style>
