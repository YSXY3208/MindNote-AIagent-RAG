<template>
  <div class="note-list-page">
    <!-- ====== 左侧笔记本侧边栏（全页面最左侧） ====== -->
    <aside class="notebook-sidebar">
      <!-- 新建笔记本按钮 -->
      <div class="sidebar-new-note" @click="createNotebookQuick">
        + 新建笔记本
      </div>

      <div class="sidebar-header">
        <span class="sidebar-title">笔记本</span>
      </div>

      <!-- 全部笔记 -->
      <div
        class="sidebar-item"
        :class="{ active: currentNotebookId === 'all' }"
        @click="filterByNotebook('all')"
      >
        <span class="sidebar-item-name">全部笔记</span>
      </div>

      <div class="sidebar-divider"></div>

      <!-- 笔记本列表 -->
      <div class="sidebar-list">
        <div
          v-for="nb in notebooks"
          :key="nb.id"
          class="sidebar-item"
          :class="{ active: currentNotebookId === nb.id, pinned: nb.is_pinned, editing: editingInlineId === nb.id }"
          @click="editingInlineId !== nb.id && filterByNotebook(nb.id)"
        >
          <!-- 编辑模式 -->
          <template v-if="editingInlineId === nb.id">
            <input
              v-model="editNotebookName"
              class="nb-input nb-input--inline"
              placeholder="笔记本名称..."
              maxlength="30"
              @keyup.enter="doEditNotebook"
              @click.stop
            />
            <div class="inline-btns" @click.stop>
              <span class="inline-btn inline-btn--ok" @click="doEditNotebook">确定</span>
              <span class="inline-btn inline-btn--cancel" @click="editingInlineId = null">取消</span>
            </div>
          </template>
          <!-- 普通模式 -->
          <template v-else>
            <span class="sidebar-item-name">
              {{ nb.name }}
              <span class="sidebar-item-count">{{ nb.note_count }}</span>
              <span v-if="nb.is_pinned" class="sidebar-pin-mark">置顶</span>
            </span>
            <span class="sidebar-item-actions" @click.stop>
              <span class="sidebar-action" @click="toggleNotebookPin(nb)">
                {{ nb.is_pinned ? '取消置顶' : '置顶' }}
              </span>
              <span class="sidebar-action" @click="editNotebook(nb)">编辑</span>
              <span class="sidebar-action sidebar-action--danger" @click="deleteNotebook(nb)">删除</span>
            </span>
          </template>
        </div>
      </div>

      <!-- 新建笔记本弹窗 -->
      <van-popup v-model:show="showCreatePopup" position="center" round :style="{ width: '80%', maxWidth: '320px' }">
        <div class="create-popup-body">
          <div class="create-popup-title">新建笔记本</div>
          <input
            ref="createInputRef"
            v-model="newNotebookName"
            class="nb-input"
            placeholder="输入笔记本名称..."
            maxlength="30"
            @keyup.enter="doCreateNotebook"
          />
          <div class="inline-btns">
            <span class="inline-btn inline-btn--cancel" @click="showCreatePopup = false">取消</span>
            <span class="inline-btn inline-btn--ok" @click="doCreateNotebook">确定</span>
          </div>
        </div>
      </van-popup>
    </aside>

    <!-- ====== 右侧主内容区 ====== -->
    <div class="main-area">
      <!-- 顶部标题栏 -->
      <div class="main-header">
        <span class="main-title">我的笔记</span>
        <span class="main-new-note" @click="createNote">+ 新建笔记</span>
      </div>

      <!-- 搜索栏 -->
      <div class="search-bar">
        <van-search v-model="searchQuery" placeholder="搜索笔记..." shape="round" @search="handleSearch" />
      </div>

      <!-- 分类筛选栏 -->
      <div class="category-tabs">
        <span
          v-for="c in categories"
          :key="c.key"
          class="category-item"
          :class="{ active: currentCategory === c.key }"
          @click="filterByCategory(c.key)"
        >
          {{ c.label }}
        </span>
      </div>

      <!-- 笔记列表 -->
      <div class="note-list-scroll">
        <van-pull-refresh v-model="refreshing" @refresh="onRefresh">
          <van-list
            v-model:loading="loading"
            :finished="finished"
            finished-text="没有更多了"
            @load="onLoad"
          >
            <div
              v-for="note in notes"
              :key="note.id"
              class="note-card card-shadow"
              :class="{ 'note-pinned': note.is_pinned }"
              @click="goToEditor(note.id)"
            >
              <div class="note-card-header">
                <h3 class="note-title">
                  <span v-if="note.is_pinned" class="pin-badge">置顶</span>
                  {{ note.title }}
                </h3>
                <span class="note-pin-btn" @click.stop="togglePin(note)">
                  {{ note.is_pinned ? '取消置顶' : '置顶' }}
                </span>
              </div>
              <p class="note-preview">{{ getPreview(note.content) }}</p>
              <div class="note-meta">
                <div class="note-tags">
                  <span v-if="note.category" class="note-category">{{ categoryMap[note.category] || note.category }}</span>
                  <TagBadge
                    v-for="tag in (note.tags || [])"
                    :key="tag"
                    :tag="tag"
                    :color="getCategoryColor(note.category)"
                  />
                </div>
                <span class="note-date">{{ formatDate(note.updated_at) }}</span>
              </div>
            </div>
          </van-list>
        </van-pull-refresh>

        <van-empty v-if="!loading && notes.length === 0" description="还没有笔记，点击左侧新建" />
      </div>

      <!-- 底部导航 -->
      <TabBar />
    </div>
  </div>
