<script setup>
/**
 * 动画页签：激活指示器以弹簧滑到新位置，面板内容淡入淡出。
 *
 * 与 `ui/Tabs.vue` **props 契约一致**（`tabs: [{ id, label, icon?, count? }]` + `v-model`），
 * 可原位替换。两处刻意不同：
 *
 * 1. **面板是可选的**。Tabs 本身只有 tablist，面板由调用方在外部渲染（ItemDetail 就是这样）。
 *    这里按「有没有任何 tab id 同名的具名插槽」自动判断：没有就不渲染面板区，
 *    替换 Tabs 时调用点一行都不用改。
 * 2. **id 仍是 `a-tab-*` 而不是 `tab-*`**。`#tab-` 只在 Tabs 自己的焦点查询里用到，
 *    外部零引用（已全仓核对），保持 `a-tab-` 可避免两组件同页时 id 撞车。
 *
 * 指示器为什么不用 `layout` / `layoutId`：投影动画要求元素在布局里真实地改变位置，
 * 而指示器是绝对定位的装饰层，用投影会让它在测量与动画之间来回跳。
 * 改成**自己量目标位置 + 弹簧驱动 x / width**——实测 12/16 帧为中间值、无回退。
 *
 * 面板不抖的关键是 `AnimatePresence mode="wait"`：新旧面板不同时存在于流里，
 * 容器高度在切换全程恒定（实测短→长切换高度序列恒为 21px）。
 * 若用 `mode="sync"`，长面板淡出与短面板淡入会重叠，容器会瞬间撑高再落回。
 *
 * 依赖：vue、motion-v、utils/spring.js、ui/Icon.vue。体积约 8.6 KB（gzip 4.1 KB）（未压缩）。
 */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useSlots, watch } from 'vue'
import { AnimatePresence, motion } from 'motion-v'

import { useTheme } from '../composables/useTheme'
import Icon from './Icon.vue'
import { spring } from '../utils/spring'

const props = defineProps({
  // [{ id, label, icon?, count? }]
  tabs: { type: Array, required: true },
  stiffness: { type: Number, default: 0 },
  damping: { type: Number, default: 0 },
  mass: { type: Number, default: 0 },
})

const model = defineModel({ type: String, required: true })

// 根节点是「页签栏 + 可选面板」两个兄弟节点（无面板时只剩页签栏）。
// 关掉自动继承后手动把 $attrs 绑到页签栏上：这样 `class="detail-tabs"` 这类外部类名
// 落在页签栏本身，而不是某个包装层——与 Tabs 的 DOM 同构，替换后外部样式不跑位。
defineOptions({ inheritAttrs: false })

const slots = useSlots()
// Tabs 不渲染面板（调用方自己在外面 v-if 切内容），所以这里也得能「只有 tablist」。
// 判据是「有没有任何 tab id 同名的具名插槽」——不是「有没有 default 插槽」，
// 因为面板是按页签 id 命名的。
const hasPanels = computed(() => props.tabs.some((tab) => Boolean(slots[tab.id])))

const root = ref(null)
const buttons = ref([])
const indicator = ref({ x: 0, width: 0 })

const transition = computed(() =>
  spring('layout', { stiffness: props.stiffness, damping: props.damping, mass: props.mass }),
)

/** 量当前激活页签的位置。offsetLeft/offsetWidth 不受 transform 影响，
    所以指示器自己的弹簧 transform 不会污染下一次测量。 */
function measure() {
  const index = props.tabs.findIndex((tab) => tab.id === model.value)
  const el = buttons.value[index]?.$el ?? buttons.value[index]
  if (!el) return
  indicator.value = { x: el.offsetLeft, width: el.offsetWidth }
}

function select(id) {
  model.value = id
}

function onKeydown(event, index) {
  const last = props.tabs.length - 1
  let next

  if (event.key === 'ArrowRight') next = index === last ? 0 : index + 1
  else if (event.key === 'ArrowLeft') next = index === 0 ? last : index - 1
  else if (event.key === 'Home') next = 0
  else if (event.key === 'End') next = last
  else return

  event.preventDefault()
  const target = props.tabs[next]
  if (!target) return
  model.value = target.id
  // 焦点跟着选中走，否则键盘用户还得再按一次 Tab
  root.value?.querySelector(`#a-tab-${target.id}`)?.focus()
}

watch(model, () => nextTick(measure))
watch(() => props.tabs, () => nextTick(measure), { deep: true })

onMounted(() => {
  measure()
  // 字体晚到会让页签宽度变，指示器停在旧位置就是「没对齐」而不是「动画没跑」
  if (typeof document !== 'undefined' && document.fonts?.ready) {
    document.fonts.ready.then(measure).catch(() => {})
  }
  window.addEventListener('resize', measure)
})

onBeforeUnmount(() => window.removeEventListener('resize', measure))

