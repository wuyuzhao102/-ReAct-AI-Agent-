<template>
  <div class="login-page">
    <div class="login-card">
      <section class="brand-pane">
        <div class="brand-top">
          <span class="brand-mark">课</span>
          <span class="brand-name">CourseMate</span>
        </div>

        <div class="brand-copy">
          <h1>让 AI 只讲<br /><span>你课件里的知识</span></h1>
          <p>
            上传你的课程讲义，AI 先检索课件原文、再回答问题。<br />
            每条结论都可溯源，不再编造课本上没有的内容。
          </p>
        </div>

        <ul class="brand-points">
          <li>
            <span class="point-icon"><el-icon><Document /></el-icon></span>
            <span>基于课件原文作答，降低知识幻觉</span>
          </li>
          <li>
            <span class="point-icon"><el-icon><MagicStick /></el-icon></span>
            <span>ReAct 循环自动拆解复习任务</span>
          </li>
          <li>
            <span class="point-icon"><el-icon><FolderOpened /></el-icon></span>
            <span>笔记错题自动归档，考前统一回看</span>
          </li>
        </ul>
      </section>

      <section class="form-pane">
        <div class="form-tabs" role="tablist" aria-label="登录或注册">
          <button
            v-for="tab in tabs"
            :key="tab.value"
            class="form-tab"
            :class="{ active: mode === tab.value }"
            type="button"
            role="tab"
            :aria-selected="mode === tab.value"
            @click="switchMode(tab.value)"
          >
            {{ tab.label }}
          </button>
        </div>

        <el-form
          ref="formRef"
          class="login-form"
          :model="form"
          :rules="rules"
          label-position="top"
          :validate-on-rule-change="false"
          @submit.prevent="handleSubmit"
        >
          <el-form-item :label="mode === 'login' ? '用户名' : '用户名'" prop="username">
            <el-input
              v-model.trim="form.username"
              size="large"
              maxlength="32"
              placeholder="请输入用户名（4~32 位）"
              autocomplete="username"
              :prefix-icon="User"
            />
          </el-form-item>

          <el-form-item v-if="mode === 'register'" label="展示昵称（选填）" prop="displayName">
            <el-input
              v-model.trim="form.displayName"
              size="large"
              maxlength="32"
              placeholder="同学，你希望怎么被称呼？"
              autocomplete="nickname"
            />
          </el-form-item>

          <el-form-item label="密码" prop="password">
            <el-input
              v-model="form.password"
              size="large"
              type="password"
              show-password
              maxlength="32"
              :placeholder="mode === 'login' ? '请输入密码' : '设置 6~32 位密码'"
              :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
              :prefix-icon="Lock"
            />
          </el-form-item>

          <el-form-item v-if="mode === 'register'" label="确认密码" prop="confirmPassword">
            <el-input
              v-model="form.confirmPassword"
              size="large"
              type="password"
              show-password
              maxlength="32"
              placeholder="请再次输入密码"
              autocomplete="new-password"
              :prefix-icon="Lock"
            />
          </el-form-item>

          <div v-if="errorMessage" class="form-error" role="alert">
            <el-icon><WarningFilled /></el-icon>
            <span>{{ errorMessage }}</span>
          </div>

          <el-button
            class="submit-btn"
            type="primary"
            size="large"
            native-type="submit"
            :loading="submitting"
          >
            {{ mode === 'login' ? '登 录' : '注 册' }}
          </el-button>
        </el-form>

        <p class="form-footnote">
          {{ mode === 'login' ? '还没有账号？点击上方「注册」创建' : '已有账号？点击上方「登录」直接登录' }}
        </p>
        <p class="form-copyright">CourseMate · 软件工程课程设计 · 第 10 组</p>
      </section>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Lock, User } from '@element-plus/icons-vue'
import { useUserStore } from '../stores/user'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()

const tabs = [
  { label: '登录', value: 'login' },
  { label: '注册', value: 'register' },
]

const mode = ref('login')
const submitting = ref(false)
const errorMessage = ref('')
const formRef = ref(null)

const form = reactive({
  username: '',
  password: '',
  displayName: '',
  confirmPassword: '',
})

const validateUsername = (_rule, value, callback) => {
  if (!value) return callback(new Error('请输入用户名'))
  if (value.length < 4 || value.length > 32) {
    return callback(new Error('用户名长度需为 4~32 位'))
  }
  callback()
}

const validatePassword = (_rule, value, callback) => {
  if (!value) return callback(new Error('请输入密码'))
  if (value.length < 6 || value.length > 32) {
    return callback(new Error('密码长度需为 6~32 位'))
  }
  callback()
}

const validateConfirm = (_rule, value, callback) => {
  if (!value) return callback(new Error('请再次输入密码'))
  if (value !== form.password) return callback(new Error('两次输入的密码不一致'))
  callback()
}

const rules = {
  username: [{ validator: validateUsername, trigger: 'blur' }],
  password: [{ validator: validatePassword, trigger: 'blur' }],
  confirmPassword: [{ validator: validateConfirm, trigger: 'blur' }],
  displayName: [{ max: 32, message: '昵称最多 32 个字符', trigger: 'blur' }],
}

function switchMode(next) {
  if (mode.value === next) return
  mode.value = next
  errorMessage.value = ''
  form.confirmPassword = ''
  formRef.value?.clearValidate()
}

