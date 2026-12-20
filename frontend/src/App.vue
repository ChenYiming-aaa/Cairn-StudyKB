<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import { api, friendlyMessage } from './api/client'
import AccountDialog from './components/AccountDialog.vue'
import IngestPanel from './components/IngestPanel.vue'
import SettingsDialog from './components/SettingsDialog.vue'
import Icon from './ui/Icon.vue'
import MobileTabBar from './ui/MobileTabBar.vue'
import { useAccount } from './composables/useAccount'
import { installResponsiveLayout, useLayout } from './composables/useLayout'
import { useImmersive } from './composables/useImmersive'
import { useMobile } from './composables/useMobile'
import { useComponentInstall } from './composables/useComponentInstall'
import { useSettings } from './composables/useSettings'
import { useTasks } from './composables/useTasks'
import { useTheme } from './composables/useTheme'
import { useToast } from './composables/useToast'
import { useUi } from './composables/useUi'

const router = useRouter()
const route = useRoute()
// 手机档（≤899px）：顶栏换成「品牌 + 页面名 + 动作」，导航整组挪到底部
const isMobile = useMobile()
const { toasts, error: toastError, ok: toastOk, info: toastInfo, dismiss } = useToast()
const {
  pasteOpen, pasteSeed, openPaste, closePaste, requestRefresh, openItem, refreshTick,
  // T5.7：环境自检结果在顶栏与引导页之间共用一份
  envBlocking, setupDismissed, loadEnv,
  // T6.5：设置窗口（模态）由顶栏齿轮打开，状态在 useUi 里共享
  openSettings,
} = useUi()
// 主题（T6.7）：localStorage 已经在 theme-boot.js 里上过一次，这里用后端的真源对齐
const { load: loadSettings } = useSettings()
// 账号（v7）：顶栏入口 + 启动时恢复登录态（有令牌就确认并同步本机阅读记录）
const { user: accountUser, openAccount, init: initAccount } = useAccount()
const { adopt: adoptAppearance } = useTheme()
// T7.0：Ctrl+B 收左栏，Ctrl+Shift+B 收条目列表（T7.2 起列表按钮在顶栏）
const { toggle, isPanelCollapsed, setPanel } = useLayout()
// T7.4：任务挪到右侧图标组，角标是「未完成」（排队 + 进行中）
const { activeTasks, refreshTasks } = useTasks()
// 6-4：组件装完的全局通知（只在下载中有轮询）
const { watchNow } = useComponentInstall()

const backend = ref('checking')
const toastStack = ref(null)
// 静态演示版（github.io）：数据是抓下来的 fixture，生成类操作会返回 DEMO_OFFLINE。
// 正式构建里 VITE_DEMO 未设，这个常量恒为 false，整块提示被摇掉。
const isDemo = import.meta.env.VITE_DEMO === '1'
let uninstallResponsive = null

/**
 * 顶栏连接状态（v0.7 收口）：只留一枚状态图标，文字进 title 与可访问名称。
 * 改前是「图标 + 已连接」占一段字位，和右侧动作按钮抢宽度；状态不该是第三块按钮。
 */
const connLabel = computed(() =>
  backend.value === 'ok' ? '服务已连接' : backend.value === 'down' ? '服务未连接' : '正在检查服务连接'
)

/**
 * 手机档顶栏的那一个页面名。
 *
 * 桌面靠那排文字导航回答「我在哪儿」；手机档导航挪到底部之后，顶栏只剩品牌标，
 * 用户就失去了位置感。名字取路由 `meta.title`，找不到时退回品牌名。
 */
const pageTitle = computed(() => route.meta?.title || 'Cairn')

/**
 * 手机档「更多」菜单（2026-12-19）：顶栏原来并排四颗图标（任务 / 采集 / 账户 / 设置），
 * 三个纯图标入口既认不出也抢注意力。现在顶栏只留页名、采集与「更多」，
 * 任务中心 / 账户 / 设置收进带文字的菜单 —— 同一屏仍然只突出一个主动作。
 */
const moreOpen = ref(false)
function goTasks() {
  moreOpen.value = false
  router.push('/tasks')
}
function goAccount() {
  moreOpen.value = false
  openAccount()
}
function goSettings() {
  moreOpen.value = false
  openSettings()
}

// 沉浸模式（答题中）：底部导航收起，底部留一条 20px 的拉手把它叫回来
const {
  wanted: immersiveWanted,
  tucked: tabbarTucked,
  hint: immersiveHint,
  reveal: revealTabbar,
} = useImmersive()

/**
 * 拉手上的上滑：记起点，往上拖过 12px 就唤出。
 *
 * 用 `passive` 监听、不 `preventDefault` —— 这条拉手很矮，手指从它上面划出去
 * 其实是「接着滚内容」也很正常，拦掉滚动会让人以为页面卡住了。
 */
let grabStartY = 0

function onGrabStart(event) {
  grabStartY = event.touches?.[0]?.clientY ?? 0
}

function onGrabMove(event) {
  if (!grabStartY) return
  const dy = (event.touches?.[0]?.clientY ?? 0) - grabStartY
  if (dy < -12) {
    grabStartY = 0
    revealTabbar()
  }
}

