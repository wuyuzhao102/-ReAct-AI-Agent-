<template>
  <div class="shell">
    <aside class="sidebar" aria-label="主导航">
      <div class="brand">
        <span class="brand-mark">课</span>
        <div class="brand-text">
          <strong>CourseMate</strong>
          <span>课程学习助手</span>
        </div>
      </div>

      <div class="nav-group-label">学习空间</div>
      <nav class="nav-list">
        <router-link
          v-for="item in navItems"
          :key="item.name"
          :to="{ name: item.name }"
          class="nav-item"
          active-class="is-active"
        >
          <el-icon class="nav-icon"><component :is="item.icon" /></el-icon>
          <span>{{ item.label }}</span>
        </router-link>
      </nav>

      <div class="sidebar-spacer" />

      <div class="nav-group-label">账号</div>
      <button class="nav-item nav-button" type="button" @click="openPasswordDialog">
        <el-icon class="nav-icon"><Key /></el-icon>
        <span>修改密码</span>
      </button>
      <button class="nav-item nav-button" type="button" @click="handleLogout">
        <el-icon class="nav-icon"><SwitchButton /></el-icon>
        <span>退出登录</span>
      </button>

      <div class="user-card">
        <span class="user-avatar">{{ userInitial }}</span>
        <div class="user-meta">
          <strong>{{ userStore.displayName }}</strong>
          <span>学生</span>
        </div>
      </div>
    </aside>

    <main class="content">
      <router-view v-slot="{ Component }">
        <transition name="fade-slide" mode="out-in">
          <component :is="Component" :key="$route.name" />
        </transition>
      </router-view>
    </main>

    <el-dialog v-model="passwordVisible" title="修改密码" width="440px" :close-on-click-modal="false">
      <el-form ref="passwordFormRef" :model="passwordForm" :rules="passwordRules" label-position="top">
        <el-form-item label="旧密码" prop="oldPassword">
          <el-input v-model="passwordForm.oldPassword" type="password" show-password placeholder="请输入当前密码" />
        </el-form-item>
        <el-form-item label="新密码" prop="newPassword">
          <el-input v-model="passwordForm.newPassword" type="password" show-password placeholder="6~32 位新密码" />
        </el-form-item>
        <el-form-item label="确认新密码" prop="confirmPassword">
          <el-input v-model="passwordForm.confirmPassword" type="password" show-password placeholder="再次输入新密码" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="passwordVisible = false">取消</el-button>
        <el-button type="primary" :loading="passwordSaving" @click="submitPassword">保存新密码</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../stores/user'
import { useChatStore } from '../stores/chat'
import { changePassword } from '../api/auth'
import { showError } from '../api/http'

const router = useRouter()
const userStore = useUserStore()
const chatStore = useChatStore()

const navItems = [
  { name: 'courseware', label: '课件管理', icon: 'Collection' },
  { name: 'chat', label: 'AI 对话', icon: 'ChatDotRound' },
  { name: 'archive', label: '学习档案', icon: 'FolderOpened' },
  { name: 'graph', label: '知识图谱', icon: 'Share' },
]

const userInitial = computed(() => userStore.initial)

onMounted(() => {
  if (userStore.token && !userStore.profileLoaded) {
    userStore.fetchProfile()
  }
})

function handleLogout() {
  chatStore.reset()
  userStore.logout()
  router.push({ name: 'login' })
}

const passwordVisible = ref(false)
const passwordSaving = ref(false)
const passwordFormRef = ref(null)
const passwordForm = reactive({
  oldPassword: '',
  newPassword: '',
  confirmPassword: '',
})

const passwordRules = {
  oldPassword: [{ required: true, message: '请输入当前密码', trigger: 'blur' }],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, max: 32, message: '新密码长度需为 6~32 位', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, message: '请再次输入新密码', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (value !== passwordForm.newPassword) {
          callback(new Error('两次输入的新密码不一致'))
        } else {
          callback()
        }
      },
      trigger: 'blur',
    },
  ],
}

function openPasswordDialog() {
  passwordForm.oldPassword = ''
  passwordForm.newPassword = ''
  passwordForm.confirmPassword = ''
  passwordVisible.value = true
}

async function submitPassword() {
  if (!passwordFormRef.value) return
  const valid = await passwordFormRef.value.validate().catch(() => false)
  if (!valid) return
  passwordSaving.value = true
  try {
    await changePassword({
      oldPassword: passwordForm.oldPassword,
      newPassword: passwordForm.newPassword,
    })
    ElMessage.success('密码已更新，请使用新密码重新登录')
    passwordVisible.value = false
    chatStore.reset()
    userStore.logout()
    router.push({ name: 'login' })
  } catch (error) {
    showError(error, '密码修改失败，请稍后重试')
  } finally {
    passwordSaving.value = false
  }
}
</script>

<style scoped>
.shell {
  display: flex;
  min-height: 100vh;
  height: 100vh;
  overflow: hidden;
}

.sidebar {
  width: var(--sidebar-w);
  flex: 0 0 var(--sidebar-w);
  display: flex;
  flex-direction: column;
  background: #fff;
  border-right: 1px solid var(--border);
  padding: 18px 14px 14px;
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 2px 8px 16px;
}

.brand-mark {
  width: 36px;
  height: 36px;
  border-radius: 10px;
  display: grid;
  place-items: center;
  background: linear-gradient(135deg, #2f6fed, #1f57c9);
  color: #fff;
  font-weight: 700;
  font-size: 17px;
  box-shadow: 0 6px 14px rgba(47, 111, 237, 0.22);
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}

.brand-text strong {
  font-size: 15px;
  letter-spacing: 0.2px;
}

.brand-text span {
  font-size: 11px;
  color: var(--text-muted);
}

.nav-group-label {
  padding: 12px 10px 6px;
  font-size: 11px;
  color: var(--text-muted);
  letter-spacing: 0.6px;
}

.nav-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: 10px;
  width: 100%;
  min-height: 40px;
  padding: 0 12px;
  border: none;
  border-radius: 9px;
  background: transparent;
  color: var(--text-sub);
  font-size: 13.5px;
  font-weight: 500;
  cursor: pointer;
  transition: background-color var(--transition), color var(--transition);
  text-align: left;
}

.nav-item:hover {
  background: #f4f7fd;
  color: var(--text-main);
}

.nav-item.is-active {
  background: var(--primary-light);
  color: var(--primary);
  font-weight: 600;
}

.nav-icon {
  font-size: 17px;
}

.nav-button {
  appearance: none;
}

.sidebar-spacer {
  flex: 1;
}

.user-card {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 10px;
  padding: 12px 10px 4px;
  border-top: 1px solid var(--border-soft);
}

.user-avatar {
  width: 34px;
  height: 34px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: var(--primary-light);
  color: var(--primary);
  font-weight: 700;
  font-size: 14px;
}

.user-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.3;
  min-width: 0;
}

.user-meta strong {
  font-size: 13px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.user-meta span {
  font-size: 11px;
  color: var(--text-muted);
}

.content {
  flex: 1;
  min-width: 0;
  min-height: 0;
  height: 100vh;
  overflow-y: auto;
  background: var(--bg);
}
</style>
