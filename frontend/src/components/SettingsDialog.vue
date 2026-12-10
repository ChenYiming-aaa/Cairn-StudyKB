<script setup>
/**
 * 设置窗口（M6 T6.5）：模态，宽 880 / 高 620，左侧 4 个 tab。
 *
 * 这个文件只负责「壳」：开合、tab 记忆。tab 的内容在 `components/settings/*`；
 * 「下载」是 M8 T8.4 补上的（组件按需安装）。
 *
 * 模态的三条无障碍底线**不再自己实现**，全部交给原生 `<dialog>` + showModal()：
 * 焦点圈定、Esc/返回手势、背景 inert、关闭时焦点还给打开它的按钮，浏览器都包了。
 * 自己要做的只剩两件：给窗口一个可访问名（aria-labelledby），以及关闭时把防抖中的改动推一次。
 */
import { computed, onBeforeUnmount, ref, watch } from 'vue'

import { useSettings } from '../composables/useSettings'
import { useUi } from '../composables/useUi'
import { closeDialog, settleDialog } from '../utils/dialogFade'
import Icon from '../ui/Icon.vue'
import AboutTab from './settings/AboutTab.vue'
import AppearanceTab from './settings/AppearanceTab.vue'
import DownloadsTab from './settings/DownloadsTab.vue'
import ModelTab from './settings/ModelTab.vue'

// 2026-11-22：四个 tab 原来各带一行 11px 副标题（「服务、Key、每个任务用谁」之类）。
// 页签名本身已经说清去哪儿，副标题只是把同一件事再讲一遍 —— 删掉，竖排导航只剩四个词。
const TABS = [
  { id: 'model', label: '模型' },
  { id: 'appearance', label: '外观' },
  { id: 'downloads', label: '下载' },
  // 「检查更新」只在这个页签里，叫「关于」没人会想到更新在这（M12 审计 §2 第 26 条）
  { id: 'about', label: '关于与更新' },
]

const { settingsOpen, settingsTab, closeSettings, setSettingsTab } = useUi()
const { flushNow } = useSettings()

const dlg = ref(null)

const current = computed(() => TABS.find((t) => t.id === settingsTab.value) || TABS[0])

/** 三种关法（Esc、点遮罩、点「关闭」）最后都走到这里：先落盘再同步状态 */
function onClose() {
  flushNow()
  if (settingsOpen.value) closeSettings()
}

watch(settingsOpen, (open) => {
  const node = dlg.value
  if (!node) return
  if (open) {
    /* 200ms 内「关掉又点开」：先掐掉上一轮淡出的收尾，
       否则新窗口带着 .is-closing 打开（透明但仍拦截点击），
       或者那个兜底计时器到点后把它关掉 */
    settleDialog(node)
    if (!node.open) node.showModal()
  }
  // 已经关掉时 close() 是空转，不会重入 onClose；关的那一侧先淡出 140ms 再 close()
  else if (!open && node.open) closeDialog(node)
})

onBeforeUnmount(() => {
  if (dlg.value?.open) dlg.value.close()
})
</script>