/** 输入框里按 Ctrl+B 是「加粗」之类的编辑器语义，不该折叠侧栏 */
function isTyping(target) {
  if (!target || !target.tagName) return false
  const tag = target.tagName
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || target.isContentEditable
}

function onKeydown(event) {
  if (event.key === 'Escape' && moreOpen.value) {
    moreOpen.value = false
    document.querySelector('.m-more-btn')?.focus()
    return
  }
  if (!(event.ctrlKey || event.metaKey) || event.altKey) return
  if (isTyping(event.target)) return
  const key = String(event.key).toLowerCase()
  if (key === 'b') {
    event.preventDefault()
    toggle(event.shiftKey ? 'list' : 'sidebar')
    return
  }
  // T7.3：问答历史的入口键统一成 Ctrl+H（和列表/左栏一样是「收展一个侧栏」）
  if (key === 'h' && route.path === '/ask') {
    event.preventDefault()
    setPanel('chat', !isPanelCollapsed('chat'))
  }
}

onMounted(async () => {
  try {
    await api.health()
    backend.value = 'ok'
  } catch (err) {
    backend.value = 'down'
    toastError(friendlyMessage(err))
  }

  // T5.7：缺 Key / 缺 ffmpeg 时把用户送到引导页。只在**本机从没配过**时自动跳一次，
  // 点过「稍后再说」就不再打扰——顶栏那个黄色状态点会一直留着，随时能回去。
  await loadEnv()
  // 外观（主题/明暗/字号）的真源在 settings.json：首次启动或换机器时以它为准
  await loadSettings()
  adoptAppearance()
  const onSetup = router.currentRoute.value.path === '/setup'
  if (!onSetup && envBlocking.value.length && !setupDismissed.value) {
    router.push('/setup')
  }

  // T7.4：任务角标先对齐一次，之后靠 refreshTick / 切页 / 有未完成时的轮询更新
  refreshTasks()

  // v7：恢复账号登录态（401 会在内部清掉本地令牌）；不阻塞首屏
  initAccount()

  // 6-4：如果上一轮有组件没下完（或重启前正在装），从这里接管轮询；
  // 没在装就只问一次，不常驻
  watchNow()

  window.addEventListener('keydown', onKeydown)
  // 窗口 < 1200 自动收左栏（用户自己动过就不再抢方向盘）
  uninstallResponsive = installResponsiveLayout()

})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  if (uninstallResponsive) uninstallResponsive()
})

// 采集/整理落库、切页之后都可能有新任务进来，这两种时机顺手对齐角标
watch(refreshTick, refreshTasks)
watch(() => route.path, () => {
  moreOpen.value = false
  refreshTasks()
})

// 有提示才把通知区放进顶层，最后一条消失就收起来：
// 常开的 popover 会一直占着顶层，且空容器在顶层没有意义
watch(
  () => toasts.value.length,
  (count) => {
    const node = toastStack.value
    if (!node) return
    if (count && !node.matches(':popover-open')) node.showPopover()
    else if (!count && node.matches(':popover-open')) node.hidePopover()
  }
)

/** 提示的图标：与文案一起表达结果，不让颜色单独扛 */
const TOAST_ICON = { ok: 'check', error: 'alert', info: 'info' }

function onCreated(result) {
  closePaste()
  requestRefresh()
  toastOk(result.duplicated ? `这条已经在知识库里了，已帮你定位到「${result.title}」` : `「${result.title}」已存进知识库`)
  // 存完直接把用户送到那一条：以前只弹一句就关面板，用户还得自己回列表里翻。
  // 文件与链接两条路都有「去看看」，只有粘贴这条路没有 —— 现在三处一致。
  if (!result || !result.id) return
  router.push('/')
  openItem(result.id)
}

/** 链接已在库里：**不关面板**，面板会切成完成态让用户自己点「去看看」 */
function onExisting() {
  requestRefresh()
  toastInfo('这条已经在知识库里了，已帮你定位到它')
}

/** 网页抓取 / 视频转录落库完成：刷新列表，但**不关面板**——让用户看到「已存进」再自己关 */
function onIngested() {
  requestRefresh()
  toastOk('已存进知识库')
}

/** 「去看看」：关面板 → 切到知识库 → 选中刚入库的条目 */
function onOpen(itemId) {
  closePaste()
  requestRefresh()
  if (!itemId) return
  router.push('/')
  openItem(itemId)
}

</script>

