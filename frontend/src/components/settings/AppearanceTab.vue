<script setup>
/**
 * 「外观」tab（M6 T6.8）。
 *
 * 主题卡自己带 `data-theme` / `data-mode`，直接把 tokens.css 里那套变量套在卡片内部，
 * 所以预览色块**不需要在 JS 里再抄一遍十六进制** —— 抄一遍就会和 tokens.css 漂移。
 * 代价是这些卡片会临时覆盖自己子树的 `--c-*`，因此卡片内不要放任何要跟随全局主题的东西。
 */
import { FONT_SIZES, MODES, THEMES, useTheme } from '../../composables/useTheme'

const { theme, mode, fontSize, resolvedMode, setTheme, setMode, setFontSize } = useTheme()
</script>

<template>
  <div class="appearance">
    <section class="block">
      <div class="block-head">
        <h4 class="block-title">PALETTE <i>//</i> 配色</h4>
      </div>
      <div class="theme-grid">
        <button
          v-for="item in THEMES"
          :key="item.id"
          type="button"
          class="theme-card"
          :class="{ on: theme === item.id }"
          :aria-pressed="theme === item.id"
          @click="setTheme(item.id)"
        >
          <span class="preview" :data-theme="item.id" :data-mode="resolvedMode" aria-hidden="true">
            <span class="pv-top">
              <span class="pv-dot" />
              <span class="pv-dot dim" />
            </span>
            <span class="pv-body">
              <span class="pv-line" />
              <span class="pv-line short" />
              <span class="pv-btn">Aa</span>
            </span>
          </span>
          <span class="card-meta">
            <span class="card-name">
              {{ item.name }}
              <span v-if="theme === item.id" class="tick">✓</span>
            </span>
          </span>
        </button>
      </div>
    </section>

    <section class="block">
      <div class="block-head">
        <h4 class="block-title">MODE <i>//</i> 明暗</h4>
        <span class="block-note">
          当前生效：{{ resolvedMode === 'dark' ? '深色' : '浅色' }}
        </span>
      </div>
      <div class="seg" role="radiogroup" aria-label="明暗">
        <button
          v-for="item in MODES"
          :key="item.id"
          type="button"
          role="radio"
          class="seg-btn"
          :class="{ on: mode === item.id }"
          :aria-checked="mode === item.id"
          @click="setMode(item.id)"
        >
          {{ item.name }}
        </button>
      </div>
    </section>

    <section class="block">
      <div class="block-head">
        <h4 class="block-title">FONT <i>//</i> 字号</h4>
        <span class="block-note">只放大文字，不改版面宽度</span>
      </div>
      <div class="seg" role="radiogroup" aria-label="字号">
        <button
          v-for="item in FONT_SIZES"
          :key="item.id"
          type="button"
          role="radio"
          class="seg-btn"
          :class="{ on: fontSize === item.id }"
          :aria-checked="fontSize === item.id"
          @click="setFontSize(item.id)"
        >
          {{ item.name }}
          <span class="seg-hint">{{ item.hint }}</span>
        </button>
      </div>
    </section>
  </div>
</template>

<style scoped>
.appearance {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.block-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-3);
  margin-bottom: 9px;
}

.block-title {
  margin: 0;
  font-family: var(--tac-mono);
  font-size: 11px;
  font-weight: 600;
  letter-spacing: 0.1em;
  color: var(--tac-text-2);
}

.block-title i {
  font-style: normal;
  color: var(--tac-accent-ink);
}

.block-note {
  font-size: var(--fs-xs);
  color: var(--tac-text-3);
}

.theme-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
}

.theme-card {
  display: flex;
  flex-direction: column;
  gap: 7px;
  padding: 9px;
  border: 1px solid var(--tac-line);
  border-radius: 0;
  background: var(--tac-panel-bg);
  text-align: left;
  transition:
    border-color var(--dur-fast) var(--ease-out),
    background var(--dur-fast) var(--ease-out),
    box-shadow var(--dur-fast) var(--ease-out);
}

.theme-card:hover {
  border-color: var(--tac-line-2);
  background: var(--tac-panel-2);
}

.theme-card.on {
  border-color: var(--tac-accent);
  background:
    linear-gradient(180deg, color-mix(in srgb, var(--c-primary) 12%, transparent), transparent 80px),
    var(--tac-panel);
  box-shadow:
    0 0 0 1px var(--tac-accent-line),
    0 0 20px color-mix(in srgb, var(--c-primary) 16%, transparent);
}

.theme-card:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 2px var(--tac-accent);
}

/* 预览块用的是被点主题自己的变量 —— 它内部的 --c-* 与全局无关 */
.preview {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  height: 58px;
  padding: 6px;
  border: 1px solid var(--c-border);
  border-radius: 2px;
  background: var(--c-bg-0);
}

.pv-top {
  display: flex;
  gap: 4px;
}

.pv-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--c-primary);
}

.pv-dot.dim {
  background: var(--c-bg-2);
}

.pv-body {
  display: flex;
  flex: 1;
  flex-direction: column;
  gap: 3px;
  justify-content: center;
  padding: 2px 6px;
  border-radius: 2px;
  background: var(--c-bg-1);
}

.pv-line {
  height: 3px;
  border-radius: 1px;
  background: var(--c-text-2);
  opacity: 0.55;
}

.pv-line.short {
  width: 60%;
  background: var(--c-text-3);
}

.pv-btn {
  align-self: flex-start;
  margin-top: 1px;
  padding: 0 5px;
  border-radius: 2px;
  background: var(--c-primary);
  color: var(--c-on-primary);
  font-size: 10px;
  line-height: 1.4;
}

.card-meta {
  display: flex;
  flex-direction: column;
  gap: 1px;
}

.card-name {
  display: flex;
  align-items: center;
  gap: var(--space-1);
  font-size: var(--fs-sm);
  color: var(--tac-text-2);
}

.theme-card.on .card-name {
  font-weight: 700;
  color: var(--tac-text);
}

.tick {
  color: var(--tac-accent-ink);
}

.seg {
  display: inline-flex;
  flex-wrap: wrap;
  max-width: 100%;
  padding: 2px;
  border: 1px solid var(--tac-line);
  border-radius: 0;
  background: var(--tac-inset);
}

.seg-btn {
  display: inline-flex;
  align-items: baseline;
  gap: var(--space-1);
  padding: 5px 12px;
  border: 0;
  border-radius: 0;
  background: transparent;
  color: var(--tac-text-2);
  font-size: var(--fs-sm);
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.seg-btn:hover {
  color: var(--tac-text);
}

.seg-btn.on {
  background: linear-gradient(
    180deg,
    color-mix(in srgb, var(--c-primary) 22%, transparent),
    color-mix(in srgb, var(--c-primary) 9%, transparent)
  );
  color: var(--tac-text);
  box-shadow: inset 0 0 0 1px var(--tac-accent-line);
  font-weight: 700;
}

.seg-btn:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 2px var(--tac-accent);
}

.seg-hint {
  font-size: var(--fs-xs);
  color: var(--tac-text-3);
  font-weight: 400;
}

/* 手机档：三列在 390 宽下每张卡只剩 114px，预览里那几根色条和 Aa 徽标挤成一团。
   换两列后每张 177px，预览的层次（底色/条/徽标）才看得出来。 */
@media (max-width: 899px) {
  .theme-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
