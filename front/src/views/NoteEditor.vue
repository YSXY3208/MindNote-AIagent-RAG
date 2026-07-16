<template>
  <div class="note-editor-layout">
    <!-- ====== 左侧 编辑器主区域 ====== -->
    <div class="editor-main" :class="{ 'editor-main--full': !sidebarVisible && !isNew }">
      <!-- 顶部操作栏 -->
      <div class="editor-toolbar">
        <span class="toolbar-back" @click="goBack">← 返回</span>
        <span class="toolbar-title-label">{{ isNew ? '新建笔记' : '编辑笔记' }}</span>
        <div class="toolbar-actions">
          <span class="toolbar-btn toolbar-btn--notebook" @click="showNotebookPicker = true">
            {{ currentNotebookName || '选笔记本' }}
          </span>
          <span class="toolbar-btn" @click="handleSave">{{ saving ? '保存中...' : '保存' }}</span>
          <span v-if="!isNew" class="toolbar-btn toolbar-btn--delete" @click="handleDelete">删除</span>
          <span v-if="!isNew" class="toolbar-btn toolbar-btn--download" @click="handleDownload">下载</span>
          <span class="toolbar-btn toolbar-btn--image" @click="triggerImageUpload">图片</span>
        </div>
      </div>

      <!-- 笔记标题栏 -->
      <div class="title-bar">
        <input
          v-model="title"
          class="title-input"
          placeholder="输入笔记标题..."
          maxlength="200"
        />
        <div v-if="tags.length > 0 || category" class="title-meta">
          <span v-if="category" class="title-category">{{ categoryMap[category] || category }}</span>
          <TagBadge v-for="t in tags" :key="t" :tag="t" :color="getCategoryColor(category)" />
        </div>
      </div>

      <!-- 编辑器（自带工具栏） -->
      <div class="editor-body">
        <TiptapEditor ref="editorRef" v-model="htmlContent" />
      </div>
    </div>

    <!-- ====== 右侧 关联笔记侧边栏 ====== -->
    <div class="sidebar-zone" v-if="!isNew">
      <!-- 折叠态 -->
      <div v-if="!sidebarVisible" class="sidebar-collapsed" @click="toggleSidebar">
        <div class="sidebar-toggle-btn">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <polyline points="15 18 9 12 15 6" />
          </svg>
        </div>
        <div class="sidebar-toggle-hint">相关</div>
      </div>

      <!-- 展开态 -->
      <div v-else class="related-sidebar">
        <template v-if="expandedNote">
          <div class="related-header">
            <span class="sidebar-back-btn" @click="expandedNote = null">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="15 18 9 12 15 6"/></svg>
              返回列表
            </span>
            <span class="sidebar-close-btn" @click="toggleSidebar">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="9 18 15 12 9 6"/></svg>
            </span>
          </div>
          <div class="related-detail" v-if="detailLoading">
            <van-loading size="20" />
          </div>
          <div v-else class="related-detail">
            <h3 class="detail-title">{{ expandedNote.title }}</h3>
            <div v-if="expandedNote.category || (expandedNote.tags && expandedNote.tags.length > 0)" class="detail-tags">
              <span v-if="expandedNote.category" class="title-category">{{ categoryMap[expandedNote.category] || expandedNote.category }}</span>
              <TagBadge v-for="t in expandedNote.tags || []" :key="t" :tag="t" />
            </div>
            <div class="detail-body markdown-body" v-html="renderedExpandedContent"></div>
          </div>
        </template>

        <template v-else>
          <div class="related-header">
            <span>相关笔记</span>
            <span class="sidebar-close-btn" @click="toggleSidebar">
              <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="9 18 15 12 9 6"/></svg>
            </span>
          </div>

          <div v-if="loadingRelated" class="related-loading">
            <van-loading size="20" />
          </div>
          <div v-else-if="relatedItems.length === 0" class="related-empty">
            暂无相关笔记
          </div>
          <div v-else class="related-list">
            <div
              v-for="item in relatedItems"
              :key="item.id"
              class="related-card card-shadow"
              @click="expandRelatedNote(item)"
            >
              <div class="related-card-header">
                <span class="related-source" :class="item.source === 'note' ? 'src-note' : 'src-kb'">
                  {{ item.source === 'note' ? '笔记' : '知识库' }}
                </span>
                <span class="related-similarity">{{ (item.similarity * 100).toFixed(0) }}%</span>
              </div>
              <h4 class="related-card-title ellipsis">{{ item.title }}</h4>
              <p class="related-card-preview">{{ item.content_preview }}</p>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- 隐藏的图片上传 input -->
    <input
      ref="imageInputRef"
      type="file"
      accept="image/png,image/jpeg,image/gif,image/webp"
      style="display:none"
      @change="handleImageFileSelected"
    />

    <!-- 笔记本选择弹窗 -->
    <van-popup v-model:show="showNotebookPicker" position="bottom" round>
      <div class="notebook-picker">
        <div class="picker-title">选择笔记本</div>
        <div class="picker-option" :class="{ active: !notebookId }" @click="selectNotebook(null)">
          <span class="picker-name">未分类</span>
        </div>
        <div
          v-for="nb in notebooks"
          :key="nb.id"
          class="picker-option"
          :class="{ active: notebookId === nb.id }"
          @click="selectNotebook(nb.id)"
        >
          <span class="picker-name">{{ nb.name }}</span>
          <span v-if="nb.is_pinned" class="picker-pin">置顶</span>
        </div>
      </div>
    </van-popup>
  </div>
