<script setup>
/**
 * 设置窗口（M6 T6.5）：模态，宽 960 / 高 700，顶部横向 4 个页签。
 *
 * 这个文件只负责「壳」：开合、tab 记忆。tab 的内容在 `components/settings/*`；
 * 「下载」是 M8 T8.4 补上的（组件按需安装）。
 *
 * 2026-12-16：换上一套固定深色 + 绯红的控制台皮肤（`.tac`，定义在 styles/tactical.css）。
 * 壳的结构也从「左侧竖排页签 + 右正文」改成参考图那种「顶部品牌区 + 横向页签 + 整块面板」；
 * 只换外观与排布，开合/无障碍/记忆 tab 的行为一律不动。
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
// 页签名本身已经说清去哪儿，副标题只是把同一件事再讲一遍 —— 删掉，只剩四个词。
const TABS = [
  { id: 'model', label: '模型', code: '01' },
  { id: 'appearance', label: '外观', code: '02' },
  { id: 'downloads', label: '下载', code: '03' },
  // 「检查更新」只在这个页签里，叫「关于」没人会想到更新在这（M12 审计 §2 第 26 条）
  { id: 'about', label: '关于与更新', code: '04' },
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
      class="settings tac"
      closedby="any"
      aria-labelledby="settings-title"
      @close="onClose"
      @cancel.prevent="closeDialog(dlg)"
    >
      <header class="dlg-head">
        <div class="brand">
          <span class="brand-tile" aria-hidden="true">
            <img src="/logo.svg" alt="" width="30" height="30" />
          </span>
          <div class="brand-text">
            <p class="tac-eyebrow">CAIRN <i>//</i> SETTINGS</p>
            <h2 id="settings-title" class="dlg-title">设置</h2>
            <p class="dlg-sub">模型、外观、下载与更新</p>
          </div>
        </div>

        <div class="head-side">
          <dl class="head-stats">
            <div class="stat">
              <dt>数据</dt>
              <dd>只在本机</dd>
            </div>
            <div class="stat">
              <dt>状态</dt>
              <dd class="ok"><i class="dot" aria-hidden="true"></i>正常</dd>
            </div>
          </dl>
          <!-- autofocus：打开时光标落在这里，读屏先念标题再让人自己往内容区走 -->
          <button class="dlg-close" type="button" aria-label="关闭" autofocus @click="closeDialog(dlg)">
            <Icon name="x" :size="18" />
          </button>
        </div>
      </header>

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
          <span class="tab-code" aria-hidden="true">{{ tab.code }}</span>
        </button>
      </nav>

      <div class="dlg-main">
        <section class="body">
          <div class="body-scroll" role="tabpanel" :aria-label="current.label">
            <ModelTab v-if="current.id === 'model'" />
            <AppearanceTab v-else-if="current.id === 'appearance'" />
            <DownloadsTab v-else-if="current.id === 'downloads'" />
            <AboutTab v-else-if="current.id === 'about'" />
          </div>

          <footer class="body-foot">
            <span class="foot-mark" aria-hidden="true"></span>
            <span>改动即时保存</span>
            <span class="foot-sep" aria-hidden="true">//</span>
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
    transform: translateY(8px) scale(0.992);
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
  width: min(980px, 100vw - 2 * var(--space-6));
  height: min(700px, 100vh - 2 * var(--space-6));
  margin: auto;
  padding: 0;
  overflow: hidden;
  border: 1px solid var(--tac-line);
  border-radius: var(--radius-md);
  background: var(--tac-dialog-bg);
  box-shadow: var(--tac-shadow-dialog);
  clip-path: polygon(
    var(--tac-cut) 0,
    100% 0,
    100% calc(100% - var(--tac-cut)),
    calc(100% - var(--tac-cut)) 100%,
    0 100%,
    0 var(--tac-cut)
  );
}

.settings::backdrop {
  background: var(--overlay-scrim);
  backdrop-filter: blur(3px);
}

/* ── 顶部品牌区 ── */
.dlg-head {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  padding: 18px 20px 14px;
  border-bottom: 1px solid var(--tac-line);
  background:
    linear-gradient(90deg, color-mix(in srgb, var(--c-primary) 10%, transparent), transparent 38%),
    linear-gradient(180deg, color-mix(in srgb, var(--c-text-1) 3%, transparent), transparent);
}

