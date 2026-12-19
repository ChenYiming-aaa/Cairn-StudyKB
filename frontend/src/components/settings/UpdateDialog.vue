<script setup>
/**
 * 软件更新弹窗（2026-12-16，随设置窗口一起换成深色绯红皮肤）。
 *
 * 状态机仍在 `useUpdater`（模块级单例，关掉设置或切页签下载都不会断），这里只做
 * 「按状态画一屏」：检查中 / 发现新版本 / 下载中 / 已准备好安装 / 已是最新 / 失败 / 浏览器里不可用。
 *
 * 为什么单独做成模态：
 *  - 参考图里「检查与更新」点下去是一块独立的更新面板，当前版本 → 新版本、进度条、步骤清单
 *    都在同一个地方收口；挤在关于页的构建信息下面时，下载进度一出现整页就被撑高。
 *  - 关掉弹窗不等于取消下载：下载在主进程里跑，状态挂在模块上，重新打开还在原处。
 *
 * 无障碍：原生 <dialog> + showModal()（与 SettingsDialog 同一套开合逻辑），
 * Esc / 点遮罩都能关；关闭时焦点回到「检查与更新」按钮。
 */
import { computed, ref, watch } from 'vue'

import { useUpdater } from '../../composables/useUpdater'
import { closeDialog, settleDialog } from '../../utils/dialogFade'
import Icon from '../../ui/Icon.vue'

const props = defineProps({
  open: { type: Boolean, default: false },
})
const emit = defineEmits(['update:open'])

const dlg = ref(null)

const {
  state, result, progress, error, verify, current, latest, notes,
  isPatch, fullSize, fmtBytes, check, download, cancel, install, openManual,
} = useUpdater()

const title = computed(() => {
  switch (state.value) {
    case 'checking':
      return '正在检查更新'
    case 'available':
      return '发现新版本'
    case 'downloading':
      return '正在下载更新'
    case 'ready':
      return '已准备好安装'
    case 'latest':
      return '已是最新版本'
    case 'error':
      return result.value ? '下载没有完成' : '检查更新没成功'
    case 'unavailable':
      return '桌面版才能检查更新'
    default:
      return '检查更新'
  }
})

const desc = computed(() => {
  switch (state.value) {
    case 'checking':
      return '正在连 GitHub 取最新版本号…'
    case 'available':
      return '点击下载后自动校验，完成后打开安装程序。安装前会先关掉当前窗口。'
    case 'downloading':
      return '下载完成后会自动校验文件，期间可以取消。'
    case 'ready':
      return '更新包已下载并校验完成。打开安装程序后当前窗口会先关闭。'
    case 'latest':
      return '当前版本已经是最新，不需要更新。'
    case 'error':
      return '内容一个字都没动，可以重试，或手动下载安装包。'
    case 'unavailable':
      return '浏览器里（含在线演示）没有更新器，可以查看当前版本与构建信息。'
    default:
      return '看看 GitHub 上有没有新版本。'
  }
})

const showVersion = computed(() =>
  ['available', 'downloading', 'ready'].includes(state.value) && Boolean(latest.value))

/** 主按钮随状态走：同一时刻只有一个「下一步」，不摆一排按钮让人猜 */
const primary = computed(() => {
  switch (state.value) {
    case 'checking':
      return { label: '正在检查…', action: () => {}, disabled: true }
    case 'available':
      // 有更新包就直说「只含变化的文件」：否则用户看见 25 MB 会怀疑是不是下漏了
      return {
        label: `立即下载 ${fmtBytes(result.value?.size)}`,
        action: download,
        disabled: false,
      }
    case 'downloading':
      return { label: '取消下载', action: cancel, disabled: false }
    case 'ready':
      return { label: '打开安装程序', action: install, disabled: false }
    case 'latest':
      return { label: '重新检查', action: check, disabled: false }
    case 'error':
      // 已经拿到版本信息了（下载阶段出错）→ 重试下载；否则重试检查
      return { label: '重试', action: result.value ? download : check, disabled: false }
    case 'unavailable':
      return { label: '检查更新', action: () => {}, disabled: true }
    default:
      return { label: '检查更新', action: check, disabled: false }
  }
})