<template>
  <div
    class="shell"
    :class="{
      'is-immersive': immersiveWanted,
      'is-immersive-open': immersiveWanted && !tabbarTucked,
    }"
  >
    <!-- 桌面导航轨（v0.7，画板 09/10）：64px 竖排，品牌标在最上；一级入口五个；
         底部是「今日 / 任务 / 采集 / 账户 / 设置」工具组。
         它替代了原来 52px 横顶栏 —— 一屏只留一个主角，导航安静待在左侧。 -->
    <aside v-if="!isMobile" class="rail" aria-label="主导航">
      <router-link to="/" class="rail-brand" aria-label="Cairn：回知识库">
        <img src="/logo.svg" alt="" width="36" height="36" />
      </router-link>

      <nav class="rail-nav" aria-label="主导航">
        <router-link to="/" class="rail-item" exact-active-class="on">
          <Icon name="library" :size="20" />
          <span>知识库</span>
        </router-link>
        <router-link to="/ask" class="rail-item" active-class="on">
          <Icon name="search" :size="20" />
          <span>检索</span>
        </router-link>
        <router-link to="/pages" class="rail-item" active-class="on">
          <Icon name="export" :size="20" />
          <span>学习页</span>
        </router-link>
        <router-link to="/practice" class="rail-item" active-class="on">
          <Icon name="practice" :size="20" />
          <span>练习</span>
        </router-link>
        <router-link to="/review" class="rail-item" active-class="on">
          <Icon name="review" :size="20" />
          <span>复习</span>
        </router-link>
        <router-link v-if="isDemo" to="/try" class="rail-item" active-class="on">
          <Icon name="play" :size="20" />
          <span>试用</span>
        </router-link>
      </nav>

      <div class="rail-spacer" />

      <div class="rail-tools">
        <router-link
          to="/dashboard"
          class="rail-item"
          active-class="on"
          title="今日：待整理、待复习与学习节奏"
          aria-label="今日"
        >
          <Icon name="today" :size="20" />
          <span>今日</span>
        </router-link>
        <router-link
          to="/tasks"
          class="rail-item"
          active-class="on"
          title="任务中心：采集和整理跑到哪了"
          aria-label="任务"
        >
          <Icon name="tasks" :size="20" />
          <span>任务</span>
          <span v-if="activeTasks" class="rail-badge">{{ activeTasks }}</span>
        </router-link>
        <button
          class="rail-item"
          type="button"
          title="采集内容"
          aria-label="采集内容"
          @click="openPaste()"
        >
          <Icon name="plus" :size="20" />
          <span>采集</span>
        </button>
        <button
          v-if="envBlocking.length"
          class="rail-item rail-env"
          type="button"
          title="还有一项没配好，点了去补"
          aria-label="还差一步，点了去补"
          @click="router.push('/setup')"
        >
          <Icon name="alert" :size="20" />
          <span>待配置</span>
        </button>
        <button
          class="rail-item acct-entry"
          :class="{ 'has-account': Boolean(accountUser) }"
          type="button"
          :title="accountUser ? `账户：${accountUser.account}` : '登录或注册：跨设备同步阅读记录'"
          :aria-label="accountUser ? `账户：${accountUser.account}` : '登录或注册'"
          @click="openAccount()"
        >
          <Icon name="user" :size="20" />
          <span>账户</span>
          <i v-if="accountUser" class="acct-dot" aria-hidden="true" />
        </button>
        <span class="rail-conn" :class="backend" role="img" :title="connLabel" :aria-label="connLabel">
          <Icon name="signal" :size="14" />
        </span>
        <button
          class="rail-item"
          type="button"
          title="设置：模型、外观、组件、关于"
          aria-label="设置"
          @click="openSettings()"
        >
          <Icon name="settings" :size="20" />
          <span>设置</span>
        </button>
      </div>
    </aside>

    <div class="shell-main">
      <!-- 手机档顶栏（≤899px）：品牌 + 页名 + 动作；导航整组交给底部五格 -->
      <header v-if="isMobile" class="topbar">
        <div class="brand">
          <img class="brand-mark" src="/logo.svg" alt="" width="22" height="22" />
          <span class="brand-name">Cairn</span>
        </div>

        <span class="m-title">{{ pageTitle }}</span>

        <div class="topbar-spacer" />

        <button
          v-if="envBlocking.length"
          class="env-flag"
          type="button"
          title="还有一项没配好，点了去补"
          aria-label="还差一步，点了去补"
          @click="router.push('/setup')"
        >
          <Icon name="alert" :size="16" />
          <span class="env-flag-text">还差一步</span>
        </button>

        <button
          class="nav-action nav-action-outline"
          type="button"
          aria-label="采集内容"
          @click="moreOpen = false; openPaste()"
        >
          <Icon name="plus" :size="16" />
          <span>采集内容</span>
        </button>

        <!-- 任务 / 账户 / 设置收进「更多」：图标带文字，少三颗纯图标 -->
        <button
          v-if="moreOpen"
          class="m-more-scrim"
          type="button"
          tabindex="-1"
          aria-label="关闭菜单"
          @click="moreOpen = false"
        />
        <div class="m-more">
          <button
            class="nav-icon m-more-btn"
            type="button"
            aria-haspopup="menu"
            :aria-expanded="moreOpen"
            aria-label="更多"
            @click="moreOpen = !moreOpen"
          >
            <Icon name="more" :size="20" />
            <i v-if="activeTasks" class="m-more-dot" aria-hidden="true" />
          </button>

          <Transition name="m-more">
            <div v-if="moreOpen" class="m-more-panel" role="menu" aria-label="更多">
              <button class="m-more-item" type="button" role="menuitem" @click="goTasks">
                <Icon name="tasks" :size="18" />
                <span>任务中心</span>
                <span v-if="activeTasks" class="task-count">{{ activeTasks }}</span>
              </button>
              <button
                class="m-more-item acct-entry"
                :class="{ 'has-account': Boolean(accountUser) }"
                type="button"
                role="menuitem"
                :title="accountUser ? `账户：${accountUser.account}` : '登录或注册：跨设备同步阅读记录'"
                :aria-label="accountUser ? `账户：${accountUser.account}` : '登录或注册'"
                @click="goAccount"
              >
                <Icon name="user" :size="18" />
                <span>账户</span>
                <i v-if="accountUser" class="acct-dot" aria-hidden="true" />
              </button>
              <button class="m-more-item" type="button" role="menuitem" @click="goSettings">
                <Icon name="settings" :size="18" />
                <span>设置</span>
              </button>
            </div>
          </Transition>
        </div>
      </header>

      <div class="page-host">
        <router-view v-slot="{ Component }">
          <Transition :name="isMobile ? 'page' : 'page-off'">
            <component :is="Component" :key="route.path" />
          </Transition>
        </router-view>
      </div>

      <!-- 底部导航：只在手机档挂载（不是隐藏）。桌面上它根本不存在，
           所以也没有「Tab 键穿过一排看不见的链接」的问题 -->
      <MobileTabBar v-if="isMobile" />

      <!-- 沉浸模式的拉手（答题时）：导航收起后，这条 20px 的窄边是**唯一**的入口。 -->
      <button
        v-if="isMobile && immersiveWanted"
        class="m-grab"
        :class="{ 'is-lifted': !tabbarTucked }"
        type="button"
        aria-label="显示底部导航"
        @click="revealTabbar"
        @touchstart.passive="onGrabStart"
        @touchmove.passive="onGrabMove"
        @touchend="grabStartY = 0"
      >
        <span class="m-grab-pill" aria-hidden="true" />
        <span v-if="immersiveHint" class="m-grab-hint">上滑显示导航</span>
      </button>

      <SettingsDialog />
      <AccountDialog />

      <IngestPanel
        :open="pasteOpen"
        :seed="pasteSeed"
        @close="closePaste()"
        @created="onCreated"
        @existing="onExisting"
        @ingested="onIngested"
        @uploaded="requestRefresh"
        @open="onOpen"
      />

      <div
        ref="toastStack"
        class="toast-stack"
        popover="manual"
        role="region"
        aria-label="操作结果"
        aria-live="polite"
      >
        <div
          v-for="item in toasts"
          :key="item.id"
          class="toast"
          :class="item.kind"
          @click="dismiss(item.id)"
        >
          <Icon :name="TOAST_ICON[item.kind] || 'info'" :size="16" />
          <span class="toast-text">{{ item.message }}</span>
        </div>
      </div>

      <!-- 静态演示横幅：常驻，不参与布局，避免遮挡内容 -->
      <div v-if="isDemo" class="demo-bar">
        <b>演示模式</b>
        <span>这里的内容是预先准备好的，不能新增或生成。</span>
        <router-link to="/try" class="demo-cta">用自己的 Key 真跑一遍</router-link>
        <span class="demo-sep">·</span>
        <a href="https://github.com/ChenYiming-aaa/Cairn-StudyKB/releases" target="_blank" rel="noreferrer">
          下载桌面版
        </a>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* ══ 桌面导航轨（64px）══
   替代原 52px 横顶栏：品牌标在上，五个一级入口竖排，底部是工具组。
   选中态 = 主色柔底胶囊 + 左侧 3px 主色竖条 + 加粗（不只靠颜色）。 */
