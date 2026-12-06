<script setup>
/**
 * 「一叠文字」的骨架：N 根等距灰条，最后一根短一截。
 *
 * 只是 `ui/Loading.vue` 的**排布助手**，不是第二套骨架实现 —— 灰条的配色、动画、
 * 圆角全在那个组件里，这里只负责行距与行宽，避免每个面板各写一遍 v-for。
 *
 * 用在「等一段文字」的地方：页文字、识别结果、配置项。骨架必须与真实文字同一节奏
 * （行高、行距、行宽都照着来），否则文字到达时整块重排，比等待本身更难受。
 *
 * 灰条本身是 `aria-hidden`，播报由这里的 `role="status"` 负责，`label` 就是读屏念的那句。
 */
import Skeleton from './Loading.vue'

defineProps({
  lines: { type: Number, default: 4 },
  // 单根灰条的高度。正文行一般 12px；比正文小的说明行给 10px
  height: { type: String, default: '12px' },
  // 行距。阅读区按真实行高给（文字 14px/1.9 → 行间留 12-14px）
  gap: { type: String, default: 'var(--space-2)' },
  // 每行宽度按「越往后越短」的节奏错开，全等宽读起来像表格
  widths: { type: Array, default: () => ['100%', '94%', '88%', '62%'] },
  label: { type: String, default: '正在加载' },
})

const widthOf = (index, total, widths) => {
  if (!widths.length) return '100%'
  if (index === total - 1) return widths[widths.length - 1]
  return widths[Math.min(index, widths.length - 2)]
}
</script>

<template>
  <div class="sk-lines" role="status" :aria-label="label" :style="{ gap }">
    <Skeleton
      v-for="i in lines"
      :key="i"
      variant="text"
      :height="height"
      :width="widthOf(i - 1, lines, widths)"
      :index="i"
    />
  </div>
</template>

<style scoped>
.sk-lines {
  display: flex;
  flex-direction: column;
  width: 100%;
}
</style>
