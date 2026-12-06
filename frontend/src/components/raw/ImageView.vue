<script setup>
/**
 * 图片原文（T9.10）：**左原图、右识别文字**，同一屏对照。
 *
 * 为什么要并排：图片这条路必然带错字（手写、拍照、公式），不能对照就只能
 * 盲信识别结果。并排一眼看出哪句不对，这是"认错也看得出来"的最短路径。
 *
 * 原图地址走 `fileUrl`（原格式：png/webp 按自己的 mime 返回），
 * 不走 `pageImageUrl`（那条固定 `image/jpeg`，给 PDF 页图用的）。
 */
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'

import { api } from '../../api/client'
import { useLocate } from '../../composables/useFocus'
import { usePageData } from '../../composables/usePageData'
import SkeletonLines from '../../ui/SkeletonLines.vue'
import { scrollBehavior } from '../../utils/motion'
import { restoreScroll, saveScroll, scrollKey } from '../../utils/scrollMemory'

const props = defineProps({
  itemId: { type: Number, required: true },
  active: { type: Boolean, default: false },
  // {text, chunkId}：问答引用要落到的那一段（T11.2）—— 图片只有一页，按行标黄
  focus: { type: Object, default: null },
})

const LOW = 0.85
const imgError = ref(false)
// 加载失败多半是偶发（后端刚起 / 读盘被打断），给用户一个真能点的重试：
// 只翻 `imgError` 不会重新请求，浏览器认的还是失败过的那次
const retryTick = ref(0)

const src = computed(() => {
  const base = api.fileUrl(props.itemId)
  return retryTick.value ? `${base}${base.includes('?') ? '&' : '?'}r=${retryTick.value}` : base
})

function retryImage() {
  imgError.value = false
  retryTick.value += 1
}

// 图片只有一页；换内容时顺手把「原图加载失败」的标记清掉
const { data, loading, error } = usePageData(
  () => props.itemId,
  () => props.active,
  (id) => api.getPage(id, 1),
  { onReset: () => { imgError.value = false } }
)

/** 置信度缺失（老数据）时 confs 为空，一行都不标黄 */
// 引用命中段（T11.2）：图片就一页，行号直接对上文字列表
const { marks, missed } = useLocate(() => props.itemId, () => props.focus)
const box = ref(null)

const lines = computed(() => {
  const body = data.value?.text || ''
  const confs = data.value?.line_conf || []
  const hit = marks.value && marks.value.page === 1 ? marks.value : null
  return body
    ? body.split('\n').map((text, index) => ({
        text,
        low: confs[index] != null && confs[index] < LOW,
        hit: !!hit && index >= hit.from && index <= hit.to,
      }))
    : []
})

// 文字是异步来的：数据到位、命中行渲染出来之后再滚
watch(lines, async () => {
  if (!marks.value) return
  await nextTick()
  box.value?.querySelector('.line.hit')?.scrollIntoView({ block: 'center', behavior: scrollBehavior() })
})

// 阅读位置（H3）：后台刷新会让本组件重挂，右边那栏的滚动位置也要跟着回来
const memKey = scrollKey('image', props.itemId)
watch(lines, async (list) => {
  if (!list.length) return
  await nextTick()
  restoreScroll(memKey, box.value)
})
onBeforeUnmount(() => saveScroll(memKey, box.value))

const lowCount = computed(() => lines.value.filter((line) => line.low).length)
</script>

<template>
  <div class="image-view">
    <p v-if="imgError && !lines.length && !loading" class="state">这张图打不开了，可能原件被删了。重新上传一次就能看。</p>

    <div class="spread">
      <figure class="shot">
        <img v-if="!imgError" :src="src" alt="这张图片的原图" @error="imgError = true" />
        <figcaption v-else class="shot-missing">
          原图没显示出来。
          <button class="btn btn-sm btn-ghost" type="button" @click="retryImage">再试一次</button>
        </figcaption>
      </figure>

      <div ref="box" class="text">
        <p v-if="lowCount" class="warn">有 {{ lowCount }} 行认不准，已标黄，对照左边的原图看看</p>
        <!-- 点了引用、行也没标出来：说清楚是「没找到」而不是「引用不准」 -->
        <p v-if="missed" class="state">这次没定位到引用那一段，可能这段字没被认出来。</p>
        <p v-if="error" class="state">{{ error }}</p>
        <!-- 识别结果是一列行文字，骨架按同样的行高铺，认完直接替换 -->
        <SkeletonLines
          v-else-if="loading"
          class="text-skeleton"
          :lines="10"
          gap="14px"
          label="正在取识别结果"
        />
        <template v-else-if="lines.length">
          <p
            v-for="(line, index) in lines"
            :key="index"
            class="line"
            :class="{ low: line.low, hit: line.hit }"
          >{{ line.text }}</p>
        </template>
        <p v-else class="state">这张图还没认出文字。等识别跑完再看。</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.image-view {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  height: 100%;
  min-height: 0;
}

/* 详情区宽度由「左栏 + 列表」的折叠与拖拽决定，与视口宽度脱钩：按容器判断 */
.image-view {
  container-type: inline-size;
}

.spread {
  flex: 1;
  min-height: 0;
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
  gap: var(--space-4);
}

/* 660 = 左右两栏各自的最低可读宽度之和；比这窄就上下排 */
@container (max-width: 660px) {
  .spread {
    grid-template-columns: minmax(0, 1fr);
    grid-template-rows: minmax(0, 1fr) minmax(0, 1fr);
  }
}

.shot {
  margin: 0;
  min-height: 0;
  overflow: auto;
  display: flex;
  align-items: flex-start;
  justify-content: center;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-sm);
  background: var(--c-bg-1);
}

.shot img {
  display: block;
  max-width: 100%;
  height: auto;
}

.shot-missing {
  padding: var(--space-4);
  font-size: var(--fs-sm);
  color: var(--c-text-3);
}

.text {
  min-height: 0;
  overflow: auto;
  padding-right: var(--space-2);
  font-family: var(--font-reading);
  font-size: 14px;
  line-height: 1.9;
  color: var(--c-text-2);
}

.warn {
  margin: 0 0 var(--space-2);
  padding: 0 var(--space-2);
  border-radius: var(--radius-sm);
  background: var(--c-warning-soft);
  color: var(--c-warning-ink);
  font-size: var(--fs-xs);
}

.line {
  margin: 0 0 2px;
  white-space: pre-wrap;
  word-break: break-word;
}

.low {
  background: var(--c-warning-soft);
  border-radius: 3px;
}

/* 问答引用命中的那一段（T11.2）：与纯文本原文同一个标记色 */
.hit {
  background: var(--c-mark);
  color: var(--c-text-1);
  border-radius: 3px;
  scroll-margin: var(--scroll-offset);
}

.state {
  margin: var(--space-3) 0;
  font-size: var(--fs-sm);
  color: var(--c-text-3);
}

.text-skeleton {
  margin-top: var(--space-2);
}
</style>