const secondary = computed(() => {
  switch (state.value) {
    case 'checking':
      return null
    case 'available':
      return { label: '稍后更新', action: close }
    case 'downloading':
      return { label: '后台下载', action: close }
    case 'ready':
      return { label: '稍后再装', action: close }
    default:
      return { label: '关闭', action: close }
  }
})

const hint = computed(() => {
  switch (state.value) {
    case 'checking':
      return '正在连 GitHub…'
    case 'latest':
      return '已是最新版本'
    case 'available':
      return isPatch.value
        ? `${latest.value} 可用（当前 ${current.value}）· 更新包只含变化的文件，完整包 ${fmtBytes(fullSize.value)}`
        : `${latest.value} 可用（当前 ${current.value}）`
    case 'downloading':
      return `${progress.value.pct || 0}%（${fmtBytes(progress.value.got)} / ${fmtBytes(progress.value.total)}）`
    case 'ready':
      return '已下载完成，可以安装了'
    case 'error':
      return ''
    case 'unavailable':
      return '桌面版才能检查更新；浏览器里（含在线演示）没有更新器'
    default:
      return '看看 GitHub 上有没有新版本'
  }
})

const pct = computed(() => Math.min(100, Math.round(progress.value.pct || 0)))

/** Release 正文第一行常是「### 本次更新」，盒子标题已经是「更新说明」，去掉重复的那一行 */
const displayNotes = computed(() => {
  const lines = notes.value.split('\n')
  if (lines[0]?.trim() === '本次更新') lines.shift()
  return lines.join('\n').trim()
})

/** 安装步骤清单（下载中 / 已准备好安装两态显示），与参考图的 ✓ / ● / ○ 一致 */
const steps = computed(() => {
  if (state.value === 'downloading') {
    return [
      { label: '获取版本信息', s: 'done' },
      { label: '下载更新包', s: 'now' },
      { label: '校验文件', s: 'todo' },
      { label: '打开安装程序', s: 'todo' },
    ]
  }
  if (state.value === 'ready') {
    return [
      { label: '获取版本信息', s: 'done' },
      { label: '下载更新包', s: 'done' },
      { label: '校验文件', s: 'done' },
      { label: '打开安装程序', s: 'now' },
    ]
  }
  return []
})

const STEP_GLYPH = { done: '✓', now: '●', todo: '○' }

function close() {
  const node = dlg.value
  if (node?.open) closeDialog(node)
  else emit('update:open', false)
}

function onClose() {
  if (props.open) emit('update:open', false)
}

watch(
  () => props.open,
  (open) => {
    const node = dlg.value
    if (!node) return
    if (open) {
      settleDialog(node)
      if (!node.open) {
        node.showModal()
        // 第一次打开（idle）直接检查；其它状态原样续上，不让下载/已下载的结果丢
        if (state.value === 'idle') check()
      }
    } else if (node.open) {
      closeDialog(node)
    }
  },
)
</script>

