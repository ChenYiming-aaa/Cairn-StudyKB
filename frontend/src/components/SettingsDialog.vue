<script setup>
/**
 * 设置窗口（v0.10 改版，2026-12-19）
 *
 * 壳的职责：开合、页签记忆、两个断点的外壳排布。页签内容在 `components/settings/*`。
 *
 * 新外观按 `docs/dev/设置页改版方案-v0.10.md` 与 Ardot 设计稿（12 个画板）落地：
 * - 桌面 ≥900px：1060×720 居中模态（圆角 16），顶栏 68（品牌标 + 「设置」+ 保存状态 + 关闭），
 *   左栏 224 分组导航（偏好 / 应用 + 底部服务状态卡），右栏单列内容（页签头 + 滚动区）。
 * - 手机 ≤899px：整屏铺满（100dvh），顶栏 52，胶囊页签横滑，内容单列，热区 ≥44。
 * - 不再挂 `.tac` 控制台皮肤：回到纸感令牌（bg / surface / primary），与全站一致。
 *
 * 模态的无障碍底线仍交给原生 `<dialog>` + showModal()：焦点圈定、Esc/返回手势、
 * 背景 inert、关闭时焦点归还触发按钮。这里只负责「关之前把防抖中的改动推一次」。
 */
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'

import { useSettings } from '../composables/useSettings'
import { useUi } from '../composables/useUi'
import { closeDialog, settleDialog } from '../utils/dialogFade'
import Icon from '../ui/Icon.vue'
import AboutTab from './settings/AboutTab.vue'
import AppearanceTab from './settings/AppearanceTab.vue'
import DownloadsTab from './settings/DownloadsTab.vue'
import ModelTab from './settings/ModelTab.vue'

// 「下载」页签按设计稿更名为「组件」（id 仍是 downloads：调用方 openSettings('downloads') / 本地记忆都沿用）
const TABS = [
  {
    id: 'model',
    label: '模型',
    icon: 'model',
    group: '偏好',
    sub: '每个任务用哪个模型',
    desc: '配置模型服务与每个任务用哪个模型；改动即时保存。',
  },
  {
    id: 'appearance',
    label: '外观',
    icon: 'appearance',
    group: '偏好',
    sub: '配色、明暗与字号',
    desc: '配色、明暗与字号；点一下立即生效并记住，换设备也在。',
  },
  {
    id: 'downloads',
    label: '组件',
    icon: 'components',
    group: '应用',
    sub: '可选组件，按需安装',
    desc: '按需下载的扩展：用到再装，不装不影响其它功能。',
  },
  {
    id: 'about',
    label: '关于与更新',
    icon: 'about',
    group: '应用',
    sub: '版本、更新与数据',
    desc: '这个版本是哪一版、数据存在哪、有没有更新。',
  },
]

const { settingsOpen, settingsTab, closeSettings, setSettingsTab, openSettings } = useUi()
const { flushNow, saving, savedAt, error: saveError } = useSettings()

const dlg = ref(null)

const current = computed(() => TABS.find((t) => t.id === settingsTab.value) || TABS[0])
const groups = computed(() => {
  const out = []
  for (const tab of TABS) {
    let g = out.find((item) => item.label === tab.group)
    if (!g) {
      g = { label: tab.group, tabs: [] }
      out.push(g)
    }
    g.tabs.push(tab)
  }
  return out
})

const saveText = computed(() => {
  if (saving.value) return '正在保存…'
  return savedAt.value ? '改动已保存' : '改动即时保存'
})

/** 切页签前先把防抖里的改动推出去（方案 §4：切页签 / 关窗前 flush） */
function pick(tab) {
  if (tab === current.value.id) return
  flushNow()
  setSettingsTab(tab)
}

/** 分组导航（↑/↓/Home/End）与手机页签条（←/→/Home/End）共用一套焦点移动 */
function onTabKeys(event) {
  const items = Array.from(dlg.value?.querySelectorAll('[role="tab"]') || []).filter(
    (el) => el.offsetParent !== null,
  )
  const idx = items.indexOf(document.activeElement)
  if (idx < 0) return
  let next = -1
  if (event.key === 'ArrowDown' || event.key === 'ArrowRight') next = (idx + 1) % items.length
  else if (event.key === 'ArrowUp' || event.key === 'ArrowLeft') next = (idx - 1 + items.length) % items.length
  else if (event.key === 'Home') next = 0
  else if (event.key === 'End') next = items.length - 1
  if (next < 0) return
  event.preventDefault()
  items[next].focus()
}