.brand {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
}

.brand-tile {
  flex: none;
  display: grid;
  place-items: center;
  width: 52px;
  height: 52px;
  border: 1px solid var(--tac-accent-line);
  background: linear-gradient(180deg, var(--tac-panel-3), var(--tac-inset));
  box-shadow:
    inset 0 0 18px var(--tac-accent-soft-2),
    0 0 18px var(--tac-accent-glow);
  clip-path: polygon(10px 0, 100% 0, 100% calc(100% - 10px), calc(100% - 10px) 100%, 0 100%, 0 10px);
}

.brand-tile img {
  display: block;
  border-radius: 5px;
}

.brand-text {
  min-width: 0;
}

.dlg-title {
  margin: 2px 0 0;
  font-size: 24px;
  font-weight: 800;
  line-height: 1.15;
  letter-spacing: 0.06em;
  color: var(--tac-text);
  text-shadow: 0 0 22px color-mix(in srgb, var(--c-primary) 18%, transparent);
}

.dlg-sub {
  margin: 3px 0 0;
  font-size: var(--fs-xs);
  color: var(--tac-text-2);
  line-height: 1.4;
}

.head-side {
  flex: none;
  display: flex;
  align-items: center;
  gap: 14px;
}

.head-stats {
  display: flex;
  margin: 0;
  gap: 0;
}

.stat {
  padding: 0 14px;
  border-left: 1px solid var(--tac-line);
}

.stat dt {
  font-family: var(--tac-mono);
  font-size: 10px;
  letter-spacing: 0.12em;
  color: var(--tac-text-3);
}

.stat dd {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 2px 0 0;
  font-size: var(--fs-xs);
  font-weight: 600;
  color: var(--tac-text);
  white-space: nowrap;
}

.stat dd.ok {
  color: var(--tac-green-ink);
}

.dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--tac-green);
  box-shadow: 0 0 8px var(--tac-green);
}

.dlg-close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 34px;
  height: 34px;
  padding: 0;
  border: 1px solid var(--tac-line-2);
  border-radius: var(--radius-md);
  background: linear-gradient(180deg, var(--tac-panel-3), var(--tac-inset));
  color: var(--tac-text-2);
  cursor: pointer;
  clip-path: polygon(6px 0, 100% 0, 100% calc(100% - 6px), calc(100% - 6px) 100%, 0 100%, 0 6px);
  transition:
    background var(--dur-fast) var(--ease-out),
    border-color var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.dlg-close:hover {
  border-color: var(--tac-accent-line);
  background: var(--tac-accent-soft);
  color: var(--tac-text);
}

/* autofocus 落在这里：指针/程序聚焦时不该出现一圈框，键盘过来才给焦点环。
   读屏靠 aria-labelledby 念标题，不靠这圈框。 */
.dlg-close:focus {
  outline: none;
}

.dlg-close:focus-visible {
  box-shadow: var(--tac-focus-inner);
}

/* ── 横向页签：与参考图一致，选中态左侧红竖条 + 底线发光 ── */
.tabs {
  flex: none;
  display: flex;
  align-items: stretch;
  gap: 2px;
  padding: 0 14px;
  overflow-x: auto;
  border-bottom: 1px solid var(--tac-line);
  background: color-mix(in srgb, var(--c-bg-0) 55%, transparent);
  scrollbar-width: none;
}

.tabs::-webkit-scrollbar {
  display: none;
}

.tab-btn {
  position: relative;
  flex: none;
  display: inline-flex;
  align-items: baseline;
  gap: 7px;
  min-height: 44px;
  padding: 0 18px 0 16px;
  border: 0;
  border-radius: var(--radius-md);
  background: transparent;
  color: var(--tac-text-3);
  text-align: left;
  transition:
    color var(--dur-fast) var(--ease-out),
    background var(--dur-fast) var(--ease-out);
}

