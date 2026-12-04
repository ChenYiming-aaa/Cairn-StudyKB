<script setup>
import DOMPurify from 'dompurify'
import { marked } from 'marked'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import { api, friendlyMessage } from '../api/client'
import { useToast } from '../composables/useToast'
import { useUi } from '../composables/useUi'
import { clearDraft, readDraft, writeDraft } from '../utils/noteDraft'

const props = defineProps({
  itemId: { type: Number, required: true },
  note: { type: String, default: '' },
})
const emit = defineEmits(['saved'])

const toast = useToast()
const { setEditorDirty } = useUi()

marked.setOptions({ gfm: true, breaks: true })

const mode = ref('split')
const draft = ref(props.note || '')
const html = ref('')
const dirty = ref(false)
const saving = ref(false)
// 从会话存储里捡回来的草稿：要有明显的「这不是我保存的内容」提示，否则用户会以为已经存过了
const restored = ref(false)

let renderTimer = null

const kept = readDraft(props.itemId)
if (kept !== null && kept !== (props.note || '')) {
  draft.value = kept
  dirty.value = true
  restored.value = true
  setEditorDirty(true)
}

const words = computed(() => draft.value.trim().length)

function render() {
  const source = draft.value || ''
  html.value = source ? DOMPurify.sanitize(marked.parse(source)) : ''
}

function scheduleRender() {
  clearTimeout(renderTimer)
  // M1 §6.9：防抖 500ms，不要每键入一次就渲染
  renderTimer = setTimeout(render, 500)
}

watch(draft, () => {
  dirty.value = draft.value !== (props.note || '')
  setEditorDirty(dirty.value)
  // 每一次改动都落一份：卸载钩子不一定跑得到（关窗、进程被杀），草稿不能只赌那一次
  if (dirty.value) writeDraft(props.itemId, draft.value)
  else clearDraft(props.itemId)
  scheduleRender()
})

watch(
  () => props.note,
  (value) => {
    // 外部刷新（重新整理 / 切换条目）时，只有本地没有未保存修改才覆盖草稿
    if (!dirty.value && value !== draft.value) {
      draft.value = value || ''
      render()
    }
  }
)

function save() {
  if (saving.value) return
  saving.value = true
  api
    .patchItem(props.itemId, { structured_note: draft.value })
    .then((result) => {
      dirty.value = false
      restored.value = false
      clearDraft(props.itemId)
      setEditorDirty(false)
      emit('saved', result)
      toast.ok(`笔记已保存，同时更新了 ${result.note_chunk_count} 个笔记片段`)
    })
    .catch((err) => toast.error(friendlyMessage(err)))
    .finally(() => {
      saving.value = false
    })
}

/** 放弃这次改动：回到已保存的那一版（草稿也一起清掉，否则下次打开又「恢复」回来） */
function discard() {
  draft.value = props.note || ''
  clearDraft(props.itemId)
  restored.value = false
  dirty.value = false
  setEditorDirty(false)
  render()
}

function onKeydown(event) {
  if ((event.ctrlKey || event.metaKey) && event.key === 's') {
    event.preventDefault()
    save()
  }
}

function onBeforeUnload(event) {
  if (!dirty.value) return
  event.preventDefault()
  event.returnValue = ''
}

onMounted(() => {
  render()
  window.addEventListener('beforeunload', onBeforeUnload)
  window.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  clearTimeout(renderTimer)
  setEditorDirty(false)
  window.removeEventListener('beforeunload', onBeforeUnload)
  window.removeEventListener('keydown', onKeydown)
})
</script>

