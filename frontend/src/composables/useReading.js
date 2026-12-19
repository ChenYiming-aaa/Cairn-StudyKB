/**
 * 阅读记录（v7，2026-12-19）：本机先记，登录后自动合并到账号，跨设备同步。
 *
 * 存储分工：
 * - 本机：localStorage `cairn.read.{itemId}` = `{progress, position, updatedAt, synced}`，
 *   不登录也能记住读到哪；登录后 `synced: false` 的记录会被并入服务端。
 * - 云端：`/api/me/reading`（账号隔离）。合并语义在服务端：progress 取最远，
 *   position / updated_at 取较新的一次；所以同一台设备回翻、换设备续读都不会把进度倒退。
 *
 * 记录列表用游标翻页（不是 offset）：读过的内容会因再次阅读被顶到最前，
 * offset 会让「加载更多」重复或漏项；`next_cursor` 固定指向上次最后一页之后更早的记录。
 */
import { ref } from 'vue'

import { api, friendlyMessage, getAuthToken, setAuthToken } from '../api/client'

const KEY_PREFIX = 'cairn.read.'
export const RECORDS_PAGE = 10
export const DONE_THRESHOLD = 0.98
// 单次 sync 上限（后端 Field(max_length=200)）
const SYNC_BATCH = 200
// 滚动停下后再上报，避免每一帧都写存储 / 发请求
const FLUSH_DELAY = 1200

function clamp01(value) {
  const n = Number(value)
  if (!Number.isFinite(n)) return 0
  return Math.min(1, Math.max(0, n))
}

function storage() {
  try {
    return typeof localStorage !== 'undefined' ? localStorage : null
  } catch {
    return null
  }
}

function readLocal(itemId) {
  const store = storage()
  if (!store) return null
  try {
    const raw = store.getItem(`${KEY_PREFIX}${itemId}`)
    if (!raw) return null
    const data = JSON.parse(raw)
    if (!data || typeof data !== 'object') return null
    return {
      item_id: Number(itemId),
      progress: clamp01(data.progress),
      position: clamp01(data.position ?? data.progress),
      updatedAt: String(data.updatedAt || ''),
      synced: Boolean(data.synced),
      title: typeof data.title === 'string' ? data.title : '',
      category: typeof data.category === 'string' ? data.category : '',
    }
  } catch {
    return null
  }
}

function writeLocal(itemId, entry) {
  const store = storage()
  if (!store) return
  try {
    store.setItem(
      `${KEY_PREFIX}${itemId}`,
      JSON.stringify({
        progress: Math.round(clamp01(entry.progress) * 10000) / 10000,
        position: Math.round(clamp01(entry.position) * 10000) / 10000,
        updatedAt: entry.updatedAt || new Date().toISOString(),
        synced: Boolean(entry.synced),
        ...(entry.title ? { title: entry.title } : {}),
        ...(entry.category ? { category: entry.category } : {}),
      })
    )
  } catch {
    // 存储满了 / 被禁：这次进度只在内存里，不影响阅读
  }
}

function removeLocal(itemId) {
  const store = storage()
  if (!store) return
  try {
    store.removeItem(`${KEY_PREFIX}${itemId}`)
  } catch {
    // 忽略
  }
}

/** 继续阅读（今日 / 仪表盘用）：本机最近在读的几条，按最近阅读倒序 */
export function recentLocalReading(limit = 3) {
  return localEntries()
    .filter((entry) => entry.progress >= 0.01)
    .sort((a, b) => String(b.updatedAt).localeCompare(String(a.updatedAt)))
    .slice(0, limit)
}

/** 扫出本机所有阅读记录（按 itemId 数字键过滤，不碰别的 cairn.* 键） */
function localEntries() {
  const store = storage()
  if (!store) return []
  const out = []
  for (let i = 0; i < store.length; i += 1) {
    const key = store.key(i)
    if (!key || !key.startsWith(KEY_PREFIX)) continue
    const suffix = key.slice(KEY_PREFIX.length)
    if (!/^\d+$/.test(suffix)) continue
    const entry = readLocal(Number(suffix))
    if (entry) out.push(entry)
  }
  return out
}

