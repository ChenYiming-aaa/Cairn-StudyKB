<script setup>
/**
 * 页面右侧的历史抽屉。
 *
 * 全站原本有两份：问答页的 `.hist-drawer` 与学习页的 `.drawer`。功能一模一样
 * （一条一条记录，点开、删掉），但尺寸和层级各写了一套 —— 420 对 340 宽、
 * 标题 600 对 400、行内边距 12 对 8、有预览对没预览、有出场淡入对没有。
 * 于是同一个动作在这两页看起来像两个应用的东西。
 *
 * 这里只统一「外壳」与「一行的语法」，内容仍由各页决定：
 * 标题 / 补充说明（`#preview`）/ 元信息（`#meta`）三个插槽，
 * 需要哪一块给哪一块，不需要就不给 —— 学习页没有摘要，就只到元信息为止。
 *
 * 抽屉是非模态的：不加遮罩（加了会连顶栏都点不到，而用户常常边看历史边改问题），
 * 按场景由各页自己决定要不要给内容让位（问答页让出整列，学习页只让出页头）。
 */
import { computed, onBeforeUnmount, onMounted } from 'vue'

import Icon from './Icon.vue'
import Skeleton from './Loading.vue'
import Button from './SpringButton.vue'
import Checkbox from './Checkbox.vue'

const props = defineProps({
  // 开着才渲染：关的时候由组件内部那段 <Transition> 先淡出 140ms 再摘节点。
  // 页面别在外面再包 v-if —— 那样节点会被立刻摘掉，退场动画根本没机会跑。
  open: { type: Boolean, default: false },
  title: { type: String, required: true },
  // 抽屉的 aria-label，缺省用标题
  label: { type: String, default: '' },
  // 条数：给了才显示「共 N 条」，各页的 total 口径本来就一致
  total: { type: Number, default: null },
  items: { type: Array, default: () => [] },
  loading: Boolean,
  error: { type: String, default: '' },
  // 空态一句话。空着等于让用户以为加载坏了，所以要求各页都给
  empty: { type: String, default: '' },
  // 当前打开的那条：问答页有「正在看这一条」，学习页没有
  activeId: { type: [String, Number], default: null },
  delTitle: { type: String, default: '删除这条记录' },
  skeletons: { type: Number, default: 3 },
  /**
   * 可勾选（2026-12-11）：学习页的历史要能「勾几条一起删 / 一起下载」。
   * 默认关着 —— 问答页的历史没有批量动作，多一个勾选框等于多一个疑问。
   * 勾选态由页面持有（删完没删成的要留在勾选里，和知识库批量删除同一个纪律）。
   */
  selectable: { type: Boolean, default: false },
  picked: { type: Array, default: () => [] },
})

const emit = defineEmits(['close', 'open', 'remove', 'pick'])

/** 全选只针对当前这一屏的行：列表是分页给的，全选不能假装覆盖没加载的那些 */
const allPicked = computed(
  () => props.items.length > 0 && props.items.every((item) => props.picked.includes(item.id))
)

function toggleAll() {
  if (allPicked.value) props.items.forEach((item) => emit('pick', item.id, false))
  else props.items.forEach((item) => {
    if (!props.picked.includes(item.id)) emit('pick', item.id, true)
  })
}

// 抽屉没有遮罩（加了连顶栏都点不到），Esc 就是「点外面关掉」的替代。
// 放组件里而不是各页各写一份：学习页那份原来没接管 Esc，同一个抽屉两种手感。
function onKeydown(event) {
  if (event.key === 'Escape' && props.open) emit('close')
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => window.removeEventListener('keydown', onKeydown))
</script>

<template>
  <Transition name="sd">
    <aside v-if="open" class="sd" :aria-label="label || title">
      <header class="sd-head">
        <h2 class="sd-title">{{ title }}</h2>
        <span v-if="total !== null" class="sd-total">共 {{ total }} 条</span>
        <!-- 全选只指向「这一屏已经加载的行」，按钮上的字说明范围 -->
        <Button
          v-if="selectable && items.length && !loading"
          size="sm"
          variant="ghost"
          @click="toggleAll"
        >{{ allPicked ? '全不选' : '全选' }}</Button>
        <Button size="sm" @click="$emit('close')">关闭</Button>
      </header>

      <!-- 批量条的落点：页面自己给（学习页给「打包下载 / 删除」，问答页不给） -->
      <slot name="bulk" />

      <!-- 骨架与真实行同构：同样是「标题 + 一行补充 + 一行元信息」三段，
           行高、内边距、行间距都照抄，数据到达时抽屉不跳高度 -->
      <div v-if="loading" class="sd-list" role="status">
        <span class="sr-only">正在加载{{ title }}</span>
        <div v-for="i in skeletons" :key="i" class="sd-item sd-skel">
          <Skeleton variant="text" width="84%" :index="i" />
          <Skeleton variant="text" width="58%" height="10px" :index="i" />
          <Skeleton variant="text" width="32%" height="10px" :index="i" />
        </div>
      </div>
      <p v-else-if="error" class="sd-note error">{{ error }}</p>
      <p v-else-if="!items.length" class="sd-note">{{ empty }}</p>

      <ul v-else class="sd-list">
        <li
          v-for="item in items"
          :key="item.id"
          class="sd-item"
          :class="{ on: item.id === activeId, 'is-picked': selectable && picked.includes(item.id) }"
        >
          <Checkbox
            v-if="selectable"
            class="sd-pick"
            input-class="pick"
            :label="`选择「${item.title}」`"
            :model-value="picked.includes(item.id)"
            @update:model-value="$emit('pick', item.id)"
          />
          <button class="sd-main" type="button" @click="$emit('open', item)">
            <span class="sd-row-title">
              <slot name="title" :item="item">{{ item.title }}</slot>
            </span>
            <span v-if="$slots.preview" class="sd-preview">
              <slot name="preview" :item="item" />
            </span>
            <span v-if="$slots.meta" class="sd-meta">
              <slot name="meta" :item="item" />
            </span>
          </button>
          <button class="sd-del" type="button" :title="delTitle" @click.stop="$emit('remove', item)">
            <Icon name="x" :size="14" />
          </button>
        </li>
      </ul>
    </aside>
  </Transition>