</template>

<script setup>
/**
 * NoteEditor 笔记编辑器 —— 基于 tiptap 的所见即所得编辑器。
 *
 * 自动保存草稿流程：
 *   1. 输入内容后 3 秒静默自动保存到后端
 *   2. 退出时检测是否有未保存内容（isDirty），弹窗确认后再离开
 *   3. 新建笔记时检查 localStorage 是否有上次未提交的草稿
 */
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter, onBeforeRouteLeave } from 'vue-router'
import { showToast, showConfirmDialog } from 'vant'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import TurndownService from 'turndown'
import { apiConfig } from '../config/api'
import { useUserStore } from '../store/user'
import { getHeaders } from '../utils/request'
import TiptapEditor from '../components/TiptapEditor.vue'
import TagBadge from '../components/TagBadge.vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

/** ---- 编辑器引用 ---- */
const editorRef = ref(null)

/** ---- 图片上传 ---- */
const imageInputRef = ref(null)

/** ---- turndown 服务（HTML → Markdown） ---- */
const turndownService = new TurndownService({
  headingStyle: 'atx',
  bulletListMarker: '-',
  codeBlockStyle: 'fenced',
})

/** ---- 编辑器状态 ---- */
const title = ref('')
const htmlContent = ref('')       // tiptap 输出的 HTML 内容
const tags = ref([])
const category = ref('')
const saving = ref(false)
const noteId = ref('')
const isDirty = ref(false)        // 是否有未保存的修改
const initialTitle = ref('')      // 上次保存时的标题（用于脏检测）
const initialHtml = ref('')       // 上次保存时的 HTML 内容（用于脏检测）

/** ---- 笔记本状态 ---- */
const notebookId = ref(null)      // 当前笔记所属的笔记本ID
const notebooks = ref([])         // 笔记本列表
const showNotebookPicker = ref(false)
const currentNotebookName = computed(() => {
  if (!notebookId.value) return ''
  const nb = notebooks.value.find(n => n.id === notebookId.value)
  return nb ? nb.name : ''
})

/** ---- 侧边栏状态 ---- */
const sidebarVisible = ref(false)
const relatedItems = ref([])
const loadingRelated = ref(false)
const expandedNote = ref(null)
const detailLoading = ref(false)
const renderedExpandedContent = ref('')