/** 三种关法（Esc、点遮罩、点「关闭」）最后都走到这里：先落盘再同步状态 */
function onClose() {
  flushNow()
  if (settingsOpen.value) closeSettings()
}

/** Ctrl / ⌘ + , 打开设置（设计稿流程 A） */
function onGlobalKey(event) {
  if (!(event.ctrlKey || event.metaKey) || event.altKey) return
  if (event.key !== ',') return
  event.preventDefault()
  if (!settingsOpen.value) openSettings()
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

onMounted(() => window.addEventListener('keydown', onGlobalKey))

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onGlobalKey)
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
      <!-- ── 桌面顶栏（68）：品牌标 + 「设置」+ 保存状态 + 关闭 ── -->
      <header class="dlg-head">
        <div class="brand">
          <img class="brand-logo" src="/logo.svg" alt="" width="28" height="28" />
          <h2 id="settings-title" class="dlg-title">设置</h2>
        </div>
        <div class="head-side">
          <button
            v-if="saveError"
            class="save-state bad"
            type="button"
            title="保存失败，点此重试"
            @click="flushNow()"
          >
            <i class="sdot" aria-hidden="true"></i>
            <span>保存失败，点此重试</span>
          </button>
          <span v-else class="save-state" :class="{ busy: saving }" role="status">
            <i class="sdot" aria-hidden="true"></i>
            <span>{{ saveText }}</span>
          </span>
          <!-- autofocus：打开时光标落在这里，读屏先念标题再让人自己往内容区走 -->
          <button class="dlg-close" type="button" aria-label="关闭" autofocus @click="closeDialog(dlg)">
            <Icon name="x" :size="18" />
          </button>
        </div>
      </header>

      <!-- ── 手机顶栏（52）：只在 ≤899px 出现 ── -->
      <header class="m-head">
        <h2 class="m-title">设置</h2>
        <div class="m-head-side">
          <button
            v-if="saveError"
            class="save-state bad"
            type="button"
            title="保存失败，点此重试"
            @click="flushNow()"
          >
            <i class="sdot" aria-hidden="true"></i>
            <span>点此重试</span>
          </button>
          <span v-else class="save-state" :class="{ busy: saving }" role="status">
            <i class="sdot" aria-hidden="true"></i>
            <span>{{ saving ? '保存中…' : '已保存' }}</span>
          </span>
          <button class="m-close" type="button" aria-label="关闭" @click="closeDialog(dlg)">
            <Icon name="x" :size="20" />
          </button>
        </div>
      </header>

      <!-- ── 手机胶囊页签（≤899px）：横滑，不换行 ── -->
      <nav class="m-tabs" role="tablist" aria-label="设置分类" @keydown="onTabKeys">
        <button
          v-for="tab in TABS"
          :key="tab.id"
          type="button"
          class="m-tab"
          role="tab"
          :class="{ on: tab.id === current.id }"
          :aria-selected="tab.id === current.id"
          @click="pick(tab.id)"
        >
          {{ tab.label }}
        </button>
      </nav>

      <div class="dlg-body">
        <!-- ── 桌面左栏（224）：分组导航 + 服务状态卡 ── -->
        <nav class="side" role="tablist" aria-label="设置分类" @keydown="onTabKeys">
          <div class="side-groups">
            <template v-for="group in groups" :key="group.label">
              <p class="group-label">{{ group.label }}</p>
              <button
                v-for="tab in group.tabs"
                :key="tab.id"
                type="button"
                class="nav-item"
                role="tab"
                :class="{ on: tab.id === current.id }"
                :aria-selected="tab.id === current.id"
                @click="pick(tab.id)"
              >
                <span class="nav-bar" aria-hidden="true"></span>
                <Icon :name="tab.icon" :size="20" />
                <span class="nav-text">
                  <span class="nav-name">{{ tab.label }}</span>
                  <span class="nav-sub">{{ tab.sub }}</span>
                </span>
              </button>
            </template>
          </div>
          <div class="side-foot">
            <span class="foot-line"><i class="sdot ok" aria-hidden="true"></i>服务正常</span>
            <span class="foot-note">改动即时保存 · 内容只在本机</span>
          </div>
        </nav>

        <div class="divider" aria-hidden="true"></div>

        <!-- ── 右侧内容：页签头 + 滚动区 ── -->
        <main class="main">
          <header class="tab-head">
            <h3 class="tab-title">{{ current.label }}</h3>
            <p class="tab-desc">{{ current.desc }}</p>
          </header>
          <div class="body-scroll" role="tabpanel" :aria-label="current.label">
            <ModelTab v-if="current.id === 'model'" />
            <AppearanceTab v-else-if="current.id === 'appearance'" />
            <DownloadsTab v-else-if="current.id === 'downloads'" />
            <AboutTab v-else-if="current.id === 'about'" />
          </div>
        </main>
      </div>
    </dialog>
  </Teleport>