// ── 记录列表状态（模块级单例）──────────────────────────────

const records = ref([])
const recordsTotal = ref(0)
const recordsCursor = ref(null)
const recordsHasMore = ref(false)
const recordsLoading = ref(false)
const recordsMoreLoading = ref(false)
const recordsError = ref('')
const recordsLoaded = ref(false)
// 记录接口收到 401（令牌过期 / 被注销）：界面据此清会话并切回登录
const recordsAuthExpired = ref(false)

let flushTimer = null
let flushing = null
let flushAgain = false

export function resetRecords() {
  records.value = []
  recordsTotal.value = 0
  recordsCursor.value = null
  recordsHasMore.value = false
  recordsLoading.value = false
  recordsMoreLoading.value = false
  recordsError.value = ''
  recordsLoaded.value = false
  recordsAuthExpired.value = false
}

function scheduleFlush(delay = FLUSH_DELAY) {
  if (!getAuthToken()) return
  if (flushTimer) clearTimeout(flushTimer)
  flushTimer = setTimeout(() => {
    flushTimer = null
    flushNow().catch(() => {})
  }, delay)
}

/**
 * 记录一次阅读进度。
 * - 只有 progress ≥ 1% 才落盘：刚打开还没开始读的 0 不会制造一条空记录；
 * - progress 取本机最大（回翻不倒退），position 用当前位置，时间用本次时间。
 */
export function recordRead(itemId, progress, meta = {}) {
  const id = Number(itemId)
  if (!Number.isFinite(id) || id <= 0) return
  const value = clamp01(progress)
  if (value < 0.01) return
  const prev = readLocal(id)
  const next = {
    item_id: id,
    progress: Math.max(prev?.progress || 0, value),
    position: value,
    updatedAt: new Date().toISOString(),
    synced: false,
    title: String(meta.title || prev?.title || ''),
    category: String(meta.category || prev?.category || ''),
  }
  if (
    prev &&
    prev.synced === false &&
    Math.abs(next.progress - prev.progress) < 0.002 &&
    Math.abs(next.position - prev.position) < 0.002
  ) {
    return
  }
  writeLocal(id, next)
  scheduleFlush()
  // 列表已加载过时，本机也同步更新对应行（并推到最前），打开弹窗时无需等刷新
  if (recordsLoaded.value && records.value.length) {
    const now = new Date().toISOString()
    const existing = records.value.find((r) => r.item_id === id)
    if (existing) {
      const merged = {
        ...existing,
        progress: next.progress,
        position: next.position,
        percent: Math.round(next.progress * 100),
        completed: next.progress >= DONE_THRESHOLD,
        updated_at: now,
      }
      records.value = [merged, ...records.value.filter((r) => r.item_id !== id)]
    }
  }
}

/** 把本机记录批量并到服务端；成功后就地更新本机缓存（含服务端更远/更新的合并值）。 */
export async function flushNow() {
  if (!getAuthToken()) return
  if (flushing) {
    flushAgain = true
    return flushing
  }
  const pending = localEntries().filter((entry) => !entry.synced)
  if (!pending.length) return

  flushing = (async () => {
    try {
      for (let start = 0; start < pending.length; start += SYNC_BATCH) {
        const batch = pending.slice(start, start + SYNC_BATCH)
        const res = await api.readingSync({
          items: batch.map((entry) => ({
            item_id: entry.item_id,
            progress: entry.progress,
            position: entry.position,
            updated_at: entry.updatedAt,
          })),
        })
        const missing = new Set(res.missing || [])
        for (const item of res.items || []) {
          const local = readLocal(item.item_id)
          if (!local) continue
          const sent = batch.find((entry) => entry.item_id === item.item_id)
          // 请求在路上时用户又读了：保留本机新位置，只吸收服务端更远的 progress
          if (sent && local.updatedAt !== sent.updatedAt) {
            writeLocal(item.item_id, {
              ...local,
              progress: Math.max(local.progress, item.progress),
              synced: false,
            })
          } else {
            writeLocal(item.item_id, {
              progress: item.progress,
              position: item.position,
              updatedAt: item.updated_at,
              synced: true,
            })
          }
        }
        for (const id of missing) removeLocal(id)
      }
    } catch (err) {
      // 失败（断网 / 服务没起 / 401）保留本机待同步标记，下次滚动或登录时再试
      if (err?.status === 401) {
        setAuthToken('')
        recordsAuthExpired.value = true
      }
    } finally {
      flushing = null
      if (flushAgain) {
        flushAgain = false
        scheduleFlush(200)
      }
    }
  })()
  return flushing
}