let relatedRefreshTimer = null

/** 是否为新建 */
const isNew = computed(() => route.params.id === 'new')

/** 分类映射 */
const categoryMap = { work: '工作', study: '学习', life: '生活', project: '项目' }

const token = computed(() => userStore.token)

function getCategoryColor(cat) {
  const map = { work: 'work', study: 'study', life: 'life', project: 'project' }
  return map[cat] || 'default'
}

/** 将 HTML 转为 Markdown */
function htmlToMarkdown(html) {
  if (!html || html === '<p></p>') return ''
  return turndownService.turndown(html)
}

/** 将 Markdown 转为 HTML */
function markdownToHtml(md) {
  if (!md) return ''
  return marked.parse(md, { breaks: true, gfm: true, headerIds: false })
}

// ============================================================
//  localStorage 草稿
// ============================================================

function saveLocalDraft() {
  localStorage.setItem('note_draft', JSON.stringify({
    title: title.value,
    htmlContent: htmlContent.value,
    noteId: noteId.value,
    timestamp: Date.now(),
  }))
}

function clearLocalDraft() {
  localStorage.removeItem('note_draft')
}

function getLocalDraft() {
  const raw = localStorage.getItem('note_draft')
  if (!raw) return null
  try {
    return JSON.parse(raw)
  } catch {
    return null
  }
}

// ============================================================
//  导航守卫：退出时检测未保存内容
// ============================================================

let isNavigatingAway = false

onBeforeRouteLeave((to, from, next) => {
  if (isNavigatingAway) {
    next()
    return
  }
  // 没有未保存的修改，直接放行
  if (!isDirty.value) {
    next()
    return
  }

  isNavigatingAway = true
  showConfirmDialog({
    title: '提示',
    message: '笔记有未保存的内容，是否保存后离开？',
    confirmButtonText: '保存并离开',
    cancelButtonText: '不保存',
  }).then(async () => {
    await handleSave()
    next()
    isNavigatingAway = false
  }).catch(() => {
    clearLocalDraft()
    next()
    isNavigatingAway = false
  })
})

// ============================================================
//  数据加载 & 操作
// ============================================================

function goBack() {
  if (isNew.value) {
    router.push('/notes')
  } else {
    router.push('/notes')
  }
}

function toggleSidebar() {
  sidebarVisible.value = !sidebarVisible.value
  if (sidebarVisible.value && relatedItems.value.length === 0) {
    fetchRelated()
  }
}

async function expandRelatedNote(item) {
  if (item.source === 'knowledge_base') {
    expandedNote.value = {
      id: item.id,
      title: item.title,
      tags: [],
      category: '',
    }
    const html = await marked.parse(item.content || item.content_preview || '', { breaks: true, gfm: true, headerIds: false })
    renderedExpandedContent.value = DOMPurify.sanitize(html)
    return
  }

  detailLoading.value = true
  expandedNote.value = { id: item.id, title: item.title }
  renderedExpandedContent.value = ''

  try {
    const res = await fetch(apiConfig.endpoints.noteDetail(item.id), {
      headers: getHeaders(),
    })
    const json = await res.json()
    if (json.code === 200 && json.data) {
      expandedNote.value = json.data
      const html = await marked.parse(json.data.content || '', { breaks: true, gfm: true, headerIds: false })
      renderedExpandedContent.value = DOMPurify.sanitize(html)
    }
  } catch (e) {
    showToast('加载笔记失败')
    expandedNote.value = null
  } finally {
    detailLoading.value = false
  }
}