<template>
  <Teleport to="body">
    <dialog
      ref="dlg"
      class="update-dialog tac"
      closedby="any"
      aria-labelledby="update-title"
      @close="onClose"
      @cancel.prevent="closeDialog(dlg)"
    >
      <header class="ud-head">
        <div class="ud-top">
          <p class="tac-eyebrow">CAIRN <i>//</i> 软件更新</p>
          <button class="ud-close" type="button" aria-label="关闭" @click="close">
            <Icon name="x" :size="16" />
          </button>
        </div>
        <h2 id="update-title" class="ud-title">{{ title }}</h2>
        <p class="ud-desc">{{ desc }}</p>
        <p v-if="showVersion" class="ud-version">
          <span>当前 <b>v{{ current || '—' }}</b></span>
          <span class="ud-arrow" aria-hidden="true">→</span>
          <b class="ud-hot">v{{ latest }}</b>
        </p>
      </header>

      <div class="ud-body update">
        <!-- 检查中：一条来回扫的进度线 -->
        <div v-if="state === 'checking'" class="ud-scan" role="status" aria-label="正在检查更新">
          <span aria-hidden="true"></span>
        </div>

        <!-- 发现新版本 -->
        <template v-else-if="state === 'available'">
          <p class="ud-hint update-note">{{ hint }}</p>
          <section v-if="displayNotes" class="ud-notes">
            <p class="ud-notes-k">更新说明</p>
            <p class="ud-notes-v">{{ displayNotes }}</p>
          </section>
          <p class="ud-box">部分网络可能连不上 GitHub。没下成时这里会给出「手动下载安装包」的入口。</p>
        </template>

        <!-- 下载中 -->
        <template v-else-if="state === 'downloading'">
          <div class="ud-progress-head">
            <span class="ud-progress-k">正在下载{{ isPatch ? '更新包' : '安装包' }}</span>
            <span class="ud-progress-pct">{{ pct }}%</span>
          </div>
          <div
            class="progress-bar progress-live"
            role="progressbar"
            :aria-valuenow="pct"
            aria-valuemin="0"
            aria-valuemax="100"
          >
            <span class="bar-fill" :style="{ '--p': (progress.pct || 0) / 100, width: pct + '%' }"></span>
          </div>
          <p class="ud-progress-meta">
            <span>{{ fmtBytes(progress.got) }} / {{ fmtBytes(progress.total || result?.size) }}</span>
            <span>关闭窗口后仍会继续下载</span>
          </p>
          <ol class="ud-steps">
            <li v-for="step in steps" :key="step.label" :class="step.s">
              <span class="ud-step-glyph" aria-hidden="true">{{ STEP_GLYPH[step.s] }}</span>
              {{ step.label }}
            </li>
          </ol>
          <p class="ud-box">关掉这个窗口不会中断下载，下载仍在后台继续。</p>
        </template>

        <!-- 已准备好安装 -->
        <template v-else-if="state === 'ready'">
          <ol class="ud-steps">
            <li v-for="step in steps" :key="step.label" :class="step.s">
              <span class="ud-step-glyph" aria-hidden="true">{{ STEP_GLYPH[step.s] }}</span>
              {{ step.label }}
            </li>
          </ol>
          <p class="ud-hint update-note">{{ hint }}</p>
          <p class="update-note">
            {{ isPatch ? '更新包' : '安装包' }} {{ fmtBytes(progress.got) }}，
            {{ verify === 'sha256' ? '校验值一致' : '这个版本没附 .sha256，只比对了大小' }}。
          </p>
          <div class="ud-warn update-note warn">
            应用没有代码签名，安装时 Windows 可能提示「已保护你的电脑」，选「更多信息 → 仍要运行」。
            安装前会先关掉当前窗口，不会动 %APPDATA%\Cairn 里的内容。
          </div>
        </template>

        <!-- 已是最新 -->
        <template v-else-if="state === 'latest'">
          <div class="ud-done">
            <span class="ud-check" aria-hidden="true">✓</span>
            <span>当前 v{{ current }} 已是最新版本</span>
          </div>
          <p class="ud-hint update-note">{{ hint }}</p>
        </template>

        <!-- 失败了：给人话 + 手动下载入口 -->
        <template v-else-if="state === 'error'">
          <p class="err update-note">
            <span class="err-text">{{ error?.message }}</span>
            <a class="manual" href="#" @click.prevent="openManual">手动下载安装包</a>
          </p>
        </template>

        <!-- 浏览器里不可用 / 还没检查 -->
        <template v-else>
          <p class="ud-hint update-note">{{ hint }}</p>
        </template>
      </div>

      <footer class="ud-foot">
        <p class="ud-keep">你的内容、设置和复习记录都会保留。</p>
        <div class="update-row ud-actions">
          <button
            v-if="secondary"
            class="btn btn-ghost ud-secondary"
            type="button"
            @click="secondary.action"
          >
            {{ secondary.label }}
          </button>
          <button
            class="btn btn-primary ud-primary"
            type="button"
            :disabled="primary.disabled"
            @click="primary.action"
          >
            {{ primary.label }}
          </button>
        </div>
      </footer>
    </dialog>
  </Teleport>
</template>

<style scoped>
.update-dialog {
  width: min(560px, 100vw - 24px);
  max-height: calc(100vh - 32px);
  margin: auto;
  padding: 22px 24px 18px;
  overflow-y: auto;
  border: 1px solid var(--tac-line);
  border-radius: var(--radius-md);
  background: var(--tac-dialog-bg);
  box-shadow: var(--tac-shadow-dialog);
  clip-path: polygon(
    var(--tac-cut) 0,
    100% 0,
    100% calc(100% - var(--tac-cut)),
    calc(100% - var(--tac-cut)) 100%,
    0 100%,
    0 var(--tac-cut)
  );
}

