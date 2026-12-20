<script setup>
/**
 * 手机档底部导航（≤899px）。
 *
 * 和顶栏那排 `.nav` 是**同一批入口**，不是第二套信息架构：
 * 知识库 / 检索 / 学习页 / 练习 / 复习。桌面把导航放顶栏是因为鼠标横移便宜、
 * 且顶栏还能并排放采集与设置；手机上拇指够不到屏幕顶部，底部 5 格才是可达区。
 *
 * 三条必须守住的：
 * 1. **选中态不能只靠颜色**。这里用「胶囊底 + 主色 + 字重」三件事同时表达，
 *    并且给 `aria-current="page"`，色觉障碍与读屏都拿得到同一个结论。
 * 2. **触控区 ≥48px**。整格是 `<a>`，`min-height: 52px`，`touch-action: manipulation`
 *    去掉双击缩放带来的 300ms 延迟。
 * 3. **安全区**。`padding-bottom: env(safe-area-inset-bottom)` —— 全面屏底部的
 *    小白条会盖住最后一格的字，这不是审美问题，是点不点得到的问题。
 *
 * 胶囊指示器是**一条量出来的滑轨**，不是每格各长一条自己的底：切换时滑过去，
 * 与顶栏 `.nav-rail` 同一个手感（桌面那条是 2px 横线，这里是一块圆角底）。
 * 位置用 getBoundingClientRect 相对导航容器算，避免 offsetLeft 被定位祖先污染。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'

import { useImmersive } from '../composables/useImmersive'
import { useTheme } from '../composables/useTheme'
import Icon from './Icon.vue'

const TABS = [
  { to: '/', icon: 'library', label: '知识库' },
  { to: '/ask', icon: 'search', label: '检索' },
  { to: '/pages', icon: 'export', label: '学习页' },
  { to: '/practice', icon: 'practice', label: '练习' },
  { to: '/review', icon: 'review', label: '复习' },
]

const route = useRoute()
const navRef = ref(null)
const pill = ref({ x: 0, w: 0, ready: false })

// 答题时（练习页请求沉浸）整条收到屏幕外；手势唤出时它浮在内容之上
const { wanted, tucked } = useImmersive()

/* 改字号（设置里切「小/标准/大」，或平板默认就是「大」）会让五个标签重新分配宽度 */
const { fontSize } = useTheme()

/** 点某一格：交给 router 跳转
 *
 * 这里**不**先 `conceal()`。收起意味着 `tucked` 立刻变 true → 导航往下沉 180ms；
 * 紧接着练习页卸载、`setImmersive(false)` 又把它弹回来 180ms。于是「点一格离开答题页」
 * 会看到导航先沉下去再冒上来，正好压在页面转场上（2026-12-09 实测）。
 * 不收的话它保持浮在底边，换页后 `wanted` 变 false，浮起态解除、位置不变 —— 零位移。 */
function pick(navigate, event) {
  navigate(event)
}

/**
 * 哪些路由算「在哪一格下」。
 *
 * 不做成 router-link 的 active-class：`/dashboard` 与 `/tasks` 是从知识库点进去的
 * 子页面，`/exam/:id` 是从练习页进去的复核页 —— 它们不该让「知识库」或「练习」
 * 整格高亮成「你在这儿」（那会让人以为再点一下就回不去），所以这两类显式归到
 * 父级，而 `/setup`、`/motion-lab` 这类不给任何格高亮。
 */
const active = computed(() => {
  const path = route.path
  if (path === '/' || path === '/dashboard') return '/'
  if (path.startsWith('/exam')) return '/practice'
  const hit = TABS.find((tab) => tab.to !== '/' && path.startsWith(tab.to))
  return hit ? hit.to : ''
})

function measure() {
  const nav = navRef.value
  if (!nav) return
  const current = nav.querySelector('.mtb-item.on .mtb-icon')
  if (!current) {
    pill.value = { x: 0, w: 0, ready: false }
    return
  }
  const base = nav.getBoundingClientRect()
  const box = current.getBoundingClientRect()
  pill.value = { x: box.left - base.left, w: box.width, ready: true }
}

onMounted(() => {
  nextTick(measure)
  window.addEventListener('resize', measure)
  // 字体晚到会让标签变宽、整格重新分配宽度，指示器停在旧位置就是「没对齐」
  if (typeof document !== 'undefined' && document.fonts?.ready) {
    document.fonts.ready.then(measure).catch(() => {})
  }
})

onBeforeUnmount(() => window.removeEventListener('resize', measure))

watch(() => route.path, () => nextTick(measure))

/* 只监听 resize 是不够的：字号变化不触发 resize，胶囊会停在旧宽度上 ——
   比选中格窄 4px，看着就是「没对齐」。 */
