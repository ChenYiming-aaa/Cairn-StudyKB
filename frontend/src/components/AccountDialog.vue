<script setup>
/**
 * 账户与阅读记录（v7，2026-12-19）。
 *
 * 一个模态窗口装两件事：
 * - 未登录：登录 / 注册（账号 + 密码 + 验证码）两段切换；
 * - 已登录：账号信息、退出登录，以及阅读记录列表（标题 + 已读进度 + 分类 + 时间）。
 *
 * 记录列表底部「加载更多...」按游标取更早的记录（`useReading.loadMoreRecords`）；
 * 点任意一条记录 → 关掉窗口并打开那条内容，接着读。
 *
 * 模态壳复用 `ui/Dialog.vue`（原生 <dialog>：焦点圈定、Esc、背景 inert 都由浏览器给）。
 */
import { nextTick, onBeforeUnmount, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import ReadingRecordRow from './list/ReadingRecordRow.vue'
import { friendlyMessage } from '../api/client'
import { useAccount } from '../composables/useAccount'
import { useReading } from '../composables/useReading'
import { useUi } from '../composables/useUi'
import Button from '../ui/SpringButton.vue'
import Dialog from '../ui/Dialog.vue'
import EmptyState from '../ui/EmptyState.vue'
import Field from '../ui/Field.vue'
import Icon from '../ui/Icon.vue'
import Input from '../ui/Input.vue'
import Skeleton from '../ui/Loading.vue'

const router = useRouter()
const { openItem } = useUi()
const {
  user, ready, accountOpen, closeAccount, sendCode, login, register, logout, clearSession,
} = useAccount()
const {
  records, recordsTotal, recordsHasMore, recordsLoading, recordsMoreLoading, recordsError,
  recordsAuthExpired, loadRecords, loadMoreRecords,
} = useReading()

const mode = ref('login') // login | register
const loginForm = reactive({ account: '', password: '' })
const registerForm = reactive({ account: '', code: '', password: '' })
const busy = ref(false)
const sending = ref(false)
const loggingOut = ref(false)
const authError = ref('')
const codeNotice = ref('')
const countdown = ref(0)
let countdownTimer = null

function setMode(next) {
  if (mode.value === next) return
  mode.value = next
  authError.value = ''
  codeNotice.value = ''
}

function startCountdown(seconds) {
  countdown.value = Math.max(0, Math.ceil(Number(seconds) || 0))
  if (countdownTimer) clearInterval(countdownTimer)
  countdownTimer = setInterval(() => {
    countdown.value -= 1
    if (countdown.value <= 0) {
      countdown.value = 0
      clearInterval(countdownTimer)
      countdownTimer = null
    }
  }, 1000)
}

async function onSendCode() {
  if (sending.value || countdown.value > 0) return
  authError.value = ''
  codeNotice.value = ''
  const account = registerForm.account.trim()
  if (!account) {
    authError.value = '先填账号，再获取验证码'
    return
  }
  sending.value = true
  try {
    const res = await sendCode(account)
    if (res.delivery === 'local' && res.code) {
      registerForm.code = res.code
      codeNotice.value = `本机递送：验证码 ${res.code}，10 分钟内有效，已自动填入`
    } else {
      codeNotice.value = `验证码已发到 ${account}，10 分钟内有效`
    }
    startCountdown(res.resend_after || 60)
  } catch (err) {
    // 限流（429）也进入倒计时：后端把剩余秒数放在 message 与 detail=retry_after=N 里。
    // 只弹一句「等一会儿」按钮却还能点，用户只会再点一次再撞一次墙。
    const limited = err?.status === 429 && err?.code === 'CODE_TOO_FREQUENT'
    if (limited) {
      const fromDetail = /retry_after=(\d+)/.exec(String(err.detail || ''))
      const fromMsg = /(\d+)\s*秒/.exec(String(err.message || ''))
      const wait = Number(fromDetail?.[1] || fromMsg?.[1] || 0)
      if (wait > 0) startCountdown(wait)
    }
    // 限流时后端已说清「N 秒后再试」，别被通用文案「稍等一会儿」盖掉
    authError.value = limited && err?.message ? err.message : friendlyMessage(err)
  } finally {
    sending.value = false
  }
}

async function onLogin() {
  if (busy.value) return
  authError.value = ''
  if (!loginForm.account.trim() || !loginForm.password) {
    authError.value = '账号和密码都要填'
    return
  }
  busy.value = true
  try {
    await login({ account: loginForm.account.trim(), password: loginForm.password })
    loginForm.password = ''
  } catch (err) {
    authError.value = friendlyMessage(err)
  } finally {
    busy.value = false
  }
}

async function onRegister() {
  if (busy.value) return
  authError.value = ''
  if (!registerForm.account.trim() || !registerForm.code.trim() || !registerForm.password) {
    authError.value = '账号、验证码和密码都要填'
    return
  }
  if (registerForm.password.length < 8) {
    authError.value = '密码要 8–72 位'
    return
  }
  busy.value = true
  try {
    await register({
      account: registerForm.account.trim(),
      password: registerForm.password,
      code: registerForm.code.trim(),
    })
    registerForm.password = ''
    registerForm.code = ''
    codeNotice.value = ''
    if (countdownTimer) {
      clearInterval(countdownTimer)
      countdownTimer = null
    }
    countdown.value = 0
  } catch (err) {
    authError.value = friendlyMessage(err)
  } finally {
    busy.value = false
  }
}

async function onLogout() {
  if (loggingOut.value) return
  loggingOut.value = true
  try {
    await logout()
    mode.value = 'login'
    loginForm.account = ''
    loginForm.password = ''
    authError.value = ''
    codeNotice.value = ''
  } finally {
    loggingOut.value = false
  }
}

function openRecord(record) {
  closeAccount()
  openItem(record.item_id)
  router.push('/')
}

function onRetryRecords() {
  loadRecords()
}

watch(accountOpen, (open) => {
  if (!open) {
    authError.value = ''
    return
  }
  authError.value = ''
  if (user.value) loadRecords()
})

watch(user, (next) => {
  if (next && accountOpen.value) {
    authError.value = ''
    // 等对话框切到已登录视图后再拉列表（视图里才有加载骨架）
    nextTick(() => loadRecords())
  }
})

// 登录失效（令牌过期 / 已在别处注销）：记录接口收到 401 → 清会话并回到登录表单
watch(recordsAuthExpired, (expired) => {
  if (!expired) return
  clearSession()
  mode.value = 'login'
  recordsAuthExpired.value = false
})

onBeforeUnmount(() => {
  if (countdownTimer) clearInterval(countdownTimer)
})
</script>

<template>
  <Dialog
    :open="accountOpen"
    title="账户与阅读记录"
    size="lg"
    class="acct-dialog"
    @close="closeAccount"
  >
    <!-- 启动时正在用本地令牌确认登录状态（本地很快，避免先闪一下登录表单） -->
    <div v-if="!ready && !user" class="acct-wait" role="status" aria-label="正在确认登录状态">
      <Skeleton variant="text" width="42%" height="14px" />
      <Skeleton variant="text" width="72%" height="12px" />
    </div>

    <!-- ── 未登录：登录 / 注册 ── -->
    <div v-else-if="!user" class="auth">
      <p class="auth-lead">登录后，读过的内容和阅读进度会保存到账号里，换一台设备也能接着读。</p>

      <div class="auth-switch" role="group" aria-label="登录或注册">
        <button
          type="button"
          class="auth-switch-btn"
          :class="{ on: mode === 'login' }"
          :aria-pressed="mode === 'login' ? 'true' : 'false'"
          @click="setMode('login')"
        >登录</button>
        <button
          type="button"
          class="auth-switch-btn"
          :class="{ on: mode === 'register' }"
          :aria-pressed="mode === 'register' ? 'true' : 'false'"
          @click="setMode('register')"
        >注册</button>
      </div>

      <form v-if="mode === 'login'" class="auth-form" novalidate @submit.prevent="onLogin">
        <Field label="账号" required>
          <template #default="{ id, describedBy, invalid }">
            <Input
              :id="id"
              v-model="loginForm.account"
              :aria-describedby="describedBy"
              :aria-invalid="invalid"
              autocomplete="username"
              placeholder="账号或邮箱"
            />
          </template>
        </Field>
        <Field label="密码" required>
          <template #default="{ id, describedBy, invalid }">
            <Input
              :id="id"
              v-model="loginForm.password"
              type="password"
              :aria-describedby="describedBy"
              :aria-invalid="invalid"
              autocomplete="current-password"
              placeholder="至少 8 位"
            />
          </template>
        </Field>
        <p v-if="authError" class="form-error" role="alert">{{ authError }}</p>
        <Button type="submit" variant="primary" :loading="busy" block>登录</Button>
      </form>

      <form v-else class="auth-form" novalidate @submit.prevent="onRegister">
        <Field label="账号" required hint="3–64 位字母、数字、下划线、短横线或中文；也可以填邮箱">
          <template #default="{ id, describedBy, invalid }">
            <Input
              :id="id"
              v-model="registerForm.account"
              :aria-describedby="describedBy"
              :aria-invalid="invalid"
              autocomplete="username"
              placeholder="例如 reader_01"
            />
          </template>
        </Field>
        <Field label="验证码" required>
          <template #default="{ id, describedBy, invalid }">
            <div class="code-row">
              <Input
                :id="id"
                v-model="registerForm.code"
                :aria-describedby="describedBy"
                :aria-invalid="invalid"
                inputmode="numeric"
                maxlength="6"
                autocomplete="one-time-code"
                placeholder="6 位数字"
              />
              <Button
                size="sm"
                :loading="sending"
                :disabled="countdown > 0"
                @click="onSendCode"
              >{{ countdown > 0 ? `${countdown} 秒后再试` : '获取验证码' }}</Button>
            </div>
          </template>
        </Field>
        <p v-if="codeNotice" class="code-notice" role="status">
          <Icon name="info" :size="14" />
          <span>{{ codeNotice }}</span>
        </p>
        <Field label="密码" required hint="8–72 位">
          <template #default="{ id, describedBy, invalid }">
            <Input
              :id="id"
              v-model="registerForm.password"
              type="password"
              :aria-describedby="describedBy"
              :aria-invalid="invalid"
              autocomplete="new-password"
              placeholder="至少 8 位"
            />
          </template>
        </Field>
        <p v-if="authError" class="form-error" role="alert">{{ authError }}</p>
        <Button type="submit" variant="primary" :loading="busy" block>注册并登录</Button>
      </form>
    </div>

    <!-- ── 已登录：账号信息 + 阅读记录 ── -->
    <div v-else class="me">
      <div class="me-head">
        <span class="me-avatar" aria-hidden="true"><Icon name="user" :size="18" /></span>
        <div class="me-info">
          <p class="me-account">{{ user.account }}</p>
          <p class="me-sub">已登录，阅读进度会同步到你的账号</p>
        </div>
        <Button size="sm" :loading="loggingOut" @click="onLogout">退出登录</Button>
      </div>

      <section class="records" aria-label="阅读记录">
        <header class="records-head">
          <h3 class="records-title">阅读记录</h3>
          <span class="records-count">
            {{ recordsLoading ? '正在加载…' : `共 ${recordsTotal} 条` }}
          </span>
        </header>

        <div v-if="recordsLoading" class="rr-skeleton" role="status" aria-label="正在加载阅读记录">
          <div v-for="i in 3" :key="i" class="rr-skel">
            <Skeleton variant="text" width="72%" height="14px" :index="i" />
            <Skeleton variant="text" width="46%" height="10px" :index="i" />
          </div>
        </div>

        <div v-else-if="recordsError && !records.length" class="records-error" role="alert">
          <p>{{ recordsError }}</p>
          <Button size="sm" variant="ghost" @click="onRetryRecords">重试</Button>
        </div>

        <EmptyState
          v-else-if="!records.length"
          compact
          icon="doc"
          title="还没有阅读记录"
          description="打开任意一条内容的「原文」读几段，这里就会留下记录。"
        />

        <template v-else>
          <ul class="rr-list">
            <ReadingRecordRow
              v-for="record in records"
              :key="record.item_id"
              :record="record"
              scheme="d"
              @open="openRecord"
            />
          </ul>

          <p v-if="recordsError" class="records-error-inline" role="alert">{{ recordsError }}</p>

          <div v-if="recordsHasMore" class="rr-foot">
            <Button size="sm" :loading="recordsMoreLoading" @click="loadMoreRecords">
              加载更多...
            </Button>
          </div>
          <p v-else class="rr-end">已经到最早的一条了</p>
        </template>
      </section>
    </div>
  </Dialog>
</template>

<style scoped>
.acct-dialog {
  width: min(720px, calc(100vw - 2 * var(--space-6)));
}

.acct-wait {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--space-4) 0;
}