.update-dialog[open] {
  display: flex;
  flex-direction: column;
  animation: ud-in var(--dur-overlay) var(--ease-out) backwards;
}

@keyframes ud-in {
  from {
    opacity: 0;
    transform: translateY(8px) scale(0.985);
  }

  to {
    opacity: 1;
    transform: none;
  }
}

.update-dialog::backdrop {
  background: var(--overlay-scrim);
  backdrop-filter: blur(3px);
}

@media (prefers-reduced-motion: reduce) {
  .update-dialog[open] {
    animation: none;
  }
}

.ud-head {
  flex: none;
}

.ud-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding-bottom: 12px;
  border-bottom: 1px solid var(--tac-line);
}

.ud-close {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  padding: 0;
  border: 1px solid var(--tac-line-2);
  border-radius: var(--radius-md);
  background: linear-gradient(180deg, var(--tac-panel-3), var(--tac-inset));
  color: var(--tac-text-2);
  cursor: pointer;
  clip-path: polygon(5px 0, 100% 0, 100% calc(100% - 5px), calc(100% - 5px) 100%, 0 100%, 0 5px);
  transition:
    background var(--dur-fast) var(--ease-out),
    border-color var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.ud-close:hover {
  border-color: var(--tac-accent-line);
  background: var(--tac-accent-soft);
  color: var(--tac-text);
}

.ud-close:focus {
  outline: none;
}

.ud-close:focus-visible {
  box-shadow: var(--tac-focus-inner);
}

.ud-title {
  margin: 14px 0 0;
  font-size: 26px;
  font-weight: 800;
  line-height: 1.2;
  letter-spacing: 0.015em;
  color: var(--tac-text);
}

.ud-desc {
  margin: 8px 0 0;
  font-size: var(--fs-sm);
  line-height: 1.6;
  color: var(--tac-text-2);
}

.ud-version {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 8px;
  margin: 12px 0 0;
  font-size: var(--fs-sm);
  color: var(--tac-text-2);
}

.ud-version b {
  font-family: var(--tac-mono);
  font-size: var(--fs-md);
  font-weight: 700;
  color: var(--tac-text);
}

.ud-version .ud-hot {
  color: var(--tac-accent-ink);
  text-shadow: 0 0 14px color-mix(in srgb, var(--c-primary) 24%, transparent);
}

.ud-arrow {
  color: var(--tac-accent-ink);
  font-weight: 700;
}

.ud-body {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-top: 16px;
}

/* 检查中：一条扫动红线 */
.ud-scan {
  position: relative;
  height: 4px;
  overflow: hidden;
  background: var(--tac-inset);
}

.ud-scan span {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 35%;
  background: linear-gradient(90deg, transparent, var(--tac-accent), transparent);
  animation: ud-scan 1.1s linear infinite;
}

@keyframes ud-scan {
  from {
    left: -35%;
  }

  to {
    left: 100%;
  }
}

@media (prefers-reduced-motion: reduce) {
  .ud-scan span {
    left: 32%;
    animation: none;
  }
}

.ud-hint {
  margin: 0;
  font-size: var(--fs-xs);
  line-height: 1.5;
  color: var(--tac-text-3);
  overflow-wrap: anywhere;
  word-break: normal;
}

.ud-notes {
  max-height: 128px;
  overflow-y: auto;
  padding: 10px 12px;
  border: 1px solid var(--tac-line);
  border-left: 2px solid var(--tac-accent);
  background: var(--tac-inset);
}

.ud-notes-k {
  margin: 0 0 4px;
  font-family: var(--tac-mono);
  font-size: 10px;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--tac-accent-ink);
}

.ud-notes-v {
  margin: 0;
  font-size: var(--fs-xs);
  line-height: 1.6;
  color: var(--tac-text-2);
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  word-break: normal;
}

.ud-box {
  margin: 0;
  padding: 10px 12px;
  border-left: 2px solid var(--tac-line-2);
  background: var(--tac-bg);
  font-size: var(--fs-xs);
  line-height: 1.55;
  color: var(--tac-text-3);
  overflow-wrap: anywhere;
  word-break: normal;
}

.ud-progress-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-3);
}

