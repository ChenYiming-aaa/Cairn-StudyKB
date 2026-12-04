<script setup>
/**
 * 图标变形按钮：在 Menu 与 X 之间做 SVG 路径变形。
 *
 * **路径必须结构同构**（都是 `M n n L n n`，命令序列与数字个数完全一致）。
 * motion-v 的 `d` 走 `mixComplex` 逐位插值数字，结构不同就退化成瞬切——
 * 实测 `M4 6.5h16` → `M6.2 6.2l11.6 11.6`（h vs l、3 个数字 vs 4 个）零中间帧，
 * 改成同构后 15/16 帧为中间值。所以下面三行都不能改写成 h/v 简写。
 *
 * 几何沿用图标集的 24×24 画布与 1.75 描边（见 index.html 的 symbol 注释），
 * 不引入 lucide-vue-next：本项目图标是自建 sprite，多一套图标源就多一处会漂。
 *
 * 依赖：vue、motion-v、utils/spring.js。体积约 4.3 KB（gzip 2.3 KB）（未压缩）。
 */
import { computed } from 'vue'
import { motion } from 'motion-v'

import { spring } from '../utils/spring'
import { prefersReducedMotion } from '../utils/motion'

// 双向绑定：父组件给 open 时受控，不给时组件自己也能切换。
// 只用 props + emit('toggle') 的话，父组件不接就永远停在初始态（实测踩过）。
const open = defineModel('open', { type: Boolean, default: false })

const props = defineProps({
  size: { type: [Number, String], default: 20 },
  // 没有可访问名称的图标按钮是键盘/读屏用户无法使用的控件，所以必填
  label: { type: String, required: true },
  // 弹簧参数按组件覆盖；留空用 bouncy 预设
  stiffness: { type: Number, default: 0 },
  damping: { type: Number, default: 0 },
  mass: { type: Number, default: 0 },
})

const emit = defineEmits(['toggle'])

const px = computed(() => {
  const n = Number(props.size)
  return Number.isFinite(n) ? n : 20
})

const transition = computed(() =>
  spring('bouncy', { stiffness: props.stiffness, damping: props.damping, mass: props.mass }),
)

/**
 * 手势不读 prefers-reduced-motion——`spring()` 只把 transition 归零，
 * whilePress / whileHover 仍会照常缩放（实测：减少动效下按钮仍从 90 缩到 85）。
 * 所以按压反馈要自己判一次。
 */
const reduced = prefersReducedMotion()

function toggle() {
  open.value = !open.value
  emit('toggle', open.value)
}

/**
 * 三条线在 Menu 与 X 之间的两端坐标。
 * 中间那条在 X 态收成一个点（12,12）并淡出——同构要求它也占 4 个数字，
 * 所以不能删掉，只能让它退化。
 */
const LINES = [
  { closed: [4, 6.5, 20, 6.5], open: [6.2, 6.2, 17.8, 17.8] },
  { closed: [4, 12, 20, 12], open: [12, 12, 12, 12] },
  { closed: [4, 17.5, 20, 17.5], open: [17.8, 6.2, 6.2, 17.8] },
]

const toPath = (coords) => `M${coords[0]} ${coords[1]} L${coords[2]} ${coords[3]}`

const paths = computed(() =>
  LINES.map((line) => ({
    closed: toPath(line.closed),
    open: toPath(line.open),
  })),
)
</script>

<template>
  <motion.button
    type="button"
    class="morph-icon"
    :aria-expanded="open"
    :aria-label="label"
    :title="label"
    :while-press="reduced ? undefined : { scale: 0.9 }"
    :transition="transition"
    @click="toggle"
  >
    <svg
      class="morph-icon-svg"
      :width="px"
      :height="px"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      :stroke-width="1.75"
      stroke-linecap="round"
      stroke-linejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <motion.path
        v-for="(line, index) in paths"
        :key="index"
        :d="line.closed"
        :animate="{ d: open ? line.open : line.closed, opacity: index === 1 && open ? 0 : 1 }"
        :transition="transition"
      />
    </svg>
  </motion.button>
</template>

<style scoped>
.morph-icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  padding: 0;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  background: transparent;
  color: var(--c-text-3);
  cursor: pointer;
  /* 颜色不需要回弹，走令牌；位移交给弹簧 */
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.morph-icon:hover {
  background: var(--c-bg-2);
  color: var(--c-text-1);
}

.morph-icon:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.morph-icon-svg {
  display: block;
  overflow: visible;
}
</style>