.rail {
  flex: 0 0 64px;
  width: 64px;
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: 12px 0 10px;
  background: var(--c-bg-1);
  border-right: 1px solid var(--c-border);
  z-index: 50;
  overflow-y: auto;
  scrollbar-width: none;
}

.rail::-webkit-scrollbar {
  display: none;
}

.rail-brand {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 44px;
  height: 44px;
  margin-bottom: 10px;
  border-radius: 12px;
  flex: none;
}

.rail-brand img {
  display: block;
  width: 36px;
  height: 36px;
}

.rail-brand:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.rail-nav,
.rail-tools {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  width: 100%;
}

.rail-spacer {
  flex: 1 1 auto;
  min-height: var(--space-2);
}

.rail-item {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 3px;
  width: 56px;
  min-height: 46px;
  padding: 5px 0 4px;
  border: 0;
  border-radius: 10px;
  background: transparent;
  color: var(--c-text-2);
  font-family: var(--font-ui);
  font-size: 10px;
  line-height: 1.2;
  text-decoration: none;
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.rail-item:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.rail-item:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.rail-item.on {
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
  font-weight: 600;
}

.rail-item.on::before {
  content: '';
  position: absolute;
  left: 2px;
  top: 10px;
  bottom: 10px;
  width: 3px;
  border-radius: 2px;
  background: var(--c-primary);
}

.rail-badge {
  position: absolute;
  top: 3px;
  right: 5px;
  min-width: 16px;
  padding: 0 4px;
  border-radius: 999px;
  background: var(--c-primary);
  color: var(--c-on-primary);
  font-size: 10px;
  font-weight: 600;
  line-height: 16px;
  text-align: center;
  font-variant-numeric: tabular-nums;
}

.rail-env {
  color: var(--c-warning-ink);
}

.rail-conn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 24px;
  height: 20px;
  color: var(--c-text-3);
  flex: none;
}