/** 加载笔记：将后端的 Markdown 转为 HTML 给 tiptap */
async function loadNote() {
  try {
    const res = await fetch(apiConfig.endpoints.noteDetail(noteId.value), {
      headers: getHeaders(),
    })
    const json = await res.json()
    if (json.code === 200 && json.data) {
      title.value = json.data.title
      const md = json.data.content || ''
      htmlContent.value = markdownToHtml(md)
      tags.value = json.data.tags || []
      category.value = json.data.category || ''
      notebookId.value = json.data.notebook_id || null
      // 记录初始状态，用于脏检测
      initialTitle.value = title.value
      initialHtml.value = htmlContent.value
      isDirty.value = false
    }
  } catch (e) {
    showToast('加载笔记失败')
  }
}

async function fetchRelated() {
  if (!noteId.value || isNew.value) return
  loadingRelated.value = true
  try {
    const res = await fetch(apiConfig.endpoints.noteRelated(noteId.value), {
      headers: getHeaders(),
    })
    const json = await res.json()
    if (json.code === 200) {
      relatedItems.value = json.data || []
    }
  } catch (e) {
    // ignore
  } finally {
    loadingRelated.value = false
  }
}

function scheduleRelatedRefresh() {
  if (isNew.value || !noteId.value) return
  if (relatedRefreshTimer) clearTimeout(relatedRefreshTimer)
  relatedRefreshTimer = setTimeout(() => {
    fetchRelated()
  }, 3000)
}

/** 手动保存：将 HTML 转为 Markdown 后提交到后端 */
async function handleSave() {
  if (!title.value.trim() && !htmlContent.value.trim()) {
    showToast('标题或内容不能为空')
    return
  }

  const mdContent = htmlToMarkdown(htmlContent.value)
  const body = { title: title.value, content: mdContent, notebook_id: notebookId.value }

  saving.value = true
  try {
    if (isNew.value) {
      const res = await fetch(apiConfig.endpoints.noteCreate, {
        method: 'POST',
        headers: getHeaders(),
        body: JSON.stringify(body),
      })
      const json = await res.json()
      if (json.code === 200 && json.data) {
        noteId.value = json.data.id
        router.replace(`/notes/${json.data.id}`)
        clearLocalDraft()
        initialTitle.value = title.value
        initialHtml.value = htmlContent.value
        isDirty.value = false
        showToast('保存成功')
      } else {
        showToast('保存失败')
      }
    } else {
      const res = await fetch(apiConfig.endpoints.noteUpdate(noteId.value), {
        method: 'PUT',
        headers: getHeaders(),
        body: JSON.stringify(body),
      })
      const json = await res.json()
      if (json.code === 200) {
        clearLocalDraft()
        initialTitle.value = title.value
        initialHtml.value = htmlContent.value
        isDirty.value = false
        showToast('保存成功')
      } else {
        showToast('保存失败')
      }
    }
  } catch (e) {
    showToast('网络错误')
  } finally {
    saving.value = false
  }
}

async function handleDelete() {
  try {
    await showConfirmDialog({
      title: '确认删除',
      message: '删除后无法恢复，确定要删除吗？',
    })
    const res = await fetch(apiConfig.endpoints.noteDelete(noteId.value), {
      method: 'DELETE',
      headers: getHeaders(),
    })
    const json = await res.json()
    if (json.code === 200) {
      clearLocalDraft()
      showToast('删除成功')
      router.replace('/notes')
    }
  } catch (e) {
    // 用户取消
  }
}

async function handleDownload() {
  try {
    const res = await fetch(apiConfig.endpoints.noteDownload(noteId.value), {
      headers: { 'Authorization': `Bearer ${token.value}` },
    })
    const contentType = res.headers.get('content-type') || ''
    if (contentType.includes('application/json')) {
      const json = await res.json()
      showToast(json.message || '下载失败')
      return
    }
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `${title.value || '笔记'}.md`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
    showToast('下载成功')
  } catch (e) {
    showToast('下载失败')
  }
}

// ============================================================
//  图片上传（点击按钮 / Ctrl+V 粘贴）
// ============================================================

/** 点击"图片"按钮 */
function triggerImageUpload() {
  imageInputRef.value?.click()
}

