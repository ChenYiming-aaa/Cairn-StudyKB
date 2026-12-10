<script setup>
import { onBeforeUnmount, ref, watch } from 'vue'

import { closeDialog, settleDialog } from '../utils/dialogFade'

import FileForm from './ingest/FileForm.vue'
import LinkForm from './ingest/LinkForm.vue'
import PasteForm from './ingest/PasteForm.vue'

/**
 * 采集面板（T2.8 建 → T9.8 收成两个入口）。
 *
 * 这一层只剩壳：切 tab、接拖放、把三个表单的结果往外递。
 * 「粘贴文本」是同步的（返回即入库），「文件与链接」是异步的（排队 + 轮询），
 * 两种节奏各自留在自己的组件里 —— 混在一个 878 行的文件里时，
 * 任何一处改动都要把三套状态机重新读一遍。
 *
 * 拖放挂在 dialog 上而不是虚线框里：拖到面板任何地方都该算数，
 * 只认虚线框的话，用户差 20 像素就白拖一次。
 *
 * 模态行为（焦点进窗/圈定/Esc/点遮罩/关窗还焦点）由原生 `<dialog>` 的 showModal() 提供。
 * 之前那版是手搓的：遮罩 div + 一个挂在不可聚焦 div 上的 `@keydown.esc`，
 * 于是 Esc 时灵时不灵，键盘焦点也一直留在被遮住的顶栏上。
 */
const props = defineProps({
  open: { type: Boolean, default: false },
  // 「你刚才在找什么」：检索零命中时由 `useUi.openPaste(seed)` 带进来，这里只做提示
  seed: { type: String, default: '' },
})
const emit = defineEmits(['close', 'created', 'existing', 'ingested', 'open', 'uploaded'])

const MODES = [
  { key: 'paste', label: '粘贴文本' },
  { key: 'more', label: '文件与链接' },
]

const mode = ref('paste')
const dragging = ref(false)
const uploading = ref(0)
const fileForm = ref(null)
const dlg = ref(null)

function onDrop(event) {
  dragging.value = false
  const files = event.dataTransfer?.files
  if (!files?.length) return
  mode.value = 'more'          // 拖进来就切到看得见进度的那一页
  fileForm.value?.addFiles(files)
}

watch(() => props.open, (open) => {
  const node = dlg.value
  if (!node) return
  if (open) {
    // 每次打开都回到第一页：上一次停在文件页、这次只想贴一段文字，不该多点一下
    mode.value = 'paste'
    dragging.value = false
    uploading.value = 0
    /* 200ms 内「关掉又点开」：先把上一轮淡出的收尾掐掉，
       否则新面板会带着半透明打开，或被那个兜底计时器直接关掉 */
    settleDialog(node)
    if (!node.open) node.showModal()
    return
  }
  if (node.open) closeDialog(node)
})

onBeforeUnmount(() => {
  if (dlg.value?.open) dlg.value.close()
})
</script>

<template>
  <Teleport to="body">
    <dialog
      ref="dlg"
      class="ingest"
      closedby="any"
      aria-label="采集内容"
      @close="emit('close')"
      @cancel.prevent="closeDialog(dlg)"
      @dragover.prevent="dragging = true"
      @dragleave.self="dragging = false"
      @drop.prevent="onDrop"
    >
      <header class="head">
        <h2>采集内容</h2>
        <nav class="tabs" aria-label="采集方式">
          <button
            v-for="m in MODES"
            :key="m.key"
            class="tab"
            :class="{ on: mode === m.key }"
            type="button"
            :aria-pressed="mode === m.key"
            :aria-label="m.label"
            @click="mode = m.key"
          >
            {{ m.label }}
          </button>
        </nav>
        <div class="grow" />
        <button class="btn btn-ghost btn-sm" type="button" aria-label="关闭采集面板" @click="closeDialog(dlg)">
          关闭
        </button>
      </header>

      <!-- 面板整体是拖放目标：拖动中给一圈虚线，说明「松手就会加进清单」 -->
      <div class="body" :class="{ drag: dragging }">
        <!-- 关掉面板会怎样，两种说法原来分处两地、结论相反。合并成面板顶部这一句，
             用户按「关闭」之前就能知道代价 -->
        <p class="close-note">关掉面板：上传会中断，链接与视频继续跑</p>
        <!-- 检索零命中点过来时，把「你在找什么」接上：不预填字段，只说明来意 -->
        <p v-if="seed && mode === 'paste'" class="seed-hint">
          接着刚才的检索：找到「{{ seed }}」相关的内容，贴进来就存成一条。
        </p>
        <PasteForm v-show="mode === 'paste'" @created="emit('created', $event)" />

        <template v-if="mode === 'more'">
          <FileForm
            ref="fileForm"
            @busy="uploading = $event"
            @saved="emit('uploaded', $event)"
            @open="emit('open', $event)"
          />
          <p v-if="uploading" class="foot-hint">
            正在上传的文件，面板关掉就会中断。等它传完再关。
          </p>
          <p class="split"><span>或者贴一个链接</span></p>
          <LinkForm
            @existing="emit('existing', $event)"
            @ingested="emit('ingested', $event)"
            @open="emit('open', $event)"
          />
        </template>
      </div>
    </dialog>
  </Teleport>
