<script setup>
/**
 * 「关于与更新」tab（M6 T6.8 + T8.5 接线；v0.10 按设计稿改成纸感卡片）。
 *
 * 版本号取 `GET /api/version`（不是前端 package.json）：关于页要回答的是
 * 「**这个二进制**是哪一版」，前端版本只说明「界面代码是哪一版」，两者打包后可能不一致。
 * 拿不到就显示 `—`，绝不写死一个数字充数。
 *
 * 更新本身收进独立的 `UpdateDialog`（点「检查更新」打开，Esc/点遮罩都能关），
 * 下载与进度仍挂在 `useUpdater` 的模块级单例上 —— 关掉弹窗、切页签、关设置都不会断。
 */
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import { api } from '../../api/client'
import { useSettings } from '../../composables/useSettings'
import { useUpdater } from '../../composables/useUpdater'
import { fileSize, shortTime } from '../../utils/format'
import Icon from '../../ui/Icon.vue'
import UpdateDialog from './UpdateDialog.vue'

const info = ref(null)
const loading = ref(true)
const { settings, load: loadSettings } = useSettings()

const { state, latest, canUpdate, openManual, restore } = useUpdater()

const updateOpen = ref(false)

// 四个链接：仓库 / 演示 / 更新日志 / 反馈
const LINKS = [
  { label: 'GitHub 仓库', href: 'https://github.com/ChenYiming-aaa/Cairn-StudyKB' },
  { label: '在线演示', href: 'https://chenyiming-aaa.github.io/Cairn-StudyKB/' },
  { label: '更新日志', href: 'https://github.com/ChenYiming-aaa/Cairn-StudyKB/blob/main/CHANGELOG.md' },
  { label: '反馈问题', href: 'https://github.com/ChenYiming-aaa/Cairn-StudyKB/issues/new' },
]