.rail-conn.ok {
  color: var(--c-success-ink);
}

.rail-conn.down {
  color: var(--c-danger-ink);
}

.rail-conn.checking .icon {
  animation: conn-breathe 1.6s ease-in-out infinite;
}

.rail .acct-dot {
  right: 8px;
  top: 7px;
  bottom: auto;
  box-shadow: 0 0 0 2px var(--c-bg-1);
}

/* ── 顶栏 ──
   52px 高度不变（useLayout 与各页面的 scroll-margin 都依赖 --h-topbar）。
   层级靠「字重 + 图标 + 间距」建立，不靠加边框。
   2026-12-03：品牌副标「个人知识库」删掉——它是这条顶栏上唯一一个既不可点、
   也不随页面变化的字，除了把品牌撑宽没有别的作用；导航选中态从「整块浅绿底」
   改成「底部一道 2px 主色 + 文字变深」，六个导航项不再是一排色块。 */
.topbar {
  gap: var(--space-4);
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--fs-lg);
  font-weight: 600;
  letter-spacing: var(--ls-title);
  color: var(--c-text-1);
}

.brand-name {
  display: block;
  line-height: 1;
}

/* ── 导航 ── */
.nav {
  position: relative;
  display: flex;
  align-items: stretch;
  gap: var(--space-1);
  align-self: stretch;
  flex: none;
  white-space: nowrap;
}

/* 布局开关：两颗同款按钮收成一组（2px 缝），读起来是「同一件事的两个按钮」 */
.layout-tools {
  display: flex;
  align-items: center;
  gap: 2px;
  flex: none;
}

/* 顶栏里的分组竖线：两边靠负外边距吃掉一半 gap，视觉间距与普通按钮间距持平 */
.topbar-sep {
  width: 1px;
  height: 16px;
  margin-inline: calc(var(--space-1) * -1);
  background: var(--c-line-strong);
  flex: none;
}

.nav-item {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 0 var(--space-3);
  border-radius: var(--radius-sm);
  font-size: var(--fs-sm);
  font-weight: 500;
  color: var(--c-text-2);
  text-decoration: none;
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.nav-item:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.nav-item:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* 选中态：文字变深 + 一条滑过去的指示条。改前是 primary-soft 整块底色，
   与左栏选中行、状态徽标用的是同一个色，顶栏因此变成「一排浅绿色块」 */
.nav-item.on {
  background: transparent;
  color: var(--c-text-1);
  font-weight: 600;
}

/* 指示条只在这里出现一次，位置由 App 的 measureNav 量出来。
   写 transition 不如交给 left/width？—— 宽高变化会逐帧重排整条导航，
   而 transform 走合成层；两条属性都只用 transform 与 width，
   宽度用 --dur-enter 让「变宽变窄」也跟得上位移，不会先滑到再撑开。 */
.nav-rail {
  position: absolute;
  left: 0;
  bottom: 0;
  height: 2px;
  border-radius: 2px 2px 0 0;
  background: var(--c-primary);
  pointer-events: none;
  transition:
    transform var(--dur-enter) var(--ease-out),
    width var(--dur-enter) var(--ease-out);
}

.nav-item.on:hover {
  background: transparent;
}

/* ── 连接状态 ── */
.conn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

/* 连接状态（v0.7）：只剩一枚状态图标 + title / aria-label。
   改前「图标 + 已连接」是一段常驻文字，和导航、动作按钮抢同一条顶栏；
   状态是环境信息，不该读起来像第三个入口。 */
.conn {
  width: 24px;
  height: 24px;
  justify-content: center;
}

.conn.ok .icon {
  color: var(--c-success-ink);
}

.conn.down .icon {
  color: var(--c-danger-ink);
}

/* 连接中：图标轻微呼吸，表示「还在探测」而不是「已经好了」 */
.conn.checking .icon {
  animation: conn-breathe 1.6s ease-in-out infinite;
}

@keyframes conn-breathe {
  0%,
  100% {
    opacity: 1;
  }

  50% {
    opacity: 0.35;
  }
}

/* ── 右侧动作按钮 ── */
.nav-action {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 30px;
  padding: 0 var(--space-3);
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--c-text-2);
  font-family: var(--font-ui);
  font-size: var(--fs-sm);
  font-weight: 500;
  white-space: nowrap;
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.nav-action:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.nav-action:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* 采集入口：描边而非实心 —— 每屏唯一的实心主按钮让给正文里的主动作 */
.nav-action-outline {
  border-color: var(--c-border);
  background: var(--c-bg-1);
  color: var(--c-text-1);
}

.nav-action-outline:hover {
  border-color: var(--c-line-strong);
  background: var(--c-bg-1);
  color: var(--c-text-1);
}

.nav-action-outline:active {
  background: var(--c-bg-2);
}

.task-count {
  min-width: 16px;
  padding: 0 4px;
  /* 999px 而不是 8px：8px 只在两位数时"看起来像胶囊"（高度 16px 的一半），
     一旦计数变成三位数、元素被拉宽，8px 就露出上下平边；999px 在任何宽度都是胶囊 */
  border-radius: 999px;
  background: var(--c-primary);
  color: var(--c-on-primary);
  font-size: 10px;
  line-height: 16px;
  text-align: center;
  font-variant-numeric: tabular-nums;
}

/* 主按钮上的角标反过来用底色强调，避免两个同色块糊在一起 */
.nav-action-outline .task-count {
  background: var(--c-on-primary);
  color: var(--c-primary);
}

.nav-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  padding: 0;
  border: none;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--c-text-2);
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.nav-icon:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.nav-icon:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* 账户入口：已登录时右下角一枚小圆点（形状 + 可访问名称里的账号名一起表达状态） */
.acct-entry {
  position: relative;
}