async function handleSubmit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  errorMessage.value = ''
  submitting.value = true
  try {
    if (mode.value === 'login') {
      await userStore.login({ username: form.username, password: form.password })
      ElMessage.success('登录成功，开始复习吧')
      const redirect = typeof route.query.redirect === 'string' && route.query.redirect.startsWith('/')
        ? route.query.redirect
        : '/courseware'
      router.push(redirect)
    } else {
      await userStore.register({
        username: form.username,
        password: form.password,
        displayName: form.displayName || form.username,
      })
      ElMessage.success('注册成功，请使用新账号登录')
      mode.value = 'login'
      form.password = ''
      form.confirmPassword = ''
      formRef.value?.clearValidate()
    }
  } catch (error) {
    errorMessage.value = error?.message || (mode.value === 'login' ? '登录失败，请稍后重试' : '注册失败，请稍后重试')
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.login-page {
  min-height: 100vh;
  display: grid;
  place-items: center;
  padding: 32px 20px;
  background:
    radial-gradient(900px 520px at 10% 8%, #e8f0ff 0%, rgba(232, 240, 255, 0) 62%),
    radial-gradient(760px 460px at 92% 92%, #e9f7f0 0%, rgba(233, 247, 240, 0) 62%),
    #f3f6fc;
}

.login-card {
  width: min(1080px, 100%);
  min-height: 620px;
  display: grid;
  grid-template-columns: 0.95fr 1.05fr;
  background: #fff;
  border-radius: 18px;
  overflow: hidden;
  box-shadow: 0 24px 70px rgba(31, 57, 110, 0.14);
}

.brand-pane {
  position: relative;
  display: flex;
  flex-direction: column;
  padding: 44px 42px 40px;
  color: #fff;
  background:
    radial-gradient(520px 320px at 100% 0%, rgba(255, 255, 255, 0.16), rgba(255, 255, 255, 0) 70%),
    linear-gradient(158deg, #2f6fed 0%, #2358cf 46%, #1b3f9c 100%);
}

.brand-pane::after {
  content: '';
  position: absolute;
  right: -80px;
  bottom: -110px;
  width: 300px;
  height: 300px;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, 0.14);
  pointer-events: none;
}

.brand-top {
  display: flex;
  align-items: center;
  gap: 10px;
}

.brand-mark {
  width: 36px;
  height: 36px;
  display: grid;
  place-items: center;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.2);
  font-weight: 700;
  font-size: 17px;
}

.brand-name {
  font-size: 17px;
  font-weight: 700;
  letter-spacing: 0.3px;
}

.brand-copy {
  margin-top: 70px;
}

.brand-copy h1 {
  margin: 0;
  font-size: 34px;
  line-height: 1.35;
  font-weight: 700;
  letter-spacing: 0.5px;
}

.brand-copy h1 span {
  color: #ffd166;
}

.brand-copy p {
  margin: 20px 0 0;
  font-size: 13.5px;
  line-height: 1.9;
  color: rgba(255, 255, 255, 0.82);
}

.brand-points {
  list-style: none;
  margin: auto 0 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.brand-points li {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 13px;
  color: rgba(255, 255, 255, 0.92);
}

.point-icon {
  width: 30px;
  height: 30px;
  flex: 0 0 30px;
  display: grid;
  place-items: center;
  border-radius: 8px;
  background: rgba(255, 255, 255, 0.16);
  font-size: 15px;
}

.form-pane {
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 46px 56px 36px;
}

.form-tabs {
  display: flex;
  gap: 24px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 26px;
}

.form-tab {
  position: relative;
  padding: 0 2px 12px;
  border: none;
  background: transparent;
  color: var(--text-sub);
  font-size: 15px;
  font-weight: 600;
  cursor: pointer;
}

.form-tab.active {
  color: var(--primary);
}

.form-tab.active::after {
  content: '';
  position: absolute;
  left: 0;
  right: 0;
  bottom: -1px;
  height: 2px;
  border-radius: 2px;
  background: var(--primary);
}

.login-form :deep(.el-form-item) {
  margin-bottom: 20px;
}

.login-form :deep(.el-form-item__label) {
  padding-bottom: 6px;
  font-size: 13px;
  font-weight: 600;
  color: var(--text-main);
}

.login-form :deep(.el-input__wrapper) {
  min-height: 44px;
  border-radius: 8px;
}

.form-error {
  display: flex;
  align-items: center;
  gap: 6px;
  margin: -4px 0 14px;
  padding: 8px 10px;
  border-radius: 8px;
  background: var(--danger-light);
  color: #b91c1c;
  font-size: 12.5px;
}

.submit-btn {
  width: 100%;
  min-height: 44px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 600;
  letter-spacing: 2px;
}

.form-footnote {
  margin: 18px 0 0;
  text-align: center;
  font-size: 12.5px;
  color: var(--text-sub);
}

.form-copyright {
  margin: 28px 0 0;
  text-align: center;
  font-size: 11.5px;
  color: var(--text-muted);
}

@media (max-width: 960px) {
  .login-card {
    grid-template-columns: 1fr;
  }

  .brand-pane {
    padding: 30px 28px;
  }

  .brand-copy {
    margin-top: 28px;
  }

  .brand-points {
    margin-top: 24px;
  }

  .form-pane {
    padding: 32px 28px;
  }
}
</style>