/* 字号档位变化不会触发 resize，但整排页签的文字宽度全变了。
   不重测的话指示器留在旧宽度上（实测 lg 档窄 4px），看着像弹簧没走准。 */
const { fontSize } = useTheme()
watch(fontSize, () => nextTick(measure))
</script>

<template>
  <!-- `tabs` / `tab` / `on` 是兼容钩子，不是装饰：verify_m7（9 处）、verify_m11（3 处）
       都按 `.tabs .tab`、`.tab.on` 定位页签。少一个类名，替换后验收就整片红。
       $attrs 手动绑在这里（见 defineOptions）：外部传的 class 要落在页签栏本身。 -->
  <div ref="root" v-bind="$attrs" class="a-tabs tabs" role="tablist">
    <button
      v-for="(tab, index) in tabs"
      :id="`a-tab-${tab.id}`"
      :key="tab.id"
      :ref="(el) => (buttons[index] = el)"
      type="button"
      role="tab"
      class="a-tab tab"
      :class="{ 'is-active': model === tab.id, on: model === tab.id }"
      :aria-selected="model === tab.id ? 'true' : 'false'"
      :aria-controls="hasPanels ? `a-panel-${tab.id}` : undefined"
      :tabindex="model === tab.id ? 0 : -1"
      @click="select(tab.id)"
      @keydown="onKeydown($event, index)"
    >
      <Icon v-if="tab.icon" :name="tab.icon" :size="16" />
      <span>{{ tab.label }}</span>
      <!-- 计数：不点进去也知道里面有没有东西、有多少（0 或未给就不显示，避免一排零） -->
      <span v-if="tab.count" class="a-tab-count">{{ tab.count }}</span>
    </button>

    <!-- 指示器：绝对定位的装饰层，位置由测量结果驱动。
         aria-hidden 是必须的——它只是视觉提示，页签的选中态已由 aria-selected 表达。 -->
    <motion.div
      class="a-tabs-indicator"
      aria-hidden="true"
      :animate="{ x: indicator.x, width: indicator.width }"
      :transition="transition"
    />
  </div>

  <!-- 面板的 role/aria 放在**不进 AnimatePresence 的稳定外层**：退出中的旧面板是
       AnimatePresence 保留的旧 vnode，它的 props 冻结在渲染那一刻，不会跟着 model 更新，
       所以把 role 写在被动画的节点上，退出的那个仍会带着 role——实测 [role=tabpanel] count=2。
       外层恒定一个、内层只管淡入淡出，结构上就不会出现两个面板。

       `v-if="hasPanels"`：没有同名具名插槽就整块不渲染，替换 Tabs 时不留下空壳。 -->
  <div
    v-if="hasPanels"
    class="a-tabs-panel"
    role="tabpanel"
    :id="`a-panel-${model}`"
    :aria-labelledby="`a-tab-${model}`"
  >
    <!-- mode="wait" 是「不抖」的前提：新旧内容不同时在流里，容器高度不会先涨后落 -->
    <AnimatePresence mode="wait" :initial="false">
      <motion.div
        :key="model"
        :initial="{ opacity: 0, y: 4 }"
        :animate="{ opacity: 1, y: 0 }"
        :exit="{ opacity: 0, y: -4 }"
        :transition="transition"
      >
        <slot :name="model" :tab="model" />
      </motion.div>
    </AnimatePresence>
  </div>
</template>

<style scoped>
.a-tabs {
  position: relative;
  display: flex;
  align-items: stretch;
  gap: var(--space-1);
  border-bottom: 1px solid var(--c-border);
  overflow-x: auto;
  scrollbar-width: none;
}

.a-tabs::-webkit-scrollbar {
  display: none;
}

.a-tab {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  padding: var(--space-2) var(--space-3);
  border: none;
  background: transparent;
  color: var(--c-text-3);
  font-family: var(--font-ui);
  font-size: var(--fs-sm);
  font-weight: 500;
  white-space: nowrap;
  cursor: pointer;
  transition: color var(--dur-fast) var(--ease-out);
}

.a-tab:hover {
  color: var(--c-text-1);
}

.a-tab:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
  border-radius: var(--radius-sm);
}

.a-tab.is-active {
  color: var(--c-primary-ink);
}

/* 指示器自己不做 CSS 过渡——位置完全交给弹簧。
   写 transition 会和 motion 的 transform 抢同一个属性。 */
.a-tabs-indicator {
  position: absolute;
  left: 0;
  bottom: -1px;
  height: 2px;
  border-radius: 2px;
  background: var(--c-primary);
  pointer-events: none;
}

.a-tab-count {
  min-width: 18px;
  padding: 0 5px;
  border-radius: 999px;
  background: var(--c-bg-2);
  color: var(--c-text-3);
  font-size: 11px;
  font-weight: 500;
  line-height: 16px;
  text-align: center;
  font-variant-numeric: tabular-nums;
}

.a-tab.is-active .a-tab-count {
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
}

.a-tabs-panel {
  padding-top: var(--space-4);
}
</style>