.acct-dot {
  position: absolute;
  right: 5px;
  bottom: 5px;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--c-primary);
  box-shadow: 0 0 0 2px var(--c-bg-1);
}

/* 环境待配置：用警示色但保持低饱和，别把顶栏变成报警灯 */
.env-flag {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  margin-right: var(--space-1);
  padding: 2px var(--space-2);
  border: 1px solid var(--c-warning-border);
  border-radius: var(--radius-sm);
  background: var(--c-warning-soft);
  color: var(--c-warning-ink);
  font-family: var(--font-ui);
  font-size: var(--fs-xs);
  font-weight: 500;
  white-space: nowrap;
  cursor: pointer;
}

.env-flag:hover {
  border-color: var(--c-warning);
}

.env-flag:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* ── 通知条 ── */
.toast-stack {
  /* popover 的 UA 默认（居中、边框、底色、内边距）全部要清掉，位置仍贴右下 */
  position: fixed;
  inset: auto var(--space-6) var(--space-6) auto;
  width: fit-content;
  max-width: min(380px, 100vw - 2 * var(--space-6));
  margin: 0;
  padding: 0;
  border: 0;
  background: transparent;
  overflow: visible;
  z-index: 60;
}

/* display 只在打开时给：无条件写会盖过 UA 的 `[popover]:not(:popover-open){display:none}`，
   空的通知区就会一直以 display:flex 占在那儿 */
.toast-stack:popover-open {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.toast {
  display: flex;
  align-items: flex-start;
  gap: var(--space-2);
  max-width: 380px;
  padding: var(--space-3) var(--space-4);
  border-radius: var(--radius-sm);
  background: var(--c-surface-2);
  border: 1px solid var(--c-border);
  box-shadow: var(--elev-2);
  font-size: var(--fs-sm);
  line-height: var(--lh-body);
  color: var(--c-text-1);
  cursor: pointer;
  animation: slide-in var(--dur-enter) var(--ease-out);
}

/* 结果图标分色，文字保持正文色——颜色只做辅助，不做唯一线索 */
.toast.ok .icon {
  color: var(--c-success-ink);
}

.toast.error .icon {
  color: var(--c-danger-ink);
}

.toast.info .icon {
  color: var(--c-primary-ink);
}

.toast-text {
  display: block;
  min-width: 0;
}

@keyframes slide-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }

  to {
    opacity: 1;
    transform: none;
  }
}

/* ── 演示模式横幅 ── */
.demo-bar {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 55;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  padding: 6px var(--space-4);
  background: var(--c-warning-soft);
  border-top: 1px solid var(--c-warning-border);
  color: var(--c-warning-ink);
  font-size: var(--fs-xs);
  line-height: 1.4;
  text-align: center;
}

.demo-bar b {
  font-weight: 600;
}

.demo-bar span {
  color: var(--c-text-2);
}

.demo-bar a {
  color: var(--c-primary-ink);
  text-decoration: none;
  border-bottom: 1px solid currentColor;
}

/* 试用入口比「下载桌面版」更值得点：给它一个实心按钮的样子 */
.demo-bar a.demo-cta {
  padding: 1px var(--space-2);
  border: 1px solid var(--c-primary-border);
  border-radius: var(--radius-sm);
  background: var(--c-bg-1);
  color: var(--c-primary-ink);
  white-space: nowrap;
}

.demo-bar .demo-sep {
  color: var(--c-text-3);
}

/* ── 窄窗：先收不承载信息的字，导航保持一行 ── */
@media (max-width: 1180px) {
  .topbar {
    gap: var(--space-2);
    padding: 0 var(--space-4);
  }

  .nav-item {
    padding-left: var(--space-2);
    padding-right: var(--space-2);
  }

  .nav-action span:not(.task-count) {
    display: none;
  }

  .nav-action {
    padding: 0 var(--space-2);
  }
}

@media (prefers-reduced-motion: reduce) {
  .conn.checking .icon {
    animation: none;
  }

  /* 指示条仍然跟着走，只是不再滑：位置直接落在新页签上 */
  .nav-rail {
    transition: none;
  }

  .nav-action-outline:active {
    transform: none;
  }

  .toast {
    animation: none;
  }
}