const version = computed(() => info.value?.version || '—')
// 演示站没有打包元数据，写「源码运行」会让人以为这是本地跑起来的实例
const isDemo = import.meta.env.VITE_DEMO === '1'
const commit = computed(() => {
  const value = (info.value?.commit || '').trim()
  return value ? value.slice(0, 7) : ''
})
// 构建时间只在打包时注入；源码直跑没有，就不要编一个出来
const builtAt = computed(() => {
  const raw = (info.value?.built_at || '').trim()
  if (!raw) return ''
  const date = new Date(raw)
  if (Number.isNaN(date.getTime())) return raw
  const pad = (n) => String(n).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())} ${pad(date.getHours())}:${pad(date.getMinutes())}`
})

const platform = computed(() => (canUpdate ? '桌面版' : '浏览器'))

/** 身份卡右上角那排指标：只说看得懂的状态，不把内部枚举露出来 */
const status = computed(() => {
  if (state.value === 'error') return { tone: 'warn', text: '检查失败' }
  if (state.value === 'downloading') return { tone: 'ok', text: '正在下载' }
  return { tone: 'ok', text: '正常' }
})

/** 更新卡上那一行状态：正常时写「已是最新版本」，发现新版本直接给版本号 */
const updateLine = computed(() => {
  if (state.value === 'error') return { tone: 'warn', text: '上次检查失败' }
  if (state.value === 'downloading') return { tone: 'ok', text: '正在下载更新' }
  if (state.value === 'available' && latest.value) return { tone: 'ok', text: `发现 v${latest.value}` }
  if (state.value === 'latest') return { tone: 'ok', text: '已是最新版本' }
  return { tone: 'ok', text: '已是最新版本' }
})

onMounted(async () => {
  // 配置来源要能看见（S-3）：光有开关没人检查，等于没修
  loadSettings()
  loadBackup()
  try {
    info.value = await api.version()
  } catch {
    // 后端没起来时关于页也要能看：版本显示 —，链接照常
    info.value = null
  } finally {
    loading.value = false
  }
  // 上次下好的包还在不在：有就恢复「已准备好安装」，不必先联网检查一次。
  // 这一句是「重启后又要重新下载」的修复点 —— 状态记在主进程的持久记录里，与窗口无关。
  await restore()
})

// ── 数据备份（优化方案 v0.4 §3.3）────────────────────────────
const backupInfo = ref(null)
const backing = ref(false)
const backupNote = ref('')
const backupTone = ref('')

/** 「上次备份」那一行：时间 + 体积；从没备过就直说，不写「—」让人猜 */
const lastBackup = computed(() => {
  const last = backupInfo.value?.last
  if (!last) return '还没备份过'
  return `${shortTime(last.at)} · ${fileSize(last.size)}`
})
const backupDir = computed(() => backupInfo.value?.dir || '')

/**
 * 路径按分隔符切片，渲染时每段后面跟一个 <wbr>。
 * 只在 `\` `/` 后面断行，英文单词保持完整（单段仍超宽时由 CSS 的 overflow-wrap 兜底）。
 * 整句里夹着路径的（`从 <路径> 补过值`、后端的 hint）也走这一支。
 */
function pathParts(value) {
  const s = String(value || '')
  if (!s) return ['—']
  return s.split(/(?<=[\\/])/)
}

async function loadBackup() {
  try {
    backupInfo.value = await api.backupStatus()
  } catch {
    backupInfo.value = null   // 读不到备份状态不该把整张「关于」拖死
  }
}

async function runBackup() {
  if (backing.value) return
  backing.value = true
  backupNote.value = ''
  backupTone.value = ''
  try {
    const res = await api.backupNow()
    if (res.created) {
      backupNote.value = `已备份（${fileSize(res.size)}）`
      backupTone.value = 'ok'
    } else if (res.reason === 'already_today') {
      backupNote.value = '今天已经备过了，一天只留一份'
    } else if (res.reason === 'recent') {
      backupNote.value = '24 小时内刚备过'
    } else if (res.reason === 'error') {
      // 数据没动，只是这次没备上 —— 别让人以为出了大事
      backupNote.value = '这次没备上，内容一个字都没动'
      backupTone.value = 'warn'
    } else {
      backupNote.value = '这次没有可备份的内容'
    }
    await loadBackup()
  } catch (err) {
    backupNote.value = `这次没备上：${err.message || '稍后再试'}`
    backupTone.value = 'warn'
  } finally {
    backing.value = false
  }
}

/** 配置来源审计：`ok=false` 只表示"配置被两处拼起来过"，开发机才会出现 */
const cfg = computed(() => settings.value?.config || null)
const cfgState = computed(() => {
  const c = cfg.value
  if (!c) return { tone: '', text: '读取中…' }
  if (!c.ok) return { tone: 'bad', text: `从 ${c.legacy_file} 补过值` }
  return { tone: 'ok', text: c.strict ? '只读数据目录（严格模式）' : '只读数据目录' }
})

/** 诊断信息（提交 / 配置来源 / 路径）：排障用，收进折叠区；可一键复制发给维护者 */
const diagCopied = ref(false)
let copyTimer = null

const diagText = computed(() => {
  const lines = [
    `Cairn ${version.value}`,
    `运行平台：${platform.value}`,
    `构建时间：${builtAt.value || '—'}`,
    `提交：${commit.value || (isDemo ? 'DEMO' : 'SOURCE')}`,
    `配置来源：${cfgState.value.text}`,
  ]
  if (cfg.value?.env_file) lines.push(`配置文件：${cfg.value.env_file}`)
  if (cfg.value?.hint) lines.push(`提示：${cfg.value.hint}`)
  return lines.join('\n')
})

async function copyDiag() {
  let ok
  try {
    await navigator.clipboard.writeText(diagText.value)
    ok = true
  } catch {
    // 剪贴板 API 不可用（非安全上下文 / 权限被拒）：退回临时 textarea + execCommand
    const area = document.createElement('textarea')
    area.value = diagText.value
    area.setAttribute('readonly', '')
    area.style.position = 'fixed'
    area.style.opacity = '0'
    document.body.appendChild(area)
    area.select()
    try {
      ok = document.execCommand('copy')
    } catch {
      ok = false
    }
    area.remove()
  }
  diagCopied.value = Boolean(ok)
  clearTimeout(copyTimer)
  if (ok) copyTimer = setTimeout(() => { diagCopied.value = false }, 1600)
}

onBeforeUnmount(() => clearTimeout(copyTimer))

/** 打开更新弹窗：第一次进来（idle）由弹窗自己发起检查 */
function openUpdate() {
  updateOpen.value = true
}

/** 「更新说明」直接去 Release 页看完整说明（弹窗里只带前 20 行摘要） */
function openNotes() {
  openManual()
}
</script>

<template>
  <div class="about">
    <!-- 身份卡：品牌标 + 版本 + 提交 + 四项构建事实 -->
    <header class="id-card">
      <div class="id-top">
        <img class="id-logo" src="/logo.svg" alt="" width="44" height="44" />
        <div class="id-text">
          <div class="id-name-row">
            <h4 class="name">Cairn</h4>
            <span class="ver">v{{ loading ? '…' : version }}</span>
          </div>
          <p class="tagline">
            把看过的网页、视频、文章收进本地知识库，让模型整理成可检索、可复习的知识资产。
          </p>
        </div>
      </div>

      <div class="rule" aria-hidden="true"></div>

      <dl class="facts">
        <div class="fact">
          <dt>服务版本</dt>
          <dd class="mono">{{ loading ? '…' : version }}</dd>
        </div>
        <div class="fact">
          <dt>运行平台</dt>
          <dd>{{ platform }}</dd>
        </div>
        <div class="fact">
          <dt>运行状态</dt>
          <dd>
            <span class="status" :class="status.tone">
              <i class="dot" aria-hidden="true"></i>{{ status.text }}
            </span>
          </dd>
        </div>
        <div class="fact">
          <dt>构建时间</dt>
          <dd class="mono">{{ builtAt || '—' }}</dd>
        </div>
      </dl>

      <!-- 提交号、配置来源与文件路径只在排障时有用：首屏不铺开，收进折叠区 -->
      <details class="diag">
        <summary class="diag-summary">诊断信息</summary>
        <dl class="diag-list">
          <div class="diag-row">
            <dt>提交</dt>
            <dd class="mono">{{ commit || (isDemo ? '演示站' : '源码运行') }}</dd>
          </div>
          <div class="diag-row">
            <dt>配置来源</dt>
            <dd class="src" :class="cfgState.tone">{{ cfgState.text }}</dd>
          </div>
          <div class="diag-row">
            <dt>配置文件</dt>
            <dd class="mono diag-path">
              <template v-for="(seg, i) in pathParts(cfg?.env_file)" :key="i">{{ seg }}<wbr /></template>
            </dd>
          </div>
          <div v-if="cfg?.hint" class="diag-row">
            <dt>提示</dt>
            <dd class="diag-warn">
              <template v-for="(seg, i) in pathParts(cfg.hint)" :key="i">{{ seg }}<wbr /></template>
            </dd>
          </div>
        </dl>
        <button class="btn btn-sm diag-copy" type="button" @click="copyDiag">
          {{ diagCopied ? '已复制' : '复制诊断信息' }}
        </button>
      </details>
    </header>

    <!-- 版本与更新：一屏唯一的主按钮 -->
    <section class="upd">
      <div class="upd-main">
        <div class="upd-title-row">
          <h4 class="card-title">版本与更新</h4>
          <span class="upd-state" :class="updateLine.tone">
            <i class="dot" aria-hidden="true"></i>{{ updateLine.text }}
          </span>
        </div>
        <p class="upd-desc">
          有新版本时在这里下载完整包或增量更新包，不会动你的数据；关掉窗口下载也会继续。
        </p>
      </div>
      <div class="upd-actions">
        <button class="btn" type="button" @click="openNotes">更新说明</button>
        <button class="btn btn-primary" type="button" @click="openUpdate">检查更新</button>
      </div>
    </section>

    <div class="two-col">
      <!-- 数据备份 -->
      <section class="card">
        <div class="card-head">
          <h4 class="card-title">数据备份 <span class="card-en">BACKUP</span></h4>
        </div>
        <dl class="kvs">
          <div class="kv">
            <dt>上次备份</dt>
            <dd>{{ lastBackup }}</dd>
          </div>
          <div class="kv">
            <dt>备份位置</dt>
            <dd class="path">
              <template v-for="(seg, i) in pathParts(backupDir)" :key="i">{{ seg }}<wbr /></template>
            </dd>
          </div>
          <div class="kv">
            <dt>包含内容</dt>
            <dd>数据库快照 · 不含原件</dd>
          </div>
        </dl>
        <div class="bak-row">
          <button class="btn" type="button" :disabled="backing" @click="runBackup">
            {{ backing ? '正在备份…' : '立即备份' }}
          </button>
          <span class="note" :class="backupTone" role="status">{{ backupNote }}</span>
        </div>
        <p class="card-hint">每天自动备一次，保留最近 7 份。备份文件用任何 SQLite 工具都能打开。</p>
      </section>

      <!-- 链接 -->
      <section class="card">
        <div class="card-head">
          <h4 class="card-title">关于与链接 <span class="card-en">ABOUT</span></h4>
        </div>
        <div class="links">
          <a
            v-for="link in LINKS"
            :key="link.href"
            class="link"
            :href="link.href"
            target="_blank"
            rel="noreferrer"
          >
            <span>{{ link.label }}</span>
            <Icon name="external" :size="14" />
          </a>
        </div>
      </section>
    </div>

    <p class="tip">
      <i class="dot" aria-hidden="true"></i>
      <span>
        数据都在本机：数据库与原件都在数据目录 <code>%APPDATA%\Cairn</code>，卸载不会自动删；换电脑时复制整个数据目录即可带走。
      </span>
    </p>

    <UpdateDialog v-model:open="updateOpen" />
  </div>
</template>

<style scoped>
.about {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

/* ── 身份卡 ── */
.id-card {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px 16px;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-surface-1);
}

.id-top {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.id-logo {
  flex: none;
  display: block;
  border-radius: 12px;
}

.id-text {
  flex: 1;
  min-width: 0;
}

.id-name-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.name {
  margin: 0;
  font-family: var(--font-reading);
  font-size: 22px;
  font-weight: 600;
  line-height: 28px;
  letter-spacing: 0.02em;
  color: var(--c-text-1);
}

.ver {
  display: inline-flex;
  align-items: center;
  height: 22px;
  padding: 0 8px;
  border: 1px solid var(--c-primary-border);
  border-radius: 999px;
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 500;
  line-height: 1;
}

.tagline {
  margin: 2px 0 0;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
}

.rule {
  height: 1px;
  background: var(--c-border);
}

.facts {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin: 0;
}

.fact {
  min-width: 0;
}

.fact dt {
  font-size: 11px;
  line-height: 16px;
  color: var(--c-text-3);
  white-space: nowrap;
}

.fact dd {
  margin: 2px 0 0;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-1);
  overflow-wrap: anywhere;
}

.mono {
  font-family: var(--font-mono);
}

.status,
.src {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}

.dot {
  display: inline-block;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--c-success);
}

.dot.warn,
.status.warn .dot {
  background: var(--c-warning);
}

.src.ok {
  color: var(--c-success-ink);
}

.src.bad {
  color: var(--c-warning-ink);
}

.diag {
  border-top: 1px dashed var(--c-border);
  padding-top: 6px;
}

.diag-summary {
  width: fit-content;
  font-size: 11px;
  line-height: 16px;
  color: var(--c-text-3);
  cursor: pointer;
  user-select: none;
}

.diag-summary:hover {
  color: var(--c-text-1);
}

.diag-summary:focus-visible {
  outline: none;
  border-radius: 3px;
  box-shadow: var(--focus-ring);
}

.diag[open] .diag-summary {
  margin-bottom: 4px;
}

.diag-list {
  display: flex;
  flex-direction: column;
  gap: 2px;
  margin: 0;
}

.diag-row {
  display: flex;
  align-items: baseline;
  gap: 8px;
  min-width: 0;
}

.diag-row dt {
  flex: none;
  width: 56px;
  font-size: 11px;
  line-height: 16px;
  color: var(--c-text-3);
  white-space: nowrap;
}

.diag-row dd {
  flex: 1;
  min-width: 0;
  margin: 0;
  font-size: 11px;
  line-height: 16px;
  color: var(--c-text-2);
  overflow-wrap: anywhere;
}

.diag-path {
  font-family: var(--font-mono);
}

.diag-warn {
  color: var(--c-warning-ink);
}

.diag-copy {
  margin-top: 6px;
  min-height: 28px;
}

/* ── 版本与更新卡 ── */
.upd {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 12px 16px;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-surface-1);
}

.upd-main {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.upd-title-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  margin: 0;
  font-size: var(--fs-md);
  font-weight: 600;
  line-height: 20px;
  color: var(--c-text-1);
}

.card-en {
  font-family: var(--font-mono);
  font-size: 10px;
  font-weight: 500;
  letter-spacing: 0.08em;
  line-height: 20px;
  color: var(--c-text-3);
}

.upd-state {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: var(--fs-xs);
  font-weight: 500;
  line-height: 18px;
  color: var(--c-success-ink);
}

.upd-state.warn {
  color: var(--c-warning-ink);
}

.upd-state.warn .dot {
  background: var(--c-warning);
}

.upd-desc {
  margin: 0;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
}

.upd-actions {
  flex: none;
  display: flex;
  align-items: center;
  gap: 8px;
}

.btn {
  min-height: 36px;
  padding: 0 14px;
  border-radius: var(--radius-sm);
  font-size: var(--fs-sm);
  font-weight: 600;
}

/* ── 两列：备份 + 链接 ── */
.two-col {
  display: flex;
  align-items: stretch;
  gap: 12px;
}

.card {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 14px 16px;
  border: 1px solid var(--c-border);
  border-radius: var(--radius-md);
  background: var(--c-surface-1);
}

.card-head {
  display: flex;
  align-items: center;
  gap: 8px;
}

.kvs {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin: 0;
}

.kv {
  display: flex;
  align-items: baseline;
  gap: 10px;
  min-width: 0;
}

.kv dt {
  flex: none;
  width: 64px;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
}

.kv dd {
  flex: 1;
  min-width: 0;
  margin: 0;
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-1);
  overflow-wrap: anywhere;
}

.bak-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.note {
  font-size: var(--fs-xs);
  line-height: 18px;
  color: var(--c-text-3);
}

.note.ok {
  color: var(--c-success-ink);
}

.note.warn {
  color: var(--c-warning-ink);
}

.card-hint {
  margin: 0;
  font-size: 11px;
  line-height: 16px;
  color: var(--c-text-3);
}

.links {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  min-height: 26px;
  color: var(--c-text-2);
  font-size: var(--fs-sm);
  line-height: 18px;
  text-decoration: none;
  transition: color var(--dur-fast) var(--ease-out);
}

.link:hover {
  color: var(--c-primary-ink);
}

.link:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
  border-radius: 4px;
}

.link :deep(.icon) {
  flex: none;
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
  background: var(--c-primary);
}

.tip code {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--c-text-1);
}

/* ── 手机档：单列、44 热区 ── */
@media (max-width: 899px) {
  .facts {
    grid-template-columns: minmax(0, 1fr);
    gap: 6px;
  }

  .fact {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 10px;
  }

  .fact dt {
    flex: none;
  }

  .fact dd {
    margin: 0;
    text-align: right;
  }

  .upd {
    flex-direction: column;
    align-items: stretch;
    gap: 10px;
    padding: 14px;
  }

  .upd-actions .btn {
    flex: 1;
    min-height: 44px;
  }

  .two-col {
    flex-direction: column;
  }

  .card {
    padding: 14px;
  }

  .link {
    min-height: 36px;
  }

  .bak-row .btn {
    min-height: 44px;
  }

  .tip {
    align-items: flex-start;
    padding: 10px 12px;
  }

  .tip .dot {
    margin-top: 6px;
  }
}
</style>