/** 文件选择后上传 */
async function handleImageFileSelected(e) {
  const file = e.target.files?.[0]
  if (!file) return
  await uploadAndInsertImage(file)
  e.target.value = ''
}

/** 从剪贴板粘贴图片 */
function handlePaste(e) {
  const items = e.clipboardData?.items
  if (!items) return
  for (const item of items) {
    if (item.type.startsWith('image/')) {
      e.preventDefault()
      const file = item.getAsFile()
      if (file) uploadAndInsertImage(file)
      return
    }
  }
}

/** 上传图片到后端，并插入到 tiptap 编辑器 */
async function uploadAndInsertImage(file) {
  try {
    showToast('图片上传中...')
    const formData = new FormData()
    formData.append('file', file)

    const res = await fetch(apiConfig.endpoints.noteUploadImage, {
      method: 'POST',
      headers: { 'Authorization': `Bearer ${token.value}` },
      body: formData,
    })
    const json = await res.json()
    if (json.code === 200 && json.data?.url) {
      editorRef.value?.insertImage(json.data.url, file.name || '图片')
      showToast('图片上传成功')
    } else {
      showToast(json.message || '图片上传失败')
    }
  } catch (e) {
    showToast('图片上传失败，请检查网络')
  }
}

// ============================================================
//  笔记本选择
// ============================================================

async function fetchNotebooks() {
  try {
    const res = await fetch(apiConfig.endpoints.notebookList, { headers: getHeaders() })
    const json = await res.json()
    if (json.code === 200) {
      notebooks.value = json.data.notebooks || []
    }
  } catch (e) {
    // ignore
  }
}

function selectNotebook(nbId) {
  notebookId.value = nbId
  isDirty.value = true
  showNotebookPicker.value = false
}

// ============================================================
//  脏状态检测：title 或 htmlContent 变化时标记为脏
// ============================================================

watch([title, htmlContent], ([newTitle, newHtml], [oldTitle, oldHtml]) => {
  saveLocalDraft()
  scheduleRelatedRefresh()

  // 跳过初始化时的首次触发
  if (oldTitle === undefined && oldHtml === undefined) return

  // 与上次保存时的状态比较
  if (newTitle !== initialTitle.value || newHtml !== initialHtml.value) {
    isDirty.value = true
  }
})

// ============================================================
//  Ctrl+S 快捷键保存
// ============================================================

function handleKeydown(e) {
  if ((e.ctrlKey || e.metaKey) && e.key === 's') {
    e.preventDefault()
    handleSave()
  }
}

// ============================================================
//  生命周期
// ============================================================

onMounted(() => {
  noteId.value = route.params.id
  if (isNew.value) {
    const draft = getLocalDraft()
    if (draft && draft.htmlContent) {
      showConfirmDialog({
        title: '恢复草稿',
        message: `检测到上次未保存的草稿（${new Date(draft.timestamp).toLocaleString()}），是否恢复？`,
        confirmButtonText: '恢复',
        cancelButtonText: '放弃',
      }).then(() => {
        title.value = draft.title || ''
        htmlContent.value = draft.htmlContent || ''
      }).catch(() => {
        clearLocalDraft()
      })
    }
  } else {
    loadNote()
  }
  fetchNotebooks()
  // 监听 Ctrl+V 粘贴图片
  document.addEventListener('paste', handlePaste)
  // 监听 Ctrl+S 保存
  document.addEventListener('keydown', handleKeydown)
})

onUnmounted(() => {
  if (relatedRefreshTimer) clearTimeout(relatedRefreshTimer)
  document.removeEventListener('paste', handlePaste)
  document.removeEventListener('keydown', handleKeydown)
})
</script>

<style scoped>
/* ============ 整体双栏布局 ============ */
.note-editor-layout {
  display: flex;
  height: 100vh;
  background: #f5f5f5;
  overflow: hidden;
}