</template>

<style scoped>
.sd {
  position: fixed;
  /* 顶栏之下、窗口底部：与设置弹窗同一层，不盖顶栏 */
  top: var(--h-topbar);
  right: 0;
  bottom: 0;
  z-index: 40;
  width: min(420px, 92vw);
  display: flex;
  flex-direction: column;
  background: var(--c-bg-1);
  border-left: 1px solid var(--c-border);
  box-shadow: var(--shadow-md);
}

/* 出场与退场同一段 140ms 淡入淡出（与 `<dialog>`、设置弹窗同一节奏）。
   2026-12-06 之前只有 `@starting-style` 的淡入，关掉时页面 v-if 直接摘节点 ——
   打开是淡入、关闭是硬切，同一个抽屉两种手感。 */
.sd-enter-active,
.sd-leave-active {
  transition: opacity var(--dur-overlay) var(--ease-out);
}

.sd-enter-from,
.sd-leave-to {
  opacity: 0;
}

.sd-head {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-4);
  border-bottom: 1px solid var(--c-border);
}

.sd-title {
  margin: 0;
  font-size: var(--fs-sm);
  font-weight: 600;
  color: var(--c-text-1);
}

.sd-total {
  margin-right: auto;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.sd-list {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  margin: 0;
  padding: var(--space-2);
  list-style: none;
}

.sd-item {
  display: flex;
  align-items: stretch;
  margin-bottom: var(--space-2);
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
}

.sd-item:hover {
  background: var(--c-bg-2);
}

/* 当前打开的这一条：不加粗、不换字号，只靠底色和一条主色边区分 */
.sd-item.on {
  border-color: var(--c-primary);
  background: var(--c-primary-soft);
}

/* 勾选框单独占一列：贴左、垂直居中，不跟着行内容上下走 */
.sd-pick {
  flex: none;
  align-self: center;
  padding-left: var(--space-2);
}

.sd-item.is-picked {
  background: var(--c-primary-soft);
}

.sd-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: var(--space-3);
  border: none;
  background: none;
  text-align: left;
  font-size: var(--fs-sm);
  color: var(--c-text-1);
}

.sd-row-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 摘要两行：一行截断读起来像文件名，两行才看得出这条记录讲了什么 */
.sd-preview {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
  font-size: var(--fs-xs);
  line-height: 1.5;
  color: var(--c-text-2);
}

.sd-meta {
  font-size: 11px;
  color: var(--c-text-3);
}

.sd-del {
  width: 30px;
  border: none;
  background: none;
  color: var(--c-text-3);
  border-radius: var(--radius-sm);
}

.sd-del:hover {
  color: var(--c-danger-ink);
  background: var(--c-bg-2);
}

/* 骨架行：没有可点的东西，所以不给悬停底色 */
.sd-item.sd-skel {
  flex-direction: column;
  gap: 4px;
  padding: var(--space-3);
}

.sd-item.sd-skel:hover {
  background: none;
}

.sd-note {
  margin: 0;
  padding: var(--space-4);
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.sd-note.error {
  color: var(--c-danger-ink);
}

/* ── 手机档 ──
   桌面是贴在右边缘的 420px 抽屉（页面会让出宽度）；手机上 92vw 只剩一条缝，
   列表每条标题都会被截成两三个字。改成整屏宽，并且底部停在底部导航上沿 ——
   抽屉是「看历史」，不是「进另一个页面」，导航不该被它盖住。 */
@media (max-width: 899px) {
  .sd {
    bottom: var(--tabbar-h);
    width: 100vw;
    border-left: 0;
  }

  .sd-head {
    padding: var(--space-3);
  }

  .sd-item {
    margin-bottom: var(--space-1);
  }

  .sd-main {
    padding: var(--space-3);
  }

  /* 删除是这一行唯一的按钮，30px 宽在触屏上会点空（也容易误触到行本身） */
  .sd-del {
    width: 44px;
    font-size: var(--fs-md);
  }
}
</style>