</template>

<script setup>
/**
 * NoteList 笔记列表页 —— 左侧笔记本侧边栏 + 右侧笔记列表。
 * 突破 App.vue 的 750px 限制，使用全屏宽度布局。
 */
import { ref, onMounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { showToast, showConfirmDialog } from 'vant'
import { apiConfig } from '../config/api'
import { useUserStore } from '../store/user'
import { getHeaders } from '../utils/request'
import TagBadge from '../components/TagBadge.vue'
import TabBar from '../components/TabBar.vue'

const router = useRouter()
const userStore = useUserStore()

/** 笔记数据 */
const notes = ref([])
const loading = ref(false)
const finished = ref(false)
const refreshing = ref(false)
const searchQuery = ref('')
const currentCategory = ref('all')
const currentNotebookId = ref('all')
const page = ref(1)
const pageSize = 20

/** 笔记本数据 */
const notebooks = ref([])
const newNotebookName = ref('')
const showCreatePopup = ref(false)
const createInputRef = ref(null)
const editNotebookName = ref('')
const editingInlineId = ref(null) // 正在编辑的笔记本ID（内联模式）

/** 分类选项 */
const categories = [
  { key: 'all', label: '全部' },
  { key: 'work', label: '工作' },
  { key: 'study', label: '学习' },
  { key: 'life', label: '生活' },
  { key: 'project', label: '项目' },
]

const categoryMap = { work: '工作', study: '学习', life: '生活', project: '项目' }

function getCategoryColor(category) {
  const map = { work: 'work', study: 'study', life: 'life', project: 'project' }
  return map[category] || 'default'
}

function getPreview(content) {
  if (!content) return ''
  const text = content.replace(/[#*`~>\[\]()!|-]/g, '').replace(/\s+/g, ' ').trim()
  return text.length > 100 ? text.slice(0, 100) + '...' : text
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const d = new Date(dateStr)
  const now = new Date()
  const diff = now - d
  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return `${Math.floor(diff / 60000)} 分钟前`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)} 小时前`
  return `${d.getMonth() + 1}月${d.getDate()}日`
}

// ============================================================
//  笔记列表
// ============================================================

async function fetchNotes(isRefresh = false) {
  // 如果已经 finished 且不是刷新，不再请求
  if (finished.value && !isRefresh) return
  loading.value = true

  if (isRefresh) {
    page.value = 1
    finished.value = false
  }

  const params = new URLSearchParams({ page: page.value, page_size: pageSize })
  if (currentCategory.value !== 'all') {
    params.append('category', currentCategory.value)
  }
  if (currentNotebookId.value !== 'all') {
    params.append('notebook_id', currentNotebookId.value)
  }

  try {
    const url = `${apiConfig.endpoints.noteList}?${params.toString()}`
    const res = await fetch(url, { headers: getHeaders() })
    const json = await res.json()
    if (json.code === 200) {
      const newNotes = json.data.notes || []
      if (isRefresh) {
        notes.value = newNotes
      } else {
        notes.value = [...notes.value, ...newNotes]
      }
      if (newNotes.length < pageSize) {
        finished.value = true
      }
      page.value++
    } else if (res.status === 401) {
      // 未登录，跳转登录页
      router.push('/login')
      return
    } else {
      // 请求失败，终止加载避免无限循环
      finished.value = true
    }
  } catch (e) {
    // 网络错误，终止加载避免无限循环
    finished.value = true
  } finally {
    loading.value = false
  }
}

async function handleSearch() {
  if (!searchQuery.value.trim()) return
  try {
    const url = `${apiConfig.endpoints.noteSearch}?q=${encodeURIComponent(searchQuery.value)}`
    const res = await fetch(url, { headers: getHeaders() })
    if (res.status === 401) {
      router.push('/login')
      return
    }
    const json = await res.json()
    if (json.code === 200) {
      notes.value = json.data.notes || []
      finished.value = true
    }
  } catch (e) {
    finished.value = true
  }
}

function filterByCategory(key) {
  currentCategory.value = key
  notes.value = []
  page.value = 1
  finished.value = false
  searchQuery.value = ''
  fetchNotes(true)
}

function filterByNotebook(nbId) {
  currentNotebookId.value = nbId
  notes.value = []
  page.value = 1
  finished.value = false
  searchQuery.value = ''
  fetchNotes(true)
}

function onLoad() {
  if (searchQuery.value.trim()) return
  fetchNotes(false)
}

async function onRefresh() {
  await fetchNotes(true)
  refreshing.value = false
}

// ============================================================
//  笔记置顶
// ============================================================

async function togglePin(note) {
  try {
    const res = await fetch(apiConfig.endpoints.noteUpdate(note.id), {
      method: 'PUT',
      headers: getHeaders(),
      body: JSON.stringify({ is_pinned: !note.is_pinned }),
    })
    const json = await res.json()
    if (json.code === 200) {
      note.is_pinned = !note.is_pinned
      showToast(note.is_pinned ? '已置顶' : '已取消置顶')
      fetchNotes(true)
    }
  } catch (e) {
    showToast('操作失败')
  }
}

// ============================================================
//  笔记本管理
// ============================================================

async function fetchNotebooks() {
  try {
    const res = await fetch(apiConfig.endpoints.notebookList, { headers: getHeaders() })
    if (res.status === 401) {
      router.push('/login')
      return
    }
    const json = await res.json()
    if (json.code === 200) {
      notebooks.value = json.data.notebooks || []
    }
  } catch (e) {
    // ignore
  }
}

function createNotebookQuick() {
  newNotebookName.value = ''
  showCreatePopup.value = true
  nextTick(() => {
    createInputRef.value?.focus()
  })
}

async function doCreateNotebook() {
  const name = newNotebookName.value.trim()
  if (!name) {
    showToast('请输入笔记本名称')
    return
  }
  try {
    const res = await fetch(apiConfig.endpoints.notebookCreate, {
      method: 'POST',
      headers: getHeaders(),
      body: JSON.stringify({ name }),
    })
    const json = await res.json()
    if (json.code === 200) {
      newNotebookName.value = ''
      showCreatePopup.value = false
      showToast('创建成功')
      fetchNotebooks()
    } else {
      showToast(json.message || '创建失败')
    }
  } catch (e) {
    showToast('创建失败')
  }
}

async function toggleNotebookPin(nb) {
  try {
    const res = await fetch(apiConfig.endpoints.notebookUpdate(nb.id), {
      method: 'PUT',
      headers: getHeaders(),
      body: JSON.stringify({ is_pinned: !nb.is_pinned }),
    })
    const json = await res.json()
    if (json.code === 200) {
      showToast(nb.is_pinned ? '已取消置顶' : '已置顶')
      fetchNotebooks()
    }
  } catch (e) {
    showToast('操作失败')
  }
}

function editNotebook(nb) {
  editingInlineId.value = nb.id
  editNotebookName.value = nb.name
}

async function doEditNotebook() {
  if (!editingInlineId.value || !editNotebookName.value.trim()) {
    showToast('请输入笔记本名称')
    return
  }
  try {
    const res = await fetch(apiConfig.endpoints.notebookUpdate(editingInlineId.value), {
      method: 'PUT',
      headers: getHeaders(),
      body: JSON.stringify({ name: editNotebookName.value }),
    })
    const json = await res.json()
    if (json.code === 200) {
      editingInlineId.value = null
      showToast('更新成功')
      fetchNotebooks()
    } else {
      showToast(json.message || '更新失败')
    }
  } catch (e) {
    showToast('更新失败')
  }
}

async function deleteNotebook(nb) {
  try {
    await showConfirmDialog({
      title: '确认删除',
      message: `删除笔记本「${nb.name}」？其中的笔记不会被删除。`,
    })
    const res = await fetch(apiConfig.endpoints.notebookDelete(nb.id), {
      method: 'DELETE',
      headers: getHeaders(),
    })
    const json = await res.json()
    if (json.code === 200) {
      showToast('删除成功')
      fetchNotebooks()
      if (currentNotebookId.value === nb.id) {
        filterByNotebook('all')
      }
    }
  } catch (e) {
    // 用户取消
  }
}

// ============================================================
//  导航
// ============================================================

function createNote() {
  localStorage.removeItem('note_draft')
  router.push('/notes/new')
}

function goToEditor(id) {
  router.push(`/notes/${id}`)
}

onMounted(() => {
  fetchNotes(true)
  fetchNotebooks()
})
</script>

<style scoped>
/* ====== 突破 App.vue 的 750px 限制，使用全屏宽度 ====== */
.note-list-page {
  display: flex;
  width: 100vw;
  height: 100vh;
  position: fixed;
  top: 0;
  left: 0;
  background: var(--van-background, #f7f8fa);
  overflow: hidden;
}

/* ====== 左侧笔记本侧边栏 ====== */
.notebook-sidebar {
  width: 220px;
  flex-shrink: 0;
  background: #fff;
  border-right: 1px solid #ebedf0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

/* 新建笔记按钮 */
.sidebar-new-note {
  padding: 12px 16px;
  margin: 12px;
  border-radius: 8px;
  background: var(--van-primary-color, #D4914A);
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  text-align: center;
  cursor: pointer;
  flex-shrink: 0;
  transition: opacity 0.15s;
}
.sidebar-new-note:hover {
  opacity: 0.9;
}

.sidebar-header {
  padding: 4px 16px 8px;
  flex-shrink: 0;
}
.sidebar-title {
  font-size: 13px;
  font-weight: 700;
  color: #999;
  letter-spacing: 1px;
}
.sidebar-item {
  padding: 8px 16px;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  gap: 4px;
  border-left: 3px solid transparent;
  transition: background 0.15s;
}
.sidebar-item:hover {
  background: #f5f5f5;
}
.sidebar-item.active {
  background: #faf5f0;
  border-left-color: var(--van-primary-color, #D4914A);
}
.sidebar-item.pinned {
  border-left-color: #ffd700;
}
.sidebar-item.pinned.active {
  border-left-color: var(--van-primary-color, #D4914A);
}
.sidebar-item-name {
  font-size: 14px;
  color: #333;
  display: flex;
  align-items: center;
  gap: 6px;
}
.sidebar-item.active .sidebar-item-name {
  font-weight: 600;
  color: var(--van-primary-color, #D4914A);
}
.sidebar-item-count {
  font-size: 11px;
  color: #bbb;
  background: #f0f0f0;
  padding: 1px 6px;
  border-radius: 8px;
}
.sidebar-pin-mark {
  font-size: 10px;
  color: #fff;
  background: #ffd700;
  padding: 1px 5px;
  border-radius: 3px;
}
.sidebar-item-actions {
  display: flex;
  gap: 8px;
  opacity: 0;
  transition: opacity 0.15s;
}
.sidebar-item:hover .sidebar-item-actions {
  opacity: 1;
}
.sidebar-action {
  font-size: 11px;
  color: #999;
  cursor: pointer;
}
.sidebar-action:hover {
  color: var(--van-primary-color, #D4914A);
}
.sidebar-action--danger:hover {
  color: #ee0a24;
}
.sidebar-divider {
  height: 1px;
  background: #ebedf0;
  margin: 4px 12px;
}
.sidebar-list {
  flex: 1;
  overflow-y: auto;
}
.sidebar-create {
  display: flex;
  gap: 6px;
  padding: 12px 16px;
  border-top: 1px solid #ebedf0;
  flex-shrink: 0;
}
.nb-input {
  flex: 1;
  border: 1px solid #ddd;
  border-radius: 6px;
  padding: 6px 10px;
  font-size: 13px;
  outline: none;
}
.nb-input:focus {
  border-color: var(--van-primary-color, #D4914A);
}
/* 新建笔记本弹窗 */
.create-popup-body {
  padding: 20px;
}
.create-popup-title {
  font-size: 16px;
  font-weight: 600;
  color: #333;
  margin-bottom: 16px;
  text-align: center;
}
.inline-btns {
  display: flex;
  gap: 8px;
  justify-content: flex-end;
  margin-top: 12px;
}
.inline-btn {
  font-size: 12px;
  padding: 3px 12px;
  border-radius: 4px;
  cursor: pointer;
}
.inline-btn--ok {
  background: var(--van-primary-color, #D4914A);
  color: #fff;
}
.inline-btn--cancel {
  background: #eee;
  color: #666;
}
.sidebar-item.editing {
  background: #fff8f0;
}

/* ====== 右侧主内容区 ====== */
.main-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  min-width: 0;
}
.main-header {
  padding: 12px 20px;
  flex-shrink: 0;
  border-bottom: 1px solid #ebedf0;
  background: #fff;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.main-title {
  font-size: 18px;
  font-weight: 700;
  color: #333;
}
.main-new-note {
  font-size: 13px;
  font-weight: 600;
  color: #fff;
  background: var(--van-primary-color, #D4914A);
  padding: 6px 14px;
  border-radius: 6px;
  cursor: pointer;
  transition: opacity 0.15s;
}
.main-new-note:hover {
  opacity: 0.9;
}
.search-bar {
  padding: 8px 16px 0;
  flex-shrink: 0;
}

/* 分类筛选栏 */
.category-tabs {
  display: flex;
  gap: 8px;
  padding: 8px 16px 12px;
  overflow-x: auto;
  flex-shrink: 0;
}
.category-item {
  padding: 4px 14px;
  border-radius: 16px;
  background: #fff;
  font-size: 13px;
  color: #666;
  white-space: nowrap;
  flex-shrink: 0;
  cursor: pointer;
}
.category-item.active {
  background: var(--van-primary-color, #D4914A);
  color: #fff;
}

/* 笔记列表滚动区 */
.note-list-scroll {
  flex: 1;
  overflow-y: auto;
  /* 为底部 TabBar (50px) 留出空间 + 额外间距 */
  padding-bottom: 70px;
}

/* 笔记卡片 */
.note-card {
  margin: 0 16px 12px;
  padding: 16px;
  background: #fff;
  border-radius: 10px;
  cursor: pointer;
}
.note-card.note-pinned {
  border-left: 3px solid #ffd700;
}
.note-card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 8px;
}
.note-title {
  margin: 0;
  font-size: 17px;
  font-weight: 600;
  color: #333;
  flex: 1;
  display: flex;
  align-items: center;
  gap: 6px;
}
.pin-badge {
  font-size: 11px;
  color: #fff;
  background: #ffd700;
  padding: 1px 6px;
  border-radius: 3px;
  font-weight: normal;
}
.note-pin-btn {
  font-size: 12px;
  color: var(--van-primary-color, #D4914A);
  white-space: nowrap;
  flex-shrink: 0;
  cursor: pointer;
  padding: 2px 8px;
  border-radius: 4px;
  background: #faf5f0;
}
.note-preview {
  margin: 0 0 12px;
  font-size: 14px;
  color: #999;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.note-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.note-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  align-items: center;
}
.note-category {
  font-size: 12px;
  color: #999;
  padding: 2px 8px;
  background: #f0f0f0;
  border-radius: 4px;
}
.note-date {
  font-size: 12px;
  color: #bbb;
  flex-shrink: 0;
}

</style>