/* ============ 左侧编辑器主区域 ============ */
.editor-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
  transition: margin-right 0.25s ease;
}
.editor-main--full {
  /* 侧边栏折叠时编辑器撑满 */
}

/* 顶部操作栏 */
.editor-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px;
  height: 48px;
  background: #fff;
  border-bottom: 1px solid #ebedf0;
  flex-shrink: 0;
  position: relative;
  z-index: 20;
}
.toolbar-back {
  font-size: 14px;
  color: #666;
  cursor: pointer;
  user-select: none;
}
.toolbar-back:hover {
  color: var(--van-primary-color, #D4914A);
}
.toolbar-title-label {
  font-size: 14px;
  font-weight: 600;
  color: #333;
}
.toolbar-actions {
  display: flex;
  gap: 16px;
}
.toolbar-btn {
  font-size: 14px;
  color: var(--van-primary-color, #D4914A);
  cursor: pointer;
  user-select: none;
  padding: 4px 0;
}
.toolbar-btn:hover {
  opacity: 0.8;
}
.toolbar-btn--delete {
  color: #ee0a24;
}
.toolbar-btn--download {
  color: #1989fa;
}
.toolbar-btn--image {
  color: #07c160;
}
.toolbar-btn--notebook {
  color: #722ed1;
}

/* 笔记本选择弹窗 */
.notebook-picker {
  padding: 16px 0;
}
.picker-title {
  font-size: 16px;
  font-weight: 700;
  color: #333;
  text-align: center;
  margin-bottom: 12px;
}
.picker-option {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 24px;
  cursor: pointer;
}
.picker-option:hover {
  background: #f5f5f5;
}
.picker-option.active {
  background: #f0f7ff;
  color: var(--van-primary-color, #D4914A);
  font-weight: 600;
}
.picker-name {
  flex: 1;
  font-size: 15px;
}
.picker-pin {
  font-size: 11px;
  color: #fff;
  background: #ffd700;
  padding: 1px 6px;
  border-radius: 3px;
}
.title-bar {
  padding: 8px 16px 8px;
  background: #fff;
  flex-shrink: 0;
}
.title-input {
  width: 100%;
  border: none;
  outline: none;
  font-size: 22px;
  font-weight: 700;
  font-family: 'Noto Sans SC', sans-serif;
  color: #1a1a1a;
  line-height: 1.4;
  background: transparent;
  position: relative;
  z-index: 1;
}
.title-input::placeholder {
  color: #bbb;
}
.title-meta {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 8px;
  flex-wrap: wrap;
}
.title-category {
  font-size: 12px;
  color: #999;
  padding: 2px 8px;
  background: #f0f0f0;
  border-radius: 4px;
}

/* 编辑器主体 */
.editor-body {
  flex: 1;
  overflow-y: auto;
  background: #fff;
  position: relative;
  min-height: 0;
  z-index: 1;
}

/* ============ 侧边栏区域 ============ */
.sidebar-zone {
  position: relative;
  flex-shrink: 0;
}

/* 折叠态：竖条 + 展开按钮 */
.sidebar-collapsed {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 36px;
  height: 100%;
  background: #fff;
  border-left: 1px solid #e0e0e0;
  cursor: pointer;
  user-select: none;
  transition: background 0.15s;
}
.sidebar-collapsed:hover {
  background: #f5f0e8;
}
.sidebar-toggle-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 4px;
  color: #999;
}
.sidebar-collapsed:hover .sidebar-toggle-btn {
  color: var(--van-primary-color, #D4914A);
}
.sidebar-toggle-hint {
  margin-top: 6px;
  font-size: 11px;
  color: #999;
  writing-mode: vertical-rl;
  letter-spacing: 2px;
}

/* 展开态：完整侧边栏 */
.related-sidebar {
  width: 320px;
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #fff;
  border-left: 1px solid #e0e0e0;
  animation: slideIn 0.2s ease;
}
@keyframes slideIn {
  from { width: 0; opacity: 0; }
  to { width: 320px; opacity: 1; }
}
.related-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px 12px;
  font-size: 15px;
  font-weight: 700;
  color: #333;
  border-bottom: 1px solid #f0f0f0;
  flex-shrink: 0;
}
.sidebar-close-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  border-radius: 4px;
  cursor: pointer;
  color: #999;
}
.sidebar-close-btn:hover {
  background: #f0f0f0;
  color: #333;
}
.sidebar-back-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 13px;
  font-weight: 500;
  color: var(--van-primary-color, #D4914A);
  cursor: pointer;
  user-select: none;
}
.sidebar-back-btn:hover {
  opacity: 0.8;
}
.related-loading {
  display: flex;
  justify-content: center;
  padding: 40px 0;
}
.related-empty {
  padding: 60px 20px;
  text-align: center;
  font-size: 14px;
  color: #bbb;
}
.related-list {
  flex: 1;
  overflow-y: auto;
  padding: 12px 14px;
}
.related-card {
  padding: 14px 16px;
  margin-bottom: 12px;
  background: #fafafa;
  border-radius: 8px;
  border: 1px solid #f0f0f0;
  cursor: pointer;
  transition: background 0.2s;
}
.related-card:hover {
  background: #f0f0f0;
}
.related-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.related-source {
  font-size: 11px;
  padding: 2px 8px;
  border-radius: 3px;
  font-weight: 500;
}
.src-note {
  background: #E8F0FE;
  color: #1967D2;
}
.src-kb {
  background: #FEF7E0;
  color: #B06000;
}
.related-similarity {
  font-size: 12px;
  color: #bbb;
}
.related-card-title {
  margin: 0 0 6px;
  font-size: 14px;
  font-weight: 600;
  color: #333;
}
.related-card-preview {
  margin: 0;
  font-size: 12px;
  color: #999;
  line-height: 1.5;
  overflow: hidden;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
}

/* ============ 关联笔记详情视图 ============ */
.related-detail {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}
.detail-title {
  margin: 0 0 10px;
  font-size: 17px;
  font-weight: 700;
  color: #1a1a1a;
  line-height: 1.4;
}
.detail-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 16px;
  padding-bottom: 12px;
  border-bottom: 1px solid #f0f0f0;
}
.detail-body {
  font-size: 14px;
  color: #333;
  line-height: 1.8;
}
/* markdown-body 在侧边栏内的适配 */
.detail-body :deep(h1),
.detail-body :deep(h2),
.detail-body :deep(h3) {
  margin-top: 14px;
  margin-bottom: 8px;
  font-weight: 600;
  color: #1a1a1a;
}
.detail-body :deep(p) {
  margin: 0 0 8px;
}
.detail-body :deep(pre) {
  background: #f5f5f5;
  border: 1px solid #e8e8e8;
  border-radius: 6px;
  padding: 10px 12px;
  overflow-x: auto;
  font-size: 12px;
}
.detail-body :deep(code) {
  background: #f0f0f0;
  padding: 2px 4px;
  border-radius: 3px;
  font-size: 12px;
}
.detail-body :deep(pre code) {
  background: transparent;
  padding: 0;
}
.detail-body :deep(blockquote) {
  margin: 8px 0;
  padding: 6px 12px;
  border-left: 3px solid #ddd;
  color: #666;
}
.detail-body :deep(table) {
  border-collapse: collapse;
  width: 100%;
  margin: 8px 0;
}
.detail-body :deep(th),
.detail-body :deep(td) {
  border: 1px solid #e0e0e0;
  padding: 6px 8px;
  font-size: 12px;
}
.detail-body :deep(img) {
  max-width: 100%;
}

/* ============ 响应式：窄屏时隐藏侧边栏 ============ */
@media (max-width: 768px) {
  .sidebar-zone {
    display: none;
  }
}
</style>
