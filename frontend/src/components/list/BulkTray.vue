<script setup>
/**
 * 通用批量条（2026-12-11）。
 *
 * 知识库列表那份 `BulkBar` 是「移到 / 打包下载 / 删除」三件固定的事，
 * 别的页面（复习、任务中心、学习页历史）要的是同样的一行「已选 N + 动作 + 取消」，
 * 动作却各不相同。这里只留外壳与那三件共用纪律：
 *
 * ① 动作靠插槽传进来 —— 外壳不认识业务；
 * ② 请求在飞时整条禁用，避免同一批点两次；
 * ③ 破坏性动作的二次确认写在各自页面里（后果不一样，不能共用一句）。
 *
 * 视觉与 `.bulk` 完全一致：同一个底色、同一行高、同一颗「取消选择」图标按钮。
 * 根类名仍是 `.bulk`，验收脚本（verify_m7 的批量移到那条）按它定位。
 */
import Button from '../../ui/SpringButton.vue'

defineProps({
  count: { type: Number, default: 0 },
  // 量词：条 / 题 / 个 / 份
  unit: { type: String, default: '条' },
  busy: { type: Boolean, default: false },
})
const emit = defineEmits(['cancel'])
</script>

<template>
  <div class="bulk">
    <div class="bulk-row">
      <span class="bulk-count">已选 {{ count }} {{ unit }}</span>
      <span class="bulk-spacer" />
      <slot :busy="busy" />
      <Button variant="ghost" size="sm" icon="x" label="取消选择" :disabled="busy" @click="emit('cancel')" />
    </div>
    <slot name="extra" />
  </div>
</template>

<style scoped>
.bulk {
  flex: 0 0 auto;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-2) var(--space-3);
  border-bottom: 1px solid var(--c-border);
  background: var(--c-bg-1);
  font-size: var(--fs-xs);
  color: var(--c-text-2);
}

.bulk-row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  min-width: 0;
}

.bulk-count {
  flex: none;
  font-variant-numeric: tabular-nums;
}

.bulk-spacer {
  flex: 1;
  min-width: 0;
}
</style>