/* ── 登录 / 注册 ── */
.auth {
  max-width: 400px;
  margin: 0 auto;
}

.auth-lead {
  margin: 0 0 var(--space-4);
  font-size: var(--fs-sm);
  line-height: var(--lh-body);
  color: var(--c-text-2);
  text-align: center;
}

.auth-switch {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--space-1);
  margin-bottom: var(--space-4);
  padding: var(--space-1);
  border-radius: var(--radius-sm);
  background: var(--c-bg-2);
}

.auth-switch-btn {
  min-height: 36px;
  border: 0;
  border-radius: calc(var(--radius-sm) - 2px);
  background: transparent;
  font-family: inherit;
  font-size: var(--fs-sm);
  font-weight: 500;
  color: var(--c-text-2);
  cursor: pointer;
  transition:
    background var(--dur-fast) var(--ease-out),
    color var(--dur-fast) var(--ease-out);
}

.auth-switch-btn.on {
  background: var(--c-bg-1);
  color: var(--c-text-1);
  font-weight: 600;
  box-shadow: var(--shadow-sm);
}

.auth-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.code-row {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}

.code-row :deep(.u-control) {
  flex: 1;
  min-width: 0;
}

.code-notice {
  display: flex;
  align-items: flex-start;
  gap: var(--space-1);
  margin: 0;
  padding: var(--space-2) var(--space-3);
  border-radius: var(--radius-sm);
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
  font-size: var(--fs-xs);
  line-height: var(--lh-body);
}