</template>

<style scoped>
/* display 只在打开时给：无条件写会把 dialog 的「关着」状态（display: none）盖掉 */
.settings[open] {
  display: flex;
  flex-direction: column;
  animation: settings-in var(--dur-enter) var(--ease-out) backwards;
}

@keyframes settings-in {
  from {
    opacity: 0;
    transform: translateY(6px) scale(0.985);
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
  width: min(1060px, 100vw - 48px);
  height: min(720px, 100vh - 32px);
  margin: auto;
  padding: 0;
  overflow: hidden;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-lg);
  background: var(--c-surface-1);
  color: var(--c-text-1);
  box-shadow: 0 18px 48px rgb(35 33 28 / 18%);
}

.settings::backdrop {
  background: var(--overlay-scrim);
  backdrop-filter: blur(3px);
}

/* ── 桌面顶栏（68） ── */
.dlg-head {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  height: 68px;
  padding: 0 24px;
  background: var(--c-surface-1);
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
}

.brand-logo {
  display: block;
  border-radius: 8px;
}

.dlg-title {
  margin: 0;
  font-family: var(--font-reading);
  font-size: 20px;
  font-weight: 600;
  line-height: 28px;
  letter-spacing: 0.02em;
  color: var(--c-text-1);
}

.head-side {
  flex: none;
  display: flex;
  align-items: center;
  gap: 14px;
}

.save-state {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0;
  border: 0;
  background: none;
  font-family: var(--font-ui);
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
  white-space: nowrap;
}

button.save-state {
  cursor: pointer;
  color: var(--c-danger-ink);
}

button.save-state:hover {
  text-decoration: underline;
  text-underline-offset: 2px;
}

.sdot {
  flex: none;
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--c-success);
}

.save-state.busy .sdot {
  background: var(--c-warning);
}

.save-state.bad .sdot {
  background: var(--c-danger);
}

.dlg-close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 36px;
  padding: 0;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-surface-1);
  color: var(--c-text-2);
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    border-color var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.dlg-close:hover {
  background: var(--c-bg-0);
  border-color: var(--c-line-strong);
  color: var(--c-text-1);
}

/* autofocus 落在这里：指针/程序聚焦时不该出现一圈框，键盘过来才给焦点环 */
.dlg-close:focus {
  outline: none;
}

.dlg-close:focus-visible,
.save-state:focus-visible,
.nav-item:focus-visible,
.m-tab:focus-visible,
.m-close:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* 手机专用节点在桌面不出现 */
.m-head,
.m-tabs {
  display: none;
}

/* ── 主体：左栏 224 + 分隔线 1 + 右栏撑满 ── */
.dlg-body {
  flex: 1;
  min-height: 0;
  display: flex;
}

.side {
  flex: none;
  width: 224px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 14px;
  padding: 14px 12px;
  background: var(--c-bg-0);
}

.side-groups {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-height: 0;
}

.group-label {
  margin: 10px 0 0;
  padding: 0 10px;
  height: 26px;
  display: flex;
  align-items: center;
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: 0.08em;
  color: var(--c-text-3);
}