<template>
  <div class="editor">
    <div class="editor-bar">
      <!-- 编辑 / 预览 / 分屏：一个分段控件，不用三颗独立按钮 —— 它们互斥，
           三颗按钮并排读起来像三个动作 -->
      <div class="modes" role="group" aria-label="编辑模式">
        <button
          v-for="item in [
            { key: 'edit', label: '编辑' },
            { key: 'preview', label: '预览' },
            { key: 'split', label: '分屏' },
          ]"
          :key="item.key"
          type="button"
          class="mode-btn"
          :class="{ on: mode === item.key }"
          :aria-pressed="mode === item.key"
          @click="mode = item.key"
        >
          {{ item.label }}
        </button>
      </div>

      <span class="words">{{ words }} 字</span>
      <span v-if="dirty" class="dirty">已修改 · 还没保存</span>
      <button
        class="btn btn-sm btn-primary save"
        type="button"
        :disabled="!dirty || saving"
        @click="save"
      >
        {{ saving ? '保存中…' : '保存笔记' }}
      </button>
    </div>

    <!-- 恢复草稿单独一行：它带着「放弃改动」这个动作，挤在工具条里会被保存按钮压住 -->
    <p v-if="restored" class="restored">
      恢复了一份没保存的草稿。
      <button class="btn btn-ghost btn-sm" type="button" @click="discard">放弃改动，回到已保存的版本</button>
    </p>

    <div class="editor-body" :class="mode">
      <section v-show="mode !== 'preview'" class="col">
        <header class="col-head">
          <span>Markdown</span>
        </header>
        <textarea
          v-model="draft"
          class="textarea"
          spellcheck="false"
          placeholder="# 一级标题&#10;&#10;## 小节&#10;- 要点"
          aria-label="笔记正文"
        />
      </section>

      <section v-show="mode !== 'edit'" class="col">
        <header class="col-head">
          <span>预览</span>
        </header>
        <div class="preview">
          <div v-if="html" class="prose" v-html="html" />
          <p v-else class="preview-empty">左侧写 Markdown，这里实时预览</p>
        </div>
      </section>
    </div>
  </div>
</template>

<style scoped>
.editor {
  display: flex;
  flex-direction: column;
  min-height: 0;
  height: 100%;
}

.editor-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2) var(--space-3);
  padding: var(--space-2) 0 var(--space-3);
  border-bottom: 1px solid var(--c-border);
}

.modes {
  display: flex;
  gap: 2px;
  padding: 2px;
  border-radius: var(--radius-sm);
  background: var(--c-bg-2);
}

.mode-btn {
  padding: 4px var(--space-3);
  border: none;
  border-radius: calc(var(--radius-sm) - 2px);
  background: transparent;
  color: var(--c-text-2);
  font-family: var(--font-ui);
  font-size: var(--fs-sm);
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.mode-btn:hover {
  color: var(--c-text-1);
}

.mode-btn.on {
  background: var(--c-surface-1);
  color: var(--c-text-1);
  font-weight: 600;
  box-shadow: var(--elev-1);
}

.mode-btn:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.words {
  margin-left: auto;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  font-variant-numeric: tabular-nums;
}

.dirty {
  font-size: var(--fs-xs);
  color: var(--c-warning-ink);
}

.save {
  margin-left: var(--space-1);
}

.restored {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
  margin: var(--space-2) 0 0;
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-sm);
  background: var(--c-warning-soft);
  color: var(--c-warning-ink);
  font-size: var(--fs-xs);
}

.editor-body {
  flex: 1;
  min-height: 0;
  display: grid;
  gap: var(--space-4);
  padding-top: var(--space-3);
}

.editor-body.edit,
.editor-body.preview {
  grid-template-columns: 1fr;
}

.editor-body.split {
  grid-template-columns: 1fr 1fr;
}

/* 详情栏在窄窗里只剩一半宽，再分两栏每边不到 200px：直接叠成一栏 */
@media (max-width: 1100px) {
  .editor-body.split {
    grid-template-columns: 1fr;
  }
}

.col {
  display: flex;
  flex-direction: column;
  min-height: 0;
  min-width: 0;
}

.col-head {
  display: flex;
  align-items: baseline;
  gap: var(--space-2);
  padding: 0 var(--space-1) var(--space-2);
  font-size: var(--fs-xs);
  font-weight: 600;
  color: var(--c-text-2);
}

.textarea {
  flex: 1;
  min-height: 0;
  height: auto;
  padding: var(--space-3) var(--space-4);
  font-family: var(--font-mono);
  font-size: var(--fs-sm);
  line-height: 1.8;
  background: var(--c-bg-1);
  resize: none;
}

.preview {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--space-4) var(--space-5);
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-bg-1);
}

.preview-empty {
  margin: 0;
  color: var(--c-text-3);
  font-size: var(--fs-sm);
}
</style>
