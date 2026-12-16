<script setup>
/**
 * 「关于与更新」tab（M6 T6.8 + T8.5 接线）。
 *
 * 版本号取 `GET /api/version`（不是前端 package.json）：关于页要回答的是
 * 「**这个二进制**是哪一版」，前端版本只说明「界面代码是哪一版」，两者打包后可能不一致。
 * 拿不到就显示 `—`，绝不写死一个数字充数。
 *
 * 2026-12-16 改版：按参考图的控制台版式拆成「身份卡 + 左列构建/配置/备份 + 右列版本状态/链接」。
 * 更新本身收进独立的 `UpdateDialog`（点「检查与更新」打开，Esc/点遮罩都能关），
 * 下载与进度仍挂在 `useUpdater` 的模块级单例上 —— 关掉弹窗、切页签、关设置都不会断。
 */
import { computed, onMounted, ref } from 'vue'

import { api } from '../../api/client'
import { useSettings } from '../../composables/useSettings'
import { useUpdater } from '../../composables/useUpdater'
import { fileSize, shortTime } from '../../utils/format'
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
 *
 * 原来靠 `word-break: break-all` 兜底，浏览器在任意字符处断行 ——
 * 390 宽下 `C:\Users\cwqjk\Desktop\…` 被切成 `Deskto` / `p\知识库…`，
 * 英文单词从中间腰斩，看着像排版坏了。给了 <wbr> 之后只在 `\` `/` 后面断，
 * 单词保持完整（单段仍超宽时由 CSS 的 overflow-wrap 兜底）。
 *
 * 整句里夹着路径的（`从 <路径> 补过值`、后端的 hint）也走这一支：
 * 切完只有路径段带断点，句子本身保持原样。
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
    <!-- 身份卡：参考图顶部那块「系统身份」 -->
    <header class="id-card tac-panel">
      <div class="id-main">
        <span class="id-tile" aria-hidden="true">
          <img src="/logo.svg" alt="" width="34" height="34" />
        </span>
        <div class="id-text">
          <p class="tac-eyebrow">CAIRN <i>//</i> SYSTEM IDENTITY</p>
          <h4 class="name">
            Cairn
            <span class="ver">v{{ loading ? '…' : version }}</span>
          </h4>
          <p class="tagline">
            把看过的网页、视频、文章收进本地知识库，让模型整理成可检索、可复习的知识资产。
          </p>
        </div>
      </div>
      <dl class="metrics">
        <div class="metric">
          <dt>当前构建</dt>
          <dd class="mono">v{{ loading ? '…' : version }}</dd>
        </div>
        <div class="metric">
          <dt>运行平台</dt>
          <dd>{{ platform }}</dd>
        </div>
        <div class="metric">
          <dt>运行状态</dt>
          <dd :class="status.tone">
            <i class="dot" aria-hidden="true"></i>{{ status.text }}
          </dd>
        </div>
      </dl>
    </header>

    <div class="cols">
      <div class="col">
        <section class="tac-panel panel">
          <header class="panel-head">
            <h5 class="block-title">PROJECT <i>//</i> 构建与配置</h5>
            <span class="panel-code">NODE 01</span>
          </header>
          <dl class="facts">
            <div class="fact">
              <dt>提交</dt>
              <dd>{{ commit || (isDemo ? '在线演示，不含构建信息' : '源码运行，没有提交号') }}</dd>
            </div>
            <div class="fact">
              <dt>构建时间</dt>
              <dd>{{ builtAt || (isDemo ? '在线演示，不含构建信息' : '源码运行，没有构建时间') }}</dd>
            </div>
            <div class="fact">
              <dt>配置文件</dt>
              <dd class="path">
                <template v-for="(seg, i) in pathParts(cfg?.env_file)" :key="i">{{ seg }}<wbr /></template>
              </dd>
            </div>
            <div class="fact">
              <dt>有没有从老地方拿过配置</dt>
              <dd>
                <span class="src" :class="cfgState.tone">
                  <template v-for="(seg, i) in pathParts(cfgState.text)" :key="i">{{ seg }}<wbr /></template>
                </span>
              </dd>
            </div>
          </dl>
          <p v-if="cfg?.hint" class="panel-note">
            <template v-for="(seg, i) in pathParts(cfg.hint)" :key="i">{{ seg }}<wbr /></template>
          </p>
        </section>

        <section class="tac-panel panel">
          <header class="panel-head">
            <h5 class="block-title">BACKUP <i>//</i> 数据备份</h5>
          </header>
          <dl class="facts">
            <div class="fact">
              <dt>上次备份</dt>
              <dd>{{ lastBackup }}</dd>
            </div>
            <div class="fact">
              <dt>备份位置</dt>
              <dd class="path">
                <template v-for="(seg, i) in pathParts(backupDir)" :key="i">{{ seg }}<wbr /></template>
              </dd>
            </div>
          </dl>
          <div class="backup-row">
            <button class="btn btn-sm" type="button" :disabled="backing" @click="runBackup">
              {{ backing ? '正在备份…' : '立即备份' }}
            </button>
            <span class="note" :class="{ ok: backupTone === 'ok', warn: backupTone === 'warn' }">
              {{ backupNote }}
            </span>
          </div>
          <p class="panel-note">每天自动备一次，保留最近 7 份。备份文件用任何 SQLite 工具都能打开。</p>
        </section>
      </div>

      <div class="col">
        <section class="tac-panel panel release">
          <header class="panel-head">
            <h5 class="block-title">RELEASE <i>//</i> 版本状态</h5>
            <span class="live"><i class="dot" aria-hidden="true"></i>本机</span>
          </header>
          <p class="big-ver">v{{ loading ? '…' : version }}</p>
          <p class="rel-sub">本地知识库 · 模型与复习</p>

          <div class="kv">
            <span class="kv-k">更新来源</span>
            <span class="kv-v kv-red">GITHUB // RELEASES</span>
          </div>
          <div class="kv">
            <span class="kv-k">隐私边界</span>
            <span class="kv-v"><i class="dot red" aria-hidden="true"></i>内容只发给你配置的模型接口</span>
          </div>

          <p v-if="state === 'available'" class="found">发现 v{{ latest }}</p>

          <div class="rel-actions">
            <button class="btn btn-primary rel-btn" type="button" @click="openNotes">
              更新说明
            </button>
            <button class="btn rel-btn rel-check" type="button" @click="openUpdate">
              检查与更新
            </button>
          </div>
        </section>

        <section class="tac-panel panel">
          <header class="panel-head">
            <h5 class="block-title">LINKS <i>//</i> 相关链接</h5>
          </header>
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
              <span class="arrow" aria-hidden="true">↗</span>
            </a>
          </div>
        </section>

        <p class="privacy">
          数据目录 <code>%APPDATA%\Cairn</code>：卸载不会删里面的内容。
        </p>
      </div>
    </div>

    <UpdateDialog v-model:open="updateOpen" />
  </div>
</template>

<style scoped>
.about {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

/* ── 身份卡 ── */
.id-card {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px 18px;
  padding: 8px 14px;
}

.id-main {
  display: flex;
  align-items: center;
  gap: 14px;
  min-width: 0;
}

.id-tile {
  flex: none;
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  border: 1px solid var(--tac-accent-line);
  background: linear-gradient(180deg, var(--tac-panel-3), var(--tac-inset));
  box-shadow:
    inset 0 0 18px var(--tac-accent-soft-2),
    0 0 18px var(--tac-accent-glow);
  clip-path: polygon(9px 0, 100% 0, 100% calc(100% - 9px), calc(100% - 9px) 100%, 0 100%, 0 9px);
}

.id-tile img {
  display: block;
  border-radius: 6px;
}

.id-text {
  min-width: 0;
}

.name {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 8px;
  margin: 0;
  font-size: 21px;
  font-weight: 800;
  line-height: 1.15;
  letter-spacing: 0.02em;
  color: var(--tac-text);
  text-shadow: 0 0 22px color-mix(in srgb, var(--c-primary) 18%, transparent);
}

.ver {
  font-family: var(--tac-mono);
  font-size: var(--fs-xs);
  font-weight: 700;
  letter-spacing: 0.02em;
  color: var(--tac-accent-ink);
  text-shadow: none;
}

.tagline {
  margin: 2px 0 0;
  max-width: 480px;
  font-size: var(--fs-xs);
  color: var(--tac-text-2);
  line-height: 1.55;
}

.metrics {
  display: flex;
  margin: 0;
}

.metric {
  padding: 0 12px;
  border-left: 1px solid var(--tac-line);
}

.metric dt {
  font-family: var(--tac-mono);
  font-size: 10px;
  letter-spacing: 0.12em;
  color: var(--tac-text-3);
  white-space: nowrap;
}

.metric dd {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 3px 0 0;
  font-size: var(--fs-xs);
  font-weight: 600;
  color: var(--tac-text);
  white-space: nowrap;
}

.metric dd.mono {
  font-family: var(--tac-mono);
}

.metric dd.ok {
  color: var(--tac-green-ink);
}

.metric dd.warn {
  color: var(--tac-warning-ink);
}

.dot {
  display: inline-block;
  flex: none;
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--tac-green);
  box-shadow: 0 0 8px var(--tac-green);
}

.dot.red {
  background: var(--tac-accent);
  box-shadow: 0 0 8px var(--tac-accent);
}

/* ── 双列 ── */
.cols {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
  gap: 10px;
  align-items: start;
}

.col {
  display: flex;
  flex-direction: column;
  gap: 7px;
  min-width: 0;
}

.panel {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 8px 14px 9px;
}

.panel-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 0;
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

.panel-code {
  font-family: var(--tac-mono);
  font-size: 10px;
  letter-spacing: 0.12em;
  color: var(--tac-text-3);
}

/* 键值行：左边标签、右边等宽值，标签列固定宽让上下对齐 */
.facts {
  display: flex;
  flex-direction: column;
  margin: 0;
}

.fact {
  display: grid;
  grid-template-columns: 128px minmax(0, 1fr);
  align-items: baseline;
  gap: 10px;
  padding: 3px 0;
  border-bottom: 1px dashed var(--c-border);
}

.fact:last-child {
  border-bottom: 0;
  padding-bottom: 2px;
}

.fact dt {
  font-size: var(--fs-xs);
  color: var(--tac-text-3);
  line-height: 1.5;
}

.fact dd {
  margin: 0;
  font-family: var(--tac-mono);
  font-size: var(--fs-xs);
  color: var(--tac-text);
  overflow-wrap: anywhere;
  word-break: normal;
  line-height: 1.5;
}

.fact dd.path {
  line-height: 1.45;
}

.src {
  font-family: var(--font-ui);
  font-size: var(--fs-xs);
  color: var(--tac-text);
  overflow-wrap: anywhere;
  word-break: normal;
}

.src.ok {
  color: var(--tac-green-ink);
}

.src.bad {
  color: var(--tac-warning-ink);
}

.panel-note {
  margin: 0;
  font-size: var(--fs-xs);
  color: var(--tac-text-3);
  line-height: 1.5;
  overflow-wrap: anywhere;
  word-break: normal;
}

.backup-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 1px;
}

.note {
  font-size: var(--fs-xs);
  color: var(--tac-text-3);
  line-height: 1.45;
  overflow-wrap: anywhere;
  word-break: normal;
}

.note.ok {
  color: var(--tac-green-ink);
}

.note.warn {
  color: var(--tac-warning-ink);
}

/* ── 右列：版本状态 ── */
.big-ver {
  margin: 0;
  font-size: 27px;
  font-weight: 800;
  font-style: italic;
  line-height: 1.1;
  letter-spacing: 0.01em;
  color: var(--tac-accent-ink);
  text-shadow: 0 0 26px color-mix(in srgb, var(--c-primary) 26%, transparent);
}

.rel-sub {
  margin: 0 0 6px;
  font-size: var(--fs-xs);
  color: var(--tac-text-2);
}

.live {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-family: var(--tac-mono);
  font-size: 10px;
  letter-spacing: 0.1em;
  color: var(--tac-green-ink);
}

.kv {
  display: flex;
  flex-direction: column;
  gap: 1px;
  padding: 6px 10px;
  border: 1px solid var(--tac-line);
  background: var(--tac-bg);
}

.kv + .kv {
  margin-top: 5px;
}

.kv-k {
  font-family: var(--tac-mono);
  font-size: 10px;
  letter-spacing: 0.12em;
  color: var(--tac-text-3);
}

.kv-v {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  font-size: var(--fs-xs);
  font-weight: 600;
  line-height: 1.5;
  color: var(--tac-text);
  overflow-wrap: anywhere;
  word-break: normal;
}

.kv-v .dot {
  margin-top: 5px;
}

.kv-red {
  font-family: var(--tac-mono);
  font-size: 11px;
  letter-spacing: 0.04em;
  color: var(--tac-accent-ink);
}

.found {
  margin: 10px 0 0;
  font-size: var(--fs-xs);
  font-weight: 600;
  color: var(--tac-green-ink);
}

.rel-actions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 10px;
  margin-top: 8px;
}

.rel-btn {
  width: 100%;
  min-height: 36px;
  padding: 0 10px;
}

/* ── 链接 ── */
.links {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 6px;
}

.link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  min-height: 26px;
  padding: 2px 8px;
  border: 1px solid var(--tac-line);
  background: var(--tac-inset);
  color: var(--tac-text);
  font-size: var(--fs-xs);
  text-decoration: none;
  transition:
    border-color var(--dur-fast) var(--ease-out),
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.link:hover {
  border-color: var(--tac-accent-line);
  background: var(--tac-accent-soft);
  color: var(--tac-text);
}

.link:focus-visible {
  outline: none;
  box-shadow: inset 0 0 0 2px var(--tac-accent);
}

.arrow {
  color: var(--tac-accent-ink);
}

.privacy {
  margin: 0;
  padding-top: 0;
  font-size: 11px;
  color: var(--tac-text-3);
  line-height: 1.55;
  overflow-wrap: anywhere;
  word-break: normal;
}

.privacy code {
  padding: 0 3px;
  border-radius: 2px;
  background: var(--tac-panel-3);
  font-family: var(--tac-mono);
  color: var(--tac-text-2);
}

@media (max-width: 899px) {
  .id-card {
    align-items: flex-start;
    padding: 11px 12px;
  }

  .metrics {
    width: 100%;
    padding-top: 10px;
    border-top: 1px solid var(--tac-line);
  }

  .metric {
    flex: 1;
    min-width: 0;
    padding: 0 10px;
  }

  .metric:first-child {
    padding-left: 0;
    border-left: 0;
  }

  .cols {
    grid-template-columns: minmax(0, 1fr);
  }

  .panel {
    padding: 10px 12px 11px;
  }

  .col {
    gap: 10px;
  }

  .fact {
    grid-template-columns: 104px minmax(0, 1fr);
    gap: 8px;
  }

  .big-ver {
    font-size: 26px;
  }
}
</style>