/* ══ 手机档（≤899px）══
   顶栏从「品牌 + 五格文字导航 + 三组动作」收成「品牌 · 页名 …… 四个图标」。
   位置感的来源从导航换成页名，动作一个不少（连接状态、任务、采集、设置）。
   几何与安全区在 styles/mobile.css 里给，这里只管这一条顶栏内部怎么排。 */
@media (max-width: 899px) {
  /* gap 必须在这里改：`.topbar` 的桌面间距是本组件 scoped 里写的（0,2,0），
     styles/mobile.css 的裸类选择器压不过它。
     position + z-index 给「更多」菜单一层：遮罩盖页面，菜单盖遮罩。 */
  .topbar {
    position: relative;
    z-index: 60;
    gap: var(--space-1);
  }

  /* ── 更多菜单（任务 / 账户 / 设置）── */
  .m-more {
    position: relative;
    z-index: 2;
    display: flex;
  }

  .m-more-btn {
    position: relative;
  }

  .m-more-dot {
    position: absolute;
    top: 7px;
    right: 7px;
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: var(--c-primary);
    box-shadow: 0 0 0 2px var(--c-bg-1);
  }

  /* 透明遮罩：点菜单外任一处收起；顶栏留白在遮罩之上，仍能直接点「更多 / 采集」 */
  .m-more-scrim {
    position: fixed;
    inset: var(--h-topbar) 0 0 0;
    z-index: 1;
    padding: 0;
    border: 0;
    background: transparent;
  }

  .m-more-panel {
    position: absolute;
    top: calc(100% + 4px);
    right: 0;
    z-index: 2;
    min-width: 184px;
    display: flex;
    flex-direction: column;
    gap: 2px;
    padding: 6px;
    border: 1px solid var(--c-border);
    border-radius: var(--radius-md);
    background: var(--c-bg-1);
    box-shadow: var(--shadow-md);
  }

  .m-more-item {
    display: flex;
    align-items: center;
    gap: 10px;
    min-height: 44px;
    padding: 0 10px;
    border: 0;
    border-radius: var(--radius-sm);
    background: transparent;
    color: var(--c-text-1);
    font-family: var(--font-ui);
    font-size: var(--fs-md);
    text-align: left;
    white-space: nowrap;
    cursor: pointer;
  }

  .m-more-item .icon {
    flex: none;
    color: var(--c-text-2);
  }

  .m-more-item:hover {
    background: var(--c-bg-2);
  }

  .m-more-item:focus-visible {
    outline: none;
    box-shadow: var(--focus-ring-inset);
  }

  .m-more-item .task-count {
    margin-left: auto;
  }

  /* 登录小圆点：菜单行里从角落挪到行尾，和文字一排 */
  .m-more-item .acct-dot {
    position: static;
    flex: none;
    width: 7px;
    height: 7px;
    margin-left: auto;
    box-shadow: none;
  }

  .m-more-enter-active,
  .m-more-leave-active {
    transition:
      opacity var(--dur-overlay) var(--ease-out),
      transform var(--dur-overlay) var(--ease-out);
  }

  .m-more-enter-from,
  .m-more-leave-to {
    opacity: 0;
    transform: translateY(-4px);
  }

  .brand-name {
    display: none;
  }

  .m-title {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: var(--fs-md);
    font-weight: 600;
    letter-spacing: var(--ls-title);
    color: var(--c-text-1);
  }

  /* 页名之后把所有动作推到右边；标题自己吃掉中间的空 */
  .m-title + .topbar-spacer,
  .topbar-spacer {
    flex: 1;
  }

  /* 桌面那两条分组竖线在手机档没有意义（左右各只剩一组） */
  .topbar-sep {
    display: none;
  }

  /* 采集在知识库页交给页面自己的工具条（那一颗带字，就在列表上方）；
     其余页面没有别的入口，这颗留着 —— 由 `hideCollect` 决定渲染不渲染，
     这里不再用 display 藏，免得读屏与 Tab 键撞上一个看不见的主操作。 */
  .nav-action-outline {
    border-radius: 999px;
  }

  .env-flag {
    padding: 2px var(--space-1);
  }

  .env-flag-text {
    display: none;
  }

  /* 提示条：桌面贴右下，手机档要躲开底部导航，并占满可用宽度 */
  .toast-stack {
    inset: auto var(--space-3) calc(var(--tabbar-h) + var(--space-3)) var(--space-3);
    max-width: none;
  }

  .toast {
    max-width: none;
  }

  /* 沉浸时导航不在流里：提示条贴着那条拉手，别悬在屏幕中间 */
  .shell.is-immersive .toast-stack {
    bottom: calc(20px + env(safe-area-inset-bottom, 0px) + var(--space-3));
  }

  /* 唤出态：导航浮在底部，提示条要抬到它上面 */
  .shell.is-immersive-open .toast-stack {
    bottom: calc(var(--tabbar-h) + var(--space-3));
  }

  /* 演示横幅同理：贴着底部导航上沿，否则会把五格盖掉三格 */
  .demo-bar {
    bottom: var(--tabbar-h);
    flex-wrap: wrap;
    gap: var(--space-1) var(--space-2);
    padding: 6px var(--space-3);
  }
}