watch(fontSize, () => nextTick(measure))
</script>

<template>
  <nav
    ref="navRef"
    class="mtb"
    :class="{ 'is-float': wanted, 'is-tucked': tucked }"
    :inert="tucked || undefined"
    aria-label="主导航"
  >
    <span
      v-if="pill.ready"
      class="mtb-pill"
      aria-hidden="true"
      :style="{ transform: `translateX(${pill.x}px)`, width: `${pill.w}px` }"
    />

    <RouterLink
      v-for="tab in TABS"
      :key="tab.to"
      v-slot="{ href, navigate }"
      :to="tab.to"
      custom
    >
      <a
        :href="href"
        class="mtb-item"
        :class="{ on: active === tab.to }"
        :aria-current="active === tab.to ? 'page' : undefined"
        @click="pick(navigate, $event)"
      >
        <span class="mtb-icon"><Icon :name="tab.icon" :size="22" /></span>
        <span class="mtb-label">{{ tab.label }}</span>
      </a>
    </RouterLink>
  </nav>
</template>

<style scoped>
.mtb {
  position: relative;
  flex: none;
  display: flex;
  align-items: stretch;
  gap: 0;
  padding: 6px 4px calc(6px + env(safe-area-inset-bottom, 0px));
  padding-left: max(4px, env(safe-area-inset-left, 0px));
  padding-right: max(4px, env(safe-area-inset-right, 0px));
  border-top: 1px solid var(--c-border);
  background: var(--c-bg-1);
  /* 顶部一条极轻的抬升：滚动内容贴到导航底下时，边界看得出来 */
  box-shadow: 0 -1px 0 rgb(35 33 28 / 0.02);
  z-index: 30;
  transition: transform var(--dur-enter) var(--ease-out);
}

/* ── 沉浸（答题中）──
   先退出文档流：外壳是 flex 列，导航不再占位，正文立刻多出 64px。
   再滑到屏幕外。浮起态（手势唤出）是 `position: fixed`，从底边滑上来**盖住**内容，
   不把正在读的题面往上顶 64px —— 答题中途重排一行都会让人丢读到的位置。 */
.mtb.is-float {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 40;
  box-shadow: 0 -8px 24px rgb(35 33 28 / 0.1);
}

.mtb.is-tucked {
  transform: translateY(100%);
  /* 屏幕外的不该再吃到点按：inert 管键盘与读屏，这里管手指 */
  pointer-events: none;
}

.mtb-item {
  flex: 1 1 0;
  min-width: 0;
  min-height: 52px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  padding: 4px 2px;
  border-radius: var(--radius-sm);
  color: var(--c-text-3);
  text-decoration: none;
  /* 去掉移动端点击高亮与双击缩放延迟：这是应用外壳，不是网页 */
  -webkit-tap-highlight-color: transparent;
  touch-action: manipulation;
  transition: color var(--dur-fast) var(--ease-out);
}

.mtb-item:active .mtb-icon {
  transform: scale(0.92);
}

.mtb-item:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* 选中态：主色 + 字重。颜色只是三件事里的一件，胶囊底和字重同时给 */
.mtb-item.on {
  color: var(--c-primary-ink);
}

.mtb-icon {
  position: relative;
  /* 胶囊是绝对定位的装饰层，默认会画在静态内容之上 —— 不抬 z-index 的话
     选中那一格的图标会被自己那块底盖掉（只剩一个空胶囊 + 一行字）。 */
  z-index: 1;
  display: grid;
  place-items: center;
  width: 46px;
  height: 26px;
  border-radius: 999px;
  transition: transform var(--dur-fast) var(--ease-out);
}

.mtb-label {
  max-width: 100%;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: 11px;
  line-height: 1.3;
  font-weight: 500;
  letter-spacing: 0.01em;
}

.mtb-item.on .mtb-label {
  font-weight: 600;
}

/* 滑轨：绝对定位的装饰层，位置由 measure 量出来。宽度也用 transition，
   否则「变宽变窄」会先滑到位再撑开（与顶栏 .nav-rail 同一条理由） */
.mtb-pill {
  position: absolute;
  top: 6px;
  left: 0;
  height: 26px;
  border-radius: 999px;
  background: var(--c-primary-soft);
  pointer-events: none;
  transition:
    transform var(--dur-enter) var(--ease-out),
    width var(--dur-enter) var(--ease-out);
}

@media (prefers-reduced-motion: reduce) {
  .mtb {
    transition: none;
  }

  .mtb-pill {
    transition: none;
  }

  .mtb-item:active .mtb-icon {
    transform: none;
  }
}
</style>