/** 登录 / 启动恢复会话时调用：把本机全部记录（含已同步的）与服务端合并，吸收另一端进度。 */
export async function syncLocal() {
  if (!getAuthToken()) return
  if (flushTimer) {
    clearTimeout(flushTimer)
    flushTimer = null
  }
  const entries = localEntries()
  if (!entries.length) return
  try {
    for (let start = 0; start < entries.length; start += SYNC_BATCH) {
      const batch = entries.slice(start, start + SYNC_BATCH)
      const res = await api.readingSync({
        items: batch.map((entry) => ({
          item_id: entry.item_id,
          progress: entry.progress,
          position: entry.position,
          updated_at: entry.updatedAt || undefined,
        })),
      })
      for (const item of res.items || []) {
        writeLocal(item.item_id, {
          progress: item.progress,
          position: item.position,
          updatedAt: item.updated_at,
          synced: true,
        })
      }
      for (const id of res.missing || []) removeLocal(id)
    }
  } catch {
    // 登录成功但同步失败（例如临时断网）：本机记录仍带待同步标记，下一次 flush 继续
    entries.forEach((entry) => {
      if (!entry.synced) scheduleFlush(3000)
    })
  }
}

/** 拉取第一页阅读记录（重置列表） */
export async function loadRecords() {
  if (!getAuthToken()) {
    resetRecords()
    return
  }
  recordsLoading.value = true
  recordsError.value = ''
  try {
    await flushNow()
    const data = await api.readingList({ limit: RECORDS_PAGE })
    records.value = data.items || []
    recordsTotal.value = data.total || 0
    recordsHasMore.value = Boolean(data.has_more)
    recordsCursor.value = data.next_cursor || null
    recordsLoaded.value = true
  } catch (err) {
    const message = friendlyMessage(err)
    if (err?.status === 401) {
      setAuthToken('')
      resetRecords()
      recordsError.value = message
      recordsAuthExpired.value = true
    } else {
      recordsError.value = message
    }
  } finally {
    recordsLoading.value = false
  }
}

/** 「加载更多...」：用上一页的 next_cursor 取更早的记录，按 item_id 去重后追加 */
export async function loadMoreRecords() {
  if (!getAuthToken() || recordsMoreLoading.value || !recordsHasMore.value || !recordsCursor.value) {
    return
  }
  recordsMoreLoading.value = true
  recordsError.value = ''
  try {
    const data = await api.readingList({ limit: RECORDS_PAGE, cursor: recordsCursor.value })
    const seen = new Set(records.value.map((row) => row.item_id))
    records.value = [...records.value, ...(data.items || []).filter((row) => !seen.has(row.item_id))]
    recordsTotal.value = data.total ?? recordsTotal.value
    recordsHasMore.value = Boolean(data.has_more)
    recordsCursor.value = data.next_cursor || null
  } catch (err) {
    recordsError.value = friendlyMessage(err)
    if (err?.status === 401) {
      setAuthToken('')
      recordsAuthExpired.value = true
    }
  } finally {
    recordsMoreLoading.value = false
  }
}

/** 测试 / 调试用：清空本机阅读缓存（不删服务端记录） */
export function clearLocalReading() {
  for (const entry of localEntries()) removeLocal(entry.item_id)
}

export function useReading() {
  return {
    records,
    recordsTotal,
    recordsCursor,
    recordsHasMore,
    recordsLoading,
    recordsMoreLoading,
    recordsError,
    recordsLoaded,
    recordsAuthExpired,
    syncLocal,
    flushNow,
    loadRecords,
    loadMoreRecords,
    resetRecords,
    recordRead,
  }
}
