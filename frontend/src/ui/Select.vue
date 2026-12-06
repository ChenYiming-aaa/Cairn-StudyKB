<script setup>
/**
 * 下拉选择。
 *
 * 为什么不用自建浮层：原生 <select> 在 Windows / macOS / 触屏上的行为都最稳，
 * 键盘、读屏、输入法全都免费。项目红线也不允许引整包 UI 库去拿一个改版下拉。
 * 需要搜索的下拉（如选工作区）另行实现，不要在这里加 searchable。
 */
defineProps({
  // [{ value, label }] 或 ['a', 'b']
  options: { type: Array, default: () => [] },
  placeholder: { type: String, default: '请选择' },
  disabled: { type: Boolean, default: false },
})

const model = defineModel({ type: [String, Number], default: '' })

function valueOf(opt) {
  return typeof opt === 'object' && opt !== null ? opt.value : opt
}

function labelOf(opt) {
  return typeof opt === 'object' && opt !== null ? opt.label : opt
}
</script>

<template>
  <select v-model="model" class="u-control u-select" :disabled="disabled">
    <option v-if="placeholder" value="" disabled>{{ placeholder }}</option>
    <option v-for="opt in options" :key="valueOf(opt)" :value="valueOf(opt)">
      {{ labelOf(opt) }}
    </option>
  </select>
</template>

<!-- 箭头样式在 styles/app-shell-v05.css 的 `select.input, .u-select` 那条里：
     原生 <select class="input"> 与这里必须长得一样，各写一份迟早会走偏。 -->