.group-label:first-child {
  margin-top: 0;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  padding: 8px 12px;
  border: 0;
  border-radius: 10px;
  background: transparent;
  color: var(--c-text-3);
  text-align: left;
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.nav-item:hover {
  background: color-mix(in srgb, var(--c-text-1) 4%, transparent);
}

.nav-item.on {
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
}

.nav-bar {
  flex: none;
  width: 3px;
  height: 22px;
  border-radius: 2px;
  background: transparent;
}

.nav-item.on .nav-bar {
  background: var(--c-primary);
}

.nav-text {
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-name {
  font-size: var(--fs-md);
  font-weight: 500;
  line-height: 21px;
  color: var(--c-text-2);
  white-space: nowrap;
}

.nav-item.on .nav-name {
  font-weight: 600;
  color: var(--c-primary-ink);
}

.nav-sub {
  font-size: var(--fs-xs);
  line-height: 16px;
  color: var(--c-text-3);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.side-foot {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 12px;
  border: 1px solid var(--c-border);
  border-radius: 10px;
  background: var(--c-surface-1);
}

.foot-line {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: var(--fs-xs);
  font-weight: 600;
  line-height: 18px;
  color: var(--c-text-1);
}

.foot-note {
  font-size: 11px;
  line-height: 16px;
  color: var(--c-text-3);
}

.divider {
  flex: none;
  width: 1px;
  background: var(--c-border);
}

/* ── 右侧内容：页签头 + 滚动区 ── */
.main {
  flex: 1;
  min-width: 0;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 16px 32px 14px;
}

.tab-head {
  flex: none;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.tab-title {
  margin: 0;
  font-family: var(--font-reading);
  font-size: 24px;
  font-weight: 600;
  line-height: 32px;
  letter-spacing: 0.02em;
  color: var(--c-text-1);
}

.tab-desc {
  margin: 0;
  font-size: var(--fs-sm);
  line-height: 20px;
  color: var(--c-text-2);
}

.body-scroll {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  scrollbar-width: thin;
}

/* ── 手机档（≤899px）：整屏铺满 ── */
@media (max-width: 899px) {
  .settings {
    width: 100vw;
    max-width: 100vw;
    /* dvh：地址栏收起/展开时窗口高度会变，100vh 会把底部内容顶出去 */
    height: 100dvh;
    max-height: 100dvh;
    margin: 0;
    border: 0;
    border-radius: 0;
    box-shadow: none;
  }

  .dlg-head,
  .side,
  .divider {
    display: none;
  }

  .m-head {
    flex: none;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: var(--space-2);
    min-height: 52px;
    padding: calc(4px + env(safe-area-inset-top, 0px)) 6px 4px 16px;
  }

  .m-title {
    margin: 0;
    font-family: var(--font-reading);
    font-size: 20px;
    font-weight: 600;
    line-height: 28px;
    color: var(--c-text-1);
  }

  .m-head-side {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .m-close {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 44px;
    height: 44px;
    padding: 0;
    border: 0;
    border-radius: 22px;
    background: transparent;
    color: var(--c-text-1);
    cursor: pointer;
  }

  .m-close:hover {
    background: color-mix(in srgb, var(--c-text-1) 5%, transparent);
  }

  .m-tabs {
    flex: none;
    display: flex;
    align-items: center;
    gap: 8px;
    height: 52px;
    padding: 0 16px;
    overflow-x: auto;
    scrollbar-width: none;
  }

  .m-tabs::-webkit-scrollbar {
    display: none;
  }

  .m-tab {
    position: relative;
    flex: none;
    height: 36px;
    padding: 0 14px;
    border: 1px solid var(--c-border);
    border-radius: 999px;
    background: var(--c-surface-1);
    color: var(--c-text-2);
    font-family: var(--font-ui);
    font-size: var(--fs-sm);
    font-weight: 500;
    line-height: 34px;
    white-space: nowrap;
    cursor: pointer;
    transition:
      background var(--dur-fast) var(--ease-out),
      border-color var(--dur-fast) var(--ease-out),
      color var(--dur-fast) var(--ease-out);
  }

  /* 36 高的胶囊用伪元素把可点区撑到 44，不改变视觉高度 */
  .m-tab::after {
    content: '';
    position: absolute;
    inset: -4px 0;
  }

  .m-tab.on {
    border-color: var(--c-primary-border);
    background: var(--c-primary-soft);
    color: var(--c-primary-ink);
    font-weight: 600;
  }

  .dlg-body {
    flex-direction: column;
  }

  .main {
    gap: 12px;
    padding: 4px 16px calc(16px + env(safe-area-inset-bottom, 0px));
  }

  .tab-head {
    display: none;
  }

  .body-scroll {
    padding-bottom: 8px;
  }
}
</style>