.tab-btn:hover {
  background: var(--tac-hover);
  color: var(--tac-text);
}

.tab-btn:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 2px var(--tac-accent);
}

.tab-btn.on {
  background: linear-gradient(
    180deg,
    color-mix(in srgb, var(--c-primary) 16%, transparent),
    color-mix(in srgb, var(--c-primary) 3%, transparent)
  );
  color: var(--tac-text);
}

.tab-btn.on::before {
  content: '';
  position: absolute;
  top: 10px;
  bottom: 10px;
  left: 0;
  width: 3px;
  background: var(--tac-accent);
  box-shadow: 0 0 12px var(--tac-accent);
}

.tab-btn.on::after {
  content: '';
  position: absolute;
  right: 10px;
  bottom: -1px;
  left: 10px;
  height: 2px;
  background: linear-gradient(90deg, var(--tac-accent), color-mix(in srgb, var(--c-primary) 22%, transparent));
  box-shadow: 0 0 10px var(--tac-accent-glow);
}

.tab-label {
  font-size: var(--fs-md);
  font-weight: 500;
  white-space: nowrap;
}

.tab-btn.on .tab-label {
  font-weight: 700;
}

.tab-code {
  font-family: var(--tac-mono);
  font-size: 10px;
  letter-spacing: 0.04em;
  color: var(--tac-text-3);
}

.tab-btn.on .tab-code {
  color: var(--tac-accent-ink);
}

/* ── 正文 ── */
.dlg-main {
  flex: 1;
  min-height: 0;
  display: flex;
  padding: 14px 14px 0;
}

.body {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.body-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 16px 18px 14px;
  border: 1px solid var(--tac-line);
  border-bottom: 0;
  background:
    linear-gradient(180deg, color-mix(in srgb, var(--c-text-1) 2%, transparent), transparent 90px),
    var(--tac-bg);
  box-shadow: var(--tac-shadow-panel);
}

.body-foot {
  flex: none;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin: 0 -14px;
  padding: 9px 20px;
  border-top: 1px solid var(--tac-line);
  background: var(--tac-bg);
  font-family: var(--tac-mono);
  font-size: 11px;
  line-height: 1.5;
  color: var(--tac-text-3);
}

.foot-mark {
  width: 5px;
  height: 5px;
  background: var(--tac-accent);
  box-shadow: 0 0 8px var(--tac-accent);
}

.foot-sep {
  color: var(--tac-accent-ink);
}

/* ── 手机档：整屏铺满，页签横排在标题下面，正文吃掉剩下的全部高度 ── */
@media (max-width: 899px) {
  .settings {
    width: 100vw;
    max-width: 100vw;
    /* dvh：地址栏收起/展开时窗口高度会变，100vh 会让底部的说明条被顶出去 */
    height: 100dvh;
    max-height: 100dvh;
    margin: 0;
    border: 0;
    /* 整屏铺满后切角只会白丢四角，露出底下的页面 */
    clip-path: none;
  }

  .dlg-head {
    padding: calc(var(--space-2) + env(safe-area-inset-top, 0px)) var(--space-3) var(--space-2);
    gap: var(--space-2);
  }

  .brand {
    gap: 10px;
  }

  .brand-tile {
    width: 40px;
    height: 40px;
  }

  .brand-tile img {
    width: 24px;
    height: 24px;
  }

  .dlg-title {
    font-size: 20px;
  }

  .dlg-sub,
  .head-stats {
    display: none;
  }

  .dlg-close {
    width: 44px;
    height: 44px;
  }

  .tabs {
    padding: 0 var(--space-2);
  }

  .tab-btn {
    min-height: 44px;
    padding: 0 12px 0 12px;
  }

  .tab-label {
    font-size: var(--fs-sm);
  }

  .dlg-main {
    padding: 10px 10px 0;
  }

  .body-scroll {
    padding: 12px 12px 22px;
  }

  .body-foot {
    margin: 0 -10px;
    padding: 8px 12px calc(8px + env(safe-area-inset-bottom, 0px));
    font-size: 10px;
  }
}
</style>