</template>

<style scoped>
/* display 只在打开时给：无条件写会盖掉 dialog 关闭时的 display: none */
.ingest[open] {
  display: flex;
  flex-direction: column;
  /* 与设置窗口、ui/Dialog 同一套进场：原来是硬弹出来的 */
  animation: ingest-in var(--dur-overlay) var(--ease-out) backwards;
}

@keyframes ingest-in {
  from {
    opacity: 0;
    transform: translateY(6px) scale(0.99);
  }

  to {
    opacity: 1;
    transform: none;
  }
}

@media (prefers-reduced-motion: reduce) {
  .ingest[open] {
    animation: none;
  }
}

.ingest {
  /* 遮罩比设置窗口浅一点：采集是高频动作，不该把整页压黑。
     原来这行是本地定义 `--dialog-backdrop`（那个变量只活在 dialog 选择器里、别处拿不到），
     现在是全局 soft 档，语义没变，但不再是一个只有本文件知道的名字。 */
  --overlay-scrim: var(--overlay-scrim-soft);
  width: min(720px, 100vw - 2 * var(--space-6));
  max-height: min(90vh, 100vh - 2 * var(--space-6));
  margin: auto;
  overflow: hidden;
  border-radius: var(--radius-md);
  background: var(--c-bg-1);
  box-shadow: var(--shadow-md);
}

.head {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  padding: var(--space-4) var(--space-6);
  border-bottom: 1px solid var(--c-border);
}

.head h2 {
  font-size: var(--fs-lg);
}

.tabs {
  display: flex;
  gap: var(--space-1);
  background: var(--c-bg-2);
  padding: 3px;
  border-radius: var(--radius-sm);
}

.tab {
  padding: var(--space-1) var(--space-3);
  border: 0;
  border-radius: 6px;
  background: transparent;
  font-size: var(--fs-sm);
  color: var(--c-text-2);
  /* 白块跟着切换淡过去；没有这条时选中态是「这里消失、那里出现」 */
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out),
    box-shadow var(--dur-fast) var(--ease-out);
}

.tab.on {
  background: var(--c-bg-1);
  color: var(--c-text-1);
  box-shadow: var(--shadow-sm, 0 1px 2px rgba(0, 0, 0, 0.08));
}

.body {
  padding: var(--space-4) var(--space-6) var(--space-6);
  overflow: auto;
  transition: outline-color var(--dur-fast);
  outline: 2px dashed transparent;
  outline-offset: -8px;
}

.body.drag {
  outline-color: var(--c-primary);
}

.grow {
  flex: 1;
}

.split {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  margin: var(--space-6) 0 var(--space-4);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.split::before,
.split::after {
  content: '';
  flex: 1;
  height: 1px;
  background: var(--c-border);
}

.foot-hint {
  margin: var(--space-2) 0 0;
  font-size: var(--fs-xs);
  color: var(--c-warning-ink);
}

/* 「接着刚才的检索」：一行淡提示，别抢粘贴框的注意力 */
.seed-hint {
  margin: 0 0 var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-sm);
  background: var(--c-bg-2);
  font-size: var(--fs-xs);
  line-height: 1.5;
  color: var(--c-text-2);
}

/* 一句底色话，不是警告：说的是「关掉之后会发生什么」，不拦人 */
.close-note {
  margin: 0 0 var(--space-3);
  font-size: var(--fs-xs);
  line-height: 1.5;
  color: var(--c-text-3);
}

/* ── 手机档 ──
   采集面板在手机上整屏铺满，而不是「720 宽、最高 90vh」的浮窗：
   粘贴框一聚焦就弹键盘，视口只剩一半，90vh 的浮窗会被键盘顶到只剩一条缝。
   整屏之后正文自己滚，键盘出现时只有正文区变矮，标题与页签不动。 */
@media (max-width: 899px) {
  .ingest {
    width: 100vw;
    max-width: 100vw;
    height: 100dvh;
    max-height: 100dvh;
    margin: 0;
    border-radius: 0;
  }

  /* 标题与「关闭」占一行，页签换到第二行铺满整宽 ——
     三样挤一行时，页签会被压成「粘贴 / 更多」两个 40px 的小块 */
  .head {
    flex-wrap: wrap;
    gap: var(--space-2);
    padding: calc(var(--space-3) + env(safe-area-inset-top, 0px)) var(--space-3) var(--space-3);
  }

  .head h2 {
    font-size: var(--fs-md);
  }

  .tabs {
    order: 3;
    width: 100%;
  }

  .tab {
    flex: 1;
    min-height: 36px;
    text-align: center;
  }

  .body {
    flex: 1;
    min-height: 0;
    /* 底部多留一档安全区：全面屏的 Home 条会压住最后一个输入框 */
    padding: var(--space-3) var(--space-3)
      calc(var(--space-6) + env(safe-area-inset-bottom, 0px));
  }

  .split {
    margin: var(--space-4) 0 var(--space-3);
  }
}
</style>