/* ── 沉浸模式的拉手 ──
   只在手机档、且页面请求沉浸时渲染。高度 20px：换来 44px 的正文空间
   （导航 64px 收走），同时留下一条看得见、摸得到的「这里还有东西」。
   安全区单独算在高度里，全面屏的小白条不会压住它。 */
.m-grab {
  flex: none;
  position: relative;
  display: grid;
  place-items: center;
  height: calc(20px + env(safe-area-inset-bottom, 0px));
  padding: 0 0 env(safe-area-inset-bottom, 0px);
  border: 0;
  border-top: 1px solid var(--c-border);
  background: var(--c-bg-1);
  /* 页面里沉底的动作条自己带 z-index（`.q-actions` 是 2，`position: sticky` 会生成层叠
     上下文），不抬起来的话那句「上滑显示导航」会被压在「先选一个再答」下面 ——
     两行字叠在一起，看着像渲染坏了。抬到内容之上、浮起态导航（40）之下。 */
  z-index: 35;
  -webkit-tap-highlight-color: transparent;
  touch-action: manipulation;
  transition: opacity var(--dur-fast) var(--ease-out);
}

/* 导航已经浮上来时它被压住：别在导航底下再留一条亮线 */
.m-grab.is-lifted {
  opacity: 0;
  pointer-events: none;
}

.m-grab-pill {
  width: 36px;
  height: 4px;
  border-radius: 999px;
  background: var(--c-text-3);
  opacity: 0.42;
}

/* 第一次进沉浸时的一句引导：浮在拉手上方，2.8s 后自己消失（pointer-events: none，
   不挡下面那颗「答完了」） */
.m-grab-hint {
  /* 与 20px 拉手同排（不再浮在上面压住提交按钮） */
  position: static;
  transform: none;
  font-size: 10px;
  line-height: 1.3;
  color: var(--c-text-3);
  white-space: nowrap;
  pointer-events: none;
  animation: m-grab-hint-in var(--dur-enter) var(--ease-out) backwards;
}

@keyframes m-grab-hint-in {
  from {
    opacity: 0;
  }

  to {
    opacity: 1;
  }
}

@media (max-width: 899px) {
  .m-grab {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
  }
}

/* ── 横屏：引导语搬进拉手那条 20px 的带子里 ──
   横屏的底部没有一块「空着的地方」给它：右边是粘在底部的「答完了」，左边是题干最后几行。
   浮在上方无论偏哪边都会盖住内容（实测会正好压在「先选一个再答」上）。
   这条带子本来就只有一个小圆角拉手，旁边正好空着 —— 让它们并排。 */
@media (max-width: 899px) and (orientation: landscape) {
  .m-grab {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: var(--space-2);
  }

  .m-grab-hint {
    position: static;
    bottom: auto;
    left: auto;
    transform: none;
    margin: 0;
    padding: 0;
    border: 0;
    background: transparent;
    box-shadow: none;
    /* 20px 的带子里放不下一圈 5px 的内边距 + 边框，这里只留字 */
    animation: none;
  }
}

/* ── 转场宿主 ──
   离场页要绝对定位才不会把新页往下推，所以需要一个定位父级。它取代了原先
   页面直接做 `.shell` 的 flex 子项：仍然是「占满顶栏与底栏之间、内部再纵向分」，
   各页根节点那句 `flex: 1; min-height: 0` 在这里照样成立。 */
.page-host {
  position: relative;
  display: flex;
  flex: 1 1 auto;
  flex-direction: column;
  min-height: 0;
}

/* ── 页面切换：进出重叠淡化 + 4px 位移 ──
   时长只走令牌：进场 --dur-enter(180)、退场 --dur-exit(110)。
   两段同时跑，退场短于进场 → 读起来是「旧的让开、新的落定」，
   总时长 = 180ms（不是 110 + 180）。 */
.page-enter-active {
  position: relative;
  z-index: 1;
  transition:
    opacity var(--dur-enter) var(--ease-out),
    transform var(--dur-enter) var(--ease-out);
}

/* 退场页留在原地淡出：脱离文档流，新页因此从第一帧就占满整个高度，
   不会出现「两页叠在流里 → 高度先涨后落 → 屏幕闪一下」。 */
.page-leave-active {
  position: absolute;
  inset: 0;
  z-index: 0;
  /* 淡出的那 110ms 里它已经不该接受点击了：否则连点两次会点到上一页的按钮 */
  pointer-events: none;
  transition:
    opacity var(--dur-exit) var(--ease-in),
    transform var(--dur-exit) var(--ease-in);
}

.page-enter-from {
  opacity: 0;
  transform: translateY(6px);
}

.page-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

@media (prefers-reduced-motion: reduce) {
  /* 减弱动效时不位移，只保留一次极短的透明度切换 —— 完全没有过渡会让
     「点了没反应」和「点错了」长得一样 */
  .page-enter-from,
  .page-leave-to {
    transform: none;
  }

  .m-more-enter-active,
  .m-more-leave-active {
    transition: none;
  }
}
</style>