<template>
  <Teleport to="body">
    <!-- closedby="any"：点遮罩也能关（Esc 与返回手势本来就是模态的默认行为） -->
    <dialog
      ref="dlg"
      class="settings"
      closedby="any"
      aria-labelledby="settings-title"
      @close="onClose"
      @cancel.prevent="closeDialog(dlg)"
    >
      <!-- 标题与关闭收成一行：原来「设置」在左栏、「模型」+「关闭」在右栏顶部，
           手机上前者是三行叠着（设置 / 页签 / 内容标题+关闭），一屏高直接吃掉 140px。
           现在窗口只有一个标题，关闭固定在这一行的右端，不再跟着内容区标题走。 -->
      <header class="dlg-head">
        <h2 id="settings-title" class="dlg-title">设置</h2>
        <!-- autofocus：打开时光标落在这里，读屏先念标题再让人自己往内容区走 -->
        <button class="dlg-close" type="button" aria-label="关闭" autofocus @click="closeDialog(dlg)">
          <Icon name="x" :size="18" />
        </button>
      </header>

      <div class="dlg-main">
        <aside class="side">
          <nav class="tabs" role="tablist" aria-label="设置分类">
            <button
              v-for="tab in TABS"
              :key="tab.id"
              type="button"
              class="tab-btn"
              role="tab"
              :class="{ on: tab.id === current.id }"
              :aria-selected="tab.id === current.id"
              @click="setSettingsTab(tab.id)"
            >
              <span class="tab-label">{{ tab.label }}</span>
            </button>
          </nav>
          <p class="side-foot">改动即时保存</p>
        </aside>

        <section class="body">
          <div class="body-scroll" role="tabpanel" :aria-label="current.label">
            <ModelTab v-if="current.id === 'model'" />
            <AppearanceTab v-else-if="current.id === 'appearance'" />
            <DownloadsTab v-else-if="current.id === 'downloads'" />
            <AboutTab v-else-if="current.id === 'about'" />
          </div>

          <footer class="body-foot">
            <span>内容只存在本机；只会发给你配置的模型接口。</span>
          </footer>
        </section>
      </div>
    </dialog>
  </Teleport>
</template>

<style scoped>
/* display 只在打开时给：无条件写会把 dialog 的「关着」状态（display: none）盖掉 */
.settings[open] {
  display: flex;
  flex-direction: column;
  /* 进场动效与 ui/Dialog 同一套（原来这里是硬弹出来，全站唯一一个没有过渡的模态） */
  animation: settings-in var(--dur-overlay) var(--ease-out) backwards;
}

@keyframes settings-in {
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
  .settings[open] {
    animation: none;
  }
}

.settings {
  /* 2026-12-04：模型卡多了「模型能力清单」，880 宽的正文列每行只能放两个字就换行；
     放宽到 960，高度给到 680。两者都留了 48px 的窗口余量，小窗时自动收。 */
  width: min(960px, 100vw - 2 * var(--space-6));
  height: min(680px, 100vh - 2 * var(--space-6));
  margin: auto;
  overflow: hidden;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-bg-0);
  box-shadow: var(--shadow-md);
}

/* ── 顶部一行：标题 + 关闭 ──
   关闭按钮原来挂在内容区的标题行（「模型 / 外观 …」右边），语义上属于整个窗口却长在
   某个页签里；手机上那一行还与页签、窗口标题叠成三层。现在全站只有这一个关闭入口。 */
.dlg-head {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  height: 52px;
  padding: 0 var(--space-2) 0 var(--space-4);
  border-bottom: 1px solid var(--c-border);
}

.dlg-title {
  margin: 0;
  font-size: var(--fs-md);
  font-weight: 600;
}

.dlg-close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  border: 0;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--c-text-2);
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.dlg-close:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

/* autofocus 落在这里：指针/程序聚焦时不该出现一圈框，键盘过来才给焦点环。
   读屏靠 aria-labelledby 念标题，不靠这圈框。 */
.dlg-close:focus {
  outline: none;
}

.dlg-close:focus-visible {
  box-shadow: var(--focus-ring);
}

.dlg-main {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: 200px minmax(0, 1fr);
}

.side {
  display: flex;
  flex-direction: column;
  padding: var(--space-3);
  border-right: 1px solid var(--c-border);
  background: var(--c-bg-1);
}

