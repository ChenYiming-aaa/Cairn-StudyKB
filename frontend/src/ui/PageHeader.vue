<script setup>
/**
 * 页面标题区。
 *
 * 全站八页的标题原本各写一份（类名就有 head / ask-head / tasks-head / html-head 四种），
 * 标题到内容的间距也随之三种（0 / 16 / 24），换页时标题会跳一档。
 * 这里收成一处：**图标 + 标题 + 说明**在左，**操作**在右，下方一条通栏细线。
 *
 * 那条线不是为了装饰：页面底色是浅渐变、内容是白卡片，标题直接浮在渐变上时
 * 既没有边界也不属于任何一层，读起来像「忘了删的 h1」。有线之后它才是一个页眉。
 *
 * 为什么带图标：导航栏每个入口都有图标，页眉再出现同一枚，用户不用读文字
 * 就知道自己在哪一页；也只有这枚 30px 的小方块能把 20px 的标题「压住」，
 * 否则右侧一大片空着，标题会显得飘。
 */
import Icon from './Icon.vue'

defineProps({
  title: { type: String, required: true },
  // 一句话说清这页能干什么。不写就等于让用户自己猜，全站都要求有
  sub: { type: String, default: '' },
  // 与顶栏同一枚图标名（见 index.html 的 sprite）
  icon: { type: String, default: '' },
})
</script>

<template>
  <header class="u-page-header u-enter">
    <div class="u-ph-main">
      <span v-if="icon" class="u-ph-icon" aria-hidden="true">
        <Icon :name="icon" :size="18" />
      </span>
      <div class="u-ph-text">
        <h1 class="u-ph-title">{{ title }}</h1>
        <p v-if="sub || $slots.sub" class="u-ph-sub">
          <slot name="sub">{{ sub }}</slot>
        </p>
      </div>
    </div>

    <!-- 操作区：同一屏只放「这一页的下一步」，不做第二排按钮 -->
    <div v-if="$slots.default" class="u-ph-actions">
      <slot />
    </div>
  </header>
</template>

<style scoped>
.u-page-header {
  flex: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--c-border);
}

.u-ph-main {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-width: 0;
}

.u-ph-icon {
  flex: none;
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: var(--radius-sm);
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
}

.u-ph-text {
  min-width: 0;
}

/* 20px 而不是原来的 26px：正文 13px、面板标题 12px，26px 的标题比正文大一倍，
   在桌面窗口里像宣传页的头条。20px 既压得住一排数字，也不会把页眉撑成横幅。 */
.u-ph-title {
  margin: 0;
  font-size: var(--fs-xl);
  font-weight: 600;
  line-height: var(--lh-tight);
  letter-spacing: var(--ls-title);
  color: var(--c-text-1);
}

.u-ph-sub {
  margin-top: 2px;
  font-size: var(--fs-sm);
  line-height: var(--lh-body);
  color: var(--c-text-3);
}

.u-ph-actions {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  flex: none;
}

/* ── 手机档 ──
   标题与动作能并排就并排（省一整行），排不下再折行 —— 折行交给 flex-wrap，
   不写死成 column：复习页的四个统计数占满一整行，问答/导出页只有一颗「历史」。
   原来写死 column 是为了让「20px 标题 + 两行说明」不把按钮压成两行小字；
   现在标题 16px、说明只留一行，一颗按钮跟着标题走反而更省地方。 */
@media (max-width: 899px) {
  .u-page-header {
    flex-direction: row;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--space-2);
    padding-bottom: var(--space-2);
  }

  .u-ph-main {
    /* 基准 200px：标题 + 一行说明要这个宽度才读得通。
       动作区放得下就并排（问答/导出的「历史」），放不下就整块折到下一行
       （复习页那四个统计数占 270px）—— 不用写死成 column，也不用去数插槽里有几个元素。 */
    flex: 1 1 200px;
    gap: var(--space-2);
  }

  /* 图标在手机上不画：底部导航已经用同一套图标标了「在哪一页」，
     这里再画一次只是占掉 34px —— 那一行说明就差这 34px 才能写全。 */
  .u-ph-icon {
    display: none;
  }

  .u-ph-title {
    font-size: calc(var(--fs-lg) + 1px);
  }

  /* 说明最多两行：它是「这一页能干什么」的补充，不是状态。
     原来限一行，结果问答页那句 22 个字的说明被切掉一半（「每条结论都能点回原文」整段没了）——
     一行省下的 18px 不值这个信息损失。两行的上限仍然拦得住异常长的句子，
     省略号用 text-overflow 画（line-clamp 自己不画，文字会在行尾硬切）。 */
  .u-ph-sub {
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    text-overflow: ellipsis;
    margin-top: 1px;
    font-size: var(--fs-xs);
    line-height: 1.5;
  }

  /* 排不下时整块折到下一行，折下去之后仍然贴左。
     不写 `margin-left: auto`：主区块自己会涨满，动作自然被推到右边；
     折行时它独占一行、从左排起 —— 用 auto 的话折下去会变成靠右，跟下面的页签对不齐。 */
  .u-ph-actions {
    flex: 0 0 auto;
    flex-wrap: wrap;
    justify-content: flex-start;
  }
}
</style>
