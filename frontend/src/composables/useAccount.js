/**
 * 账号（v7，2026-12-19）：注册 / 登录 / 退出 / 当前用户；模块级单例。
 *
 * - 令牌由 `api/client.js` 统一存取（localStorage `cairn.account.token`），这里只管用户态；
 * - 登录 / 注册成功后立刻把本机阅读记录合并上云（`syncLocal`），换设备也能接着读；
 * - 退出只清会话与记录列表，本机 `cairn.read.*` 仍保留（不登录也能本地记，下次登录再合并）。
 */
import { ref } from 'vue'

import { api, getAuthToken, setAuthToken } from '../api/client'
import { resetRecords, syncLocal } from './useReading'

const user = ref(null)
const ready = ref(false)
const accountOpen = ref(false)

let initPromise = null

async function afterLogin() {
  await syncLocal()
}

/** 应用启动时调一次：有令牌就向 /me 确认真伪；401 清掉本地令牌。 */
function init() {
  if (initPromise) return initPromise
  initPromise = (async () => {
    if (!getAuthToken()) {
      ready.value = true
      return null
    }
    try {
      const data = await api.accountMe()
      user.value = data.user || null
      if (user.value) await afterLogin()
    } catch (err) {
      if (err?.status === 401) {
        setAuthToken('')
        user.value = null
        resetRecords()
      }
    } finally {
      ready.value = true
    }
    return user.value
  })()
  return initPromise
}

async function sendCode(account) {
  return api.accountCode({ account })
}

async function login(payload) {
  const data = await api.accountLogin(payload)
  setAuthToken(data.token)
  user.value = data.user || null
  await afterLogin()
  return data
}

async function register(payload) {
  const data = await api.accountRegister(payload)
  setAuthToken(data.token)
  user.value = data.user || null
  await afterLogin()
  return data
}

async function logout() {
  try {
    await api.accountLogout()
  } catch {
    // 断网时也要能退出：本地令牌一清，服务端会话到期自然失效
  }
  setAuthToken('')
  user.value = null
  resetRecords()
}

/** 登录状态失效（例如 /me 或同步返回 401）时由界面调用：只清本地，不调接口 */
function clearSession() {
  setAuthToken('')
  user.value = null
  resetRecords()
}

function openAccount() {
  accountOpen.value = true
}

function closeAccount() {
  accountOpen.value = false
}

export function useAccount() {
  return {
    user,
    ready,
    accountOpen,
    init,
    sendCode,
    login,
    register,
    logout,
    clearSession,
    openAccount,
    closeAccount,
  }
}
