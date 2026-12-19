<script setup>
/**
 * 「外观」tab（M6 T6.8；v0.10 按设计稿改成纸感卡片）。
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
        <h4 class="block-title">配色 <span class="block-en">PALETTE</span></h4>
        <span class="block-note">6 套 · 换整套底色、主色与文字，不改版面</span>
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
            <span class="pv-side">
              <span class="pv-bar"></span>
              <span class="pv-bar dim"></span>
              <span class="pv-bar dim short" />
            </span>
            <span class="pv-body">
              <span class="pv-line"></span>
              <span class="pv-line short"></span>
              <span class="pv-btn">Aa</span>
            </span>
          </span>
          <span class="card-meta">
            <span class="card-name">{{ item.name }}</span>
            <span v-if="theme === item.id" class="tick" aria-hidden="true">✓</span>
          </span>
        </button>
      </div>
    </section>

    <section class="block">
      <div class="block-head">
        <h4 class="block-title">明暗 <span class="block-en">MODE</span></h4>
        <span class="block-note">
          当前生效：{{ resolvedMode === 'dark' ? '深色' : '浅色' }} · 跟随系统时按设备自动切换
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
        <h4 class="block-title">字号 <span class="block-en">FONT</span></h4>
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

    <p class="tip">
      <i class="dot" aria-hidden="true"></i>
      <span>外观存三处：首屏防白闪读本机缓存，长期真源在服务端 settings.json，换设备登录后自动对齐。</span>
      <b>即时生效 · 无需保存</b>
    </p>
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
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  margin-bottom: 8px;
}

.block-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: var(--fs-sm);
  font-weight: 600;
  line-height: 20px;
  color: var(--c-text-1);
  white-space: nowrap;
}

.block-en {
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 0.08em;
  line-height: 20px;
  color: var(--c-text-3);
}

.block-note {
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
  text-align: right;
}

/* ── 配色卡：3 列（手机 2 列） ── */
.theme-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.theme-card {
  display: flex;
  flex-direction: column;
  padding: 0;
  overflow: hidden;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-surface-1);
  text-align: left;
  cursor: pointer;
  transition:
    border-color var(--dur-fast) var(--ease-out),
    box-shadow var(--dur-fast) var(--ease-out);
}

.theme-card:hover {
  border-color: var(--c-line-strong);
}

.theme-card.on {
  border-color: var(--c-primary);
  box-shadow: inset 0 0 0 1px var(--c-primary);
}

.theme-card:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

/* 预览块用的是被点主题自己的变量 —— 它内部的 --c-* 与全局无关 */
.preview {
  display: flex;
  gap: 8px;
  height: 80px;
  padding: 10px 12px;
  background: var(--c-bg-0);
}

.pv-side {
  flex: none;
  width: 64px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 6px;
  border-radius: 8px;
  background: var(--c-surface-1);
  border: 1px solid var(--c-border);
}

.pv-bar {
  display: block;
  height: 4px;
  width: 70%;
  border-radius: 2px;
  background: var(--c-primary);
}

.pv-bar.dim {
  width: 55%;
  background: var(--c-bg-2);
}

.pv-bar.short {
  width: 42%;
}

.pv-body {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: 5px;
}

.pv-line {
  display: block;
  height: 6px;
  width: 86%;
  border-radius: 3px;
  background: var(--c-text-1);
  opacity: 0.82;
}

.pv-line.short {
  height: 4px;
  width: 58%;
  background: var(--c-text-3);
  opacity: 0.55;
}

.pv-btn {
  align-self: flex-start;
  margin-top: 2px;
  padding: 1px 6px;
  border-radius: 5px;
  background: var(--c-primary);
  color: var(--c-on-primary);
  font-family: var(--font-ui);
  font-size: 9px;
  font-weight: 600;
  line-height: 14px;
}

.card-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 34px;
  padding: 0 12px;
}

.card-name {
  font-size: var(--fs-sm);
  font-weight: 600;
  line-height: 18px;
  color: var(--c-text-2);
}

.theme-card.on .card-name {
  color: var(--c-text-1);
}

.tick {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 18px;
  height: 18px;
  border-radius: 50%;
  background: var(--c-primary);
  color: var(--c-on-primary);
  font-size: 11px;
  font-weight: 700;
  line-height: 1;
}

/* ── 分段控件：轨道 bg-2 + 选中白底 + 主色描边 ── */
.seg {
  display: inline-flex;
  gap: 4px;
  max-width: 100%;
  padding: 4px;
  border-radius: 10px;
  background: var(--c-bg-2);
}

.seg-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  height: 34px;
  padding: 0 16px;
  border: 1px solid transparent;
  border-radius: 8px;
  background: transparent;
  color: var(--c-text-2);
  font-family: var(--font-ui);
  font-size: var(--fs-sm);
  font-weight: 500;
  line-height: 18px;
  white-space: nowrap;
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    border-color var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.seg-btn:hover {
  color: var(--c-text-1);
}

.seg-btn.on {
  border-color: var(--c-primary-border);
  background: var(--c-surface-1);
  color: var(--c-primary-ink);
  font-weight: 600;
}

.seg-btn:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.seg-hint {
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 400;
  color: var(--c-text-3);
}

/* ── 底部说明条 ── */
.tip {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  padding: 9px 14px;
  border: 1px solid var(--c-primary-border);
  border-radius: 10px;
  background: var(--c-primary-soft);
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-2);
}

.tip .dot {
  flex: none;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--c-primary);
}

.tip b {
  margin-left: auto;
  flex: none;
  font-weight: 600;
  color: var(--c-primary-ink);
  white-space: nowrap;
}

/* ── 手机档：配色两列、分段占满、提示条换行 ── */
@media (max-width: 899px) {
  .block-note {
    display: none;
  }

  .theme-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
  }

  .preview {
    height: 64px;
    padding: 8px;
  }

  .pv-side {
    width: 44px;
    padding: 5px;
  }

  .seg {
    display: flex;
    width: 100%;
  }

  .seg-btn {
    flex: 1;
    height: 36px;
    padding: 0 8px;
  }

  .tip {
    align-items: flex-start;
    padding: 10px 12px;
  }

  .tip .dot {
    margin-top: 6px;
  }

  .tip b {
    display: none;
  }
}
</style>