.code-notice .icon {
  margin-top: 2px;
}

.form-error {
  margin: 0;
  font-size: var(--fs-sm);
  line-height: var(--lh-body);
  color: var(--c-danger-ink);
}

/* ── 已登录 ── */
.me {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.me-head {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--c-border);
}

.me-avatar {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex: none;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: var(--c-primary-soft);
  color: var(--c-primary-ink);
}

.me-info {
  flex: 1;
  min-width: 0;
}

.me-account {
  margin: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-size: var(--fs-md);
  font-weight: 600;
  color: var(--c-text-1);
}

.me-sub {
  margin: 2px 0 0;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

.records-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-2);
  margin-bottom: var(--space-2);
}

.records-title {
  margin: 0;
  font-size: var(--fs-sm);
  font-weight: 600;
  color: var(--c-text-1);
}

.records-count {
  font-size: var(--fs-xs);
  color: var(--c-text-3);
  font-variant-numeric: tabular-nums;
}

.rr-list {
  margin: 0;
  padding: 0;
  list-style: none;
  border-top: 1px solid var(--c-border);
}

.rr-skeleton {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding-top: var(--space-2);
}

.rr-skel {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3) var(--space-2);
  border-bottom: 1px solid var(--c-border);
}

.records-error,
.records-error-inline {
  margin: 0;
  font-size: var(--fs-sm);
  color: var(--c-danger-ink);
}

.records-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2);
  padding: var(--space-3) 0;
}

.records-error p {
  margin: 0;
}

.records-error-inline {
  padding: var(--space-2) 0;
}

.rr-foot {
  display: flex;
  justify-content: center;
  padding: var(--space-3) 0 var(--space-1);
}

.rr-end {
  margin: 0;
  padding: var(--space-3) 0 var(--space-1);
  text-align: center;
  font-size: var(--fs-xs);
  color: var(--c-text-3);
}

@media (max-width: 899px) {
  .acct-dialog {
    width: calc(100vw - var(--space-3));
    max-height: calc(100dvh - var(--space-3));
  }

  .acct-dialog :deep(.u-dialog-body) {
    padding: var(--space-4) var(--space-3);
  }

  .auth-switch-btn {
    min-height: 44px;
  }
}

@media (prefers-reduced-motion: reduce) {
  .auth-switch-btn {
    transition: none;
  }
}
</style>