.ud-progress-k {
  font-size: var(--fs-xs);
  color: var(--tac-text-2);
}

.ud-progress-pct {
  font-family: var(--tac-mono);
  font-size: var(--fs-lg);
  font-weight: 700;
  color: var(--tac-text);
  font-variant-numeric: tabular-nums;
}

/* 进度条改用 width：与 transform 那条全局实现分开，读屏/脚本拿 style.width 也是真进度 */
.progress-live {
  height: 8px !important;
}

.progress-live > * {
  transform: none;
  transition: width var(--dur-progress) var(--ease-out);
}

.ud-progress-meta {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 4px 12px;
  margin: 0;
  font-family: var(--tac-mono);
  font-size: 11px;
  color: var(--tac-text-3);
  font-variant-numeric: tabular-nums;
}

/* 安装步骤清单 */
.ud-steps {
  list-style: none;
  display: flex;
  flex-wrap: wrap;
  gap: 6px 16px;
  margin: 2px 0 0;
  padding: 10px 12px;
  border: 1px solid var(--tac-line);
  background: var(--tac-bg);
  font-size: var(--fs-xs);
  color: var(--tac-text-3);
}

.ud-steps li {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  white-space: nowrap;
}

.ud-step-glyph {
  font-family: var(--tac-mono);
  font-size: 11px;
}

.ud-steps li.done {
  color: var(--tac-text-2);
}

.ud-steps li.done .ud-step-glyph {
  color: var(--tac-green-ink);
}

.ud-steps li.now {
  color: var(--tac-text);
  font-weight: 600;
}

.ud-steps li.now .ud-step-glyph {
  color: var(--tac-accent-ink);
  text-shadow: 0 0 10px var(--tac-accent-glow);
}

.ud-warn {
  padding: 10px 12px;
  border-left: 3px solid var(--tac-amber);
  background: var(--tac-amber-soft);
  font-size: var(--fs-xs);
  line-height: 1.55;
  color: var(--tac-warning-ink);
  overflow-wrap: anywhere;
  word-break: normal;
}

.ud-done {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px;
  border: 1px solid var(--tac-green-line);
  background: var(--tac-green-soft);
  font-size: var(--fs-sm);
  font-weight: 600;
  color: var(--tac-text);
}

.ud-check {
  display: inline-grid;
  place-items: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: var(--tac-green);
  color: var(--tac-on-accent);
  font-size: 12px;
  font-weight: 800;
}

.err {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 4px var(--space-2);
  margin: 0;
  padding: 10px 12px;
  border-left: 3px solid var(--tac-danger);
  background: var(--tac-danger-soft);
  font-size: var(--fs-xs);
  line-height: 1.55;
  overflow-wrap: anywhere;
  word-break: normal;
}

.err-text {
  color: var(--tac-danger-ink);
}

.manual {
  color: var(--tac-accent-ink);
  text-decoration: underline;
  text-underline-offset: 2px;
}

.manual:hover {
  color: var(--tac-accent-hi);
}

.ud-foot {
  flex: none;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px 16px;
  margin-top: 18px;
  padding-top: 14px;
  border-top: 1px solid var(--tac-line);
}

.ud-keep {
  flex: 1 1 180px;
  margin: 0;
  font-size: var(--fs-xs);
  line-height: 1.5;
  color: var(--tac-text-3);
}

.ud-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: auto;
}

.ud-actions .btn {
  min-height: 38px;
  padding: 0 18px;
  font-size: var(--fs-sm);
}

.ud-actions .ud-primary {
  min-width: 132px;
  font-size: var(--fs-md);
  font-weight: 700;
}

@media (max-width: 520px) {
  .update-dialog {
    width: 100vw;
    max-width: 100vw;
    height: 100dvh;
    max-height: 100dvh;
    margin: 0;
    padding: calc(18px + env(safe-area-inset-top, 0px)) 18px
      calc(16px + env(safe-area-inset-bottom, 0px));
    border: 0;
    clip-path: none;
    animation: none;
  }

  .ud-body {
    overflow-y: auto;
  }

  .ud-foot {
    align-items: stretch;
    margin-top: auto;
  }

  .ud-actions {
    width: 100%;
    margin-left: 0;
  }

  .ud-actions .btn {
    flex: 1;
    min-width: 0;
    min-height: 42px;
  }
}
</style>