.tabs {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.tab-btn {
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: var(--space-2) var(--space-3);
  border: 0;
  border-radius: var(--radius-sm);
  background: transparent;
  text-align: left;
}

.tab-btn:hover {
  background: var(--c-bg-2);
}

.tab-btn.on {
  background: var(--c-primary-soft);
}

.tab-label {
  font-size: var(--fs-sm);
  color: var(--c-text-1);
}

.tab-btn.on .tab-label {
  color: var(--c-primary-ink);
  font-weight: 600;
}

.side-foot {
  margin: auto 0 0;
  padding: 0 var(--space-2);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.body {
  display: flex;
  flex-direction: column;
  min-width: 0;
  min-height: 0;
}

.body-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: var(--space-4);
}

.body-foot {
  padding: var(--space-2) var(--space-4);
  border-top: 1px solid var(--c-border);
  background: var(--c-bg-1);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

/* ── 手机档 ──
   桌面的设置窗是「200px 竖排页签 + 正文」的双栏模态，最小 960×680；
   手机上这两个数字都超出屏幕，硬塞进去等于把正文列压成一条缝。
   改成整屏铺满：顶部一行标题+关闭，页签横排在下面，正文吃掉剩下的全部高度。 */
@media (max-width: 899px) {
  .settings {
    width: 100vw;
    max-width: 100vw;
    /* dvh：地址栏收起/展开时窗口高度会变，100vh 会让底部的说明条被顶出去 */
    height: 100dvh;
    max-height: 100dvh;
    margin: 0;
    border: 0;
    border-radius: 0;
  }

  /* 整屏铺满之后，对话框的上沿就是屏幕的上沿：刘海机上不加安全区，
     「设置」两个字会被状态栏压住 */
  .dlg-head {
    height: auto;
    min-height: 52px;
    padding: calc(var(--space-2) + env(safe-area-inset-top, 0px)) var(--space-2)
      var(--space-2) var(--space-3);
  }

  .dlg-close {
    width: 44px;
    height: 44px;
  }

  /* 桌面是「200px 竖排页签 + 正文」的 grid，切到单列后页签在上、正文在下。
     `.body` 必须自己 flex:1 —— 桌面上它是 grid 的第二列，高度由行撑着；
     换成 flex 列之后没有 flex 的话它就只剩内容那么高（外观页签内容短，
     正文底下的说明条会停在半空，下面露出 300px 背景）。 */
  .dlg-main {
    display: flex;
    flex-direction: column;
  }

  .body {
    flex: 1;
    min-height: 0;
  }

  .side {
    flex: none;
    padding: 0 var(--space-3);
    border-right: 0;
    background: var(--c-bg-0);
  }

  /* 页签从竖排换到一行横滑，用下划线代替胶囊：
     胶囊要 36px 高加外面一圈留白，四个页签就吃掉 60px；下划线只占 44px，
     而且选中态压在分隔线上，和顶栏导航是同一套语言。
     四个页签在 390 宽下正好排满，再多一个就横滑（不折行，折了正文要再让 40px）。 */
  .tabs {
    flex-direction: row;
    gap: var(--space-4);
    overflow-x: auto;
    border-bottom: 1px solid var(--c-border);
    scrollbar-width: none;
  }

  .tabs::-webkit-scrollbar {
    display: none;
  }

  .tab-btn {
    flex: none;
    min-height: 44px;
    justify-content: center;
    padding: 0;
    border-radius: 0;
    background: transparent;
    border-bottom: 2px solid transparent;
    /* 压在 .tabs 那条 1px 分隔线上，选中时看不到双线 */
    margin-bottom: -1px;
  }

  .tab-btn:hover,
  .tab-btn.on {
    background: transparent;
  }

  .tab-btn.on {
    border-bottom-color: var(--c-primary);
  }

  .tab-label {
    font-size: var(--fs-md);
  }

  .side-foot {
    display: none;
  }

  .body-scroll {
    padding: var(--space-3);
    /* 最后一块卡片与底部说明条之间留一口气：贴死会像被截断 */
    padding-bottom: var(--space-6);
  }

  /* 底部同理：全面屏的小白条会盖住这一行说明 */
  .body-foot {
    padding-bottom: calc(var(--space-2) + env(safe-area-inset-bottom, 0px));
  }
}
</style>
