<template>
  <div class="tiptap-editor-wrapper">
    <div v-if="editor" class="tiptap-toolbar">
      <button
        v-for="btn in toolbarButtons"
        :key="btn.action"
        class="tiptap-btn"
        :class="{ 'tiptap-btn--active': btn.isActive?.() }"
        :title="btn.title"
        @mousedown.prevent="btn.run()"
      >
        {{ btn.label }}
      </button>
    </div>
    <editor-content :editor="editor" class="tiptap-content" />
  </div>
</template>

<script setup>
import { ref, watch, onBeforeUnmount, defineExpose, defineEmits, defineProps } from 'vue'
import { useEditor, EditorContent } from '@tiptap/vue-3'
import StarterKit from '@tiptap/starter-kit'
import Image from '@tiptap/extension-image'
import Placeholder from '@tiptap/extension-placeholder'
import Underline from '@tiptap/extension-underline'

const props = defineProps({
  modelValue: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue'])

/** 编辑器实例 */
const editor = useEditor({
  content: props.modelValue,
  extensions: [
    StarterKit.configure({
      heading: { levels: [1, 2, 3] },
    }),
    Image,
    Placeholder.configure({
      placeholder: '开始输入内容...',
    }),
    Underline,
  ],
  onUpdate: ({ editor }) => {
    emit('update:modelValue', editor.getHTML())
  },
  editorProps: {
    attributes: {
      class: 'tiptap-body',
    },
  },
})

/** 工具栏按钮配置 */
const toolbarButtons = [
  {
    label: 'B',
    title: '加粗',
    action: 'bold',
    run: () => editor.value?.chain().focus().toggleBold().run(),
    isActive: () => editor.value?.isActive('bold'),
  },
  {
    label: 'I',
    title: '斜体',
    action: 'italic',
    run: () => editor.value?.chain().focus().toggleItalic().run(),
    isActive: () => editor.value?.isActive('italic'),
  },
  {
    label: 'U',
    title: '下划线',
    action: 'underline',
    run: () => editor.value?.chain().focus().toggleUnderline().run(),
    isActive: () => editor.value?.isActive('underline'),
  },
  {
    label: 'H1',
    title: '一级标题',
    action: 'h1',
    run: () => editor.value?.chain().focus().toggleHeading({ level: 1 }).run(),
    isActive: () => editor.value?.isActive('heading', { level: 1 }),
  },
  {
    label: 'H2',
    title: '二级标题',
    action: 'h2',
    run: () => editor.value?.chain().focus().toggleHeading({ level: 2 }).run(),
    isActive: () => editor.value?.isActive('heading', { level: 2 }),
  },
  {
    label: 'H3',
    title: '三级标题',
    action: 'h3',
    run: () => editor.value?.chain().focus().toggleHeading({ level: 3 }).run(),
    isActive: () => editor.value?.isActive('heading', { level: 3 }),
  },
  {
    label: '</>',
    title: '行内代码',
    action: 'code',
    run: () => editor.value?.chain().focus().toggleCode().run(),
    isActive: () => editor.value?.isActive('code'),
  },
  {
    label: '"',
    title: '引用',
    action: 'blockquote',
    run: () => editor.value?.chain().focus().toggleBlockquote().run(),
    isActive: () => editor.value?.isActive('blockquote'),
  },
  {
    label: '•',
    title: '无序列表',
    action: 'bulletList',
    run: () => editor.value?.chain().focus().toggleBulletList().run(),
    isActive: () => editor.value?.isActive('bulletList'),
  },
  {
    label: '1.',
    title: '有序列表',
    action: 'orderedList',
    run: () => editor.value?.chain().focus().toggleOrderedList().run(),
    isActive: () => editor.value?.isActive('orderedList'),
  },
  {
    label: '—',
    title: '分割线',
    action: 'horizontalRule',
    run: () => editor.value?.chain().focus().setHorizontalRule().run(),
    isActive: () => false,
  },
]

/** 监听外部 modelValue 变化（如加载笔记时） */
watch(
  () => props.modelValue,
  (newVal) => {
    if (!editor.value) return
    const currentHTML = editor.value.getHTML()
    // 只有内容确实不同时才更新，避免光标跳动
    if (newVal !== currentHTML) {
      editor.value.commands.setContent(newVal, false)
    }
  }
)

/** 暴露给父组件：插入图片 */
function insertImage(url, alt = '图片') {
  editor.value?.chain().focus().setImage({ src: url, alt }).run()
}

/** 暴露给父组件：获取编辑器实例 */
function getEditor() {
  return editor.value
}

onBeforeUnmount(() => {
  editor.value?.destroy()
})

defineExpose({ insertImage, getEditor })
</script>

<style>
.tiptap-editor-wrapper {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #fff;
}

.tiptap-toolbar {
  display: flex;
  align-items: center;
  gap: 2px;
  padding: 4px 16px;
  background: #fafafa;
  border-bottom: 1px solid #ebedf0;
  flex-shrink: 0;
  overflow-x: auto;
}

.tiptap-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 32px;
  height: 28px;
  padding: 0 8px;
  border: 1px solid transparent;
  border-radius: 4px;
  background: transparent;
  font-size: 13px;
  font-weight: 600;
  color: #555;
  cursor: pointer;
  white-space: nowrap;
  user-select: none;
  font-family: 'Noto Sans SC', 'SF Mono', monospace;
  transition: background 0.15s, color 0.15s, border-color 0.15s;
}

.tiptap-btn:hover {
  background: #e8e8e8;
  color: #333;
  border-color: #d0d0d0;
}

.tiptap-btn--active {
  background: #d0d0d0;
  color: #1a1a1a;
}

/* tiptap 编辑器内容区域 */
.tiptap-content {
  flex: 1;
  overflow-y: auto;
}

.tiptap-content .tiptap-body {
  padding: 20px 24px;
  min-height: 100%;
  font-family: 'Noto Serif SC', serif;
  font-size: 15px;
  line-height: 1.8;
  color: #333;
  outline: none;
}

/* Placeholder 样式 */
.tiptap-content .tiptap-body p.is-editor-empty:first-child::before {
  content: attr(data-placeholder);
  float: left;
  color: #bbb;
  pointer-events: none;
  height: 0;
}

/* 标题样式 */
.tiptap-content .tiptap-body h1 {
  font-size: 22px;
  font-weight: 700;
  margin: 16px 0 10px;
  color: #1a1a1a;
}

.tiptap-content .tiptap-body h2 {
  font-size: 19px;
  font-weight: 700;
  margin: 14px 0 8px;
  color: #1a1a1a;
}

.tiptap-content .tiptap-body h3 {
  font-size: 16px;
  font-weight: 600;
  margin: 12px 0 6px;
  color: #1a1a1a;
}

/* 段落 */
.tiptap-content .tiptap-body p {
  margin: 0 0 8px;
}

/* 粗体 */
.tiptap-content .tiptap-body strong {
  font-weight: 700;
}

/* 斜体 */
.tiptap-content .tiptap-body em {
  font-style: italic;
}

/* 下划线 */
.tiptap-content .tiptap-body u {
  text-decoration: underline;
}

/* 行内代码 */
.tiptap-content .tiptap-body code {
  background: #f0f0f0;
  padding: 2px 6px;
  border-radius: 3px;
  font-family: 'SF Mono', 'Menlo', 'Monaco', 'Consolas', monospace;
  font-size: 13px;
  color: #e74c3c;
}

/* 代码块 */
.tiptap-content .tiptap-body pre {
  background: #f5f5f5;
  border: 1px solid #e8e8e8;
  border-radius: 6px;
  padding: 12px 16px;
  overflow-x: auto;
  margin: 8px 0;
}

.tiptap-content .tiptap-body pre code {
  background: transparent;
  padding: 0;
  border-radius: 0;
  color: #333;
  font-size: 13px;
}

/* 引用 */
.tiptap-content .tiptap-body blockquote {
  margin: 8px 0;
  padding: 6px 16px;
  border-left: 3px solid #ddd;
  color: #666;
  background: #fafafa;
}

/* 列表 */
.tiptap-content .tiptap-body ul,
.tiptap-content .tiptap-body ol {
  padding-left: 24px;
  margin: 6px 0;
}

.tiptap-content .tiptap-body li {
  margin: 4px 0;
}

/* 分割线 */
.tiptap-content .tiptap-body hr {
  border: none;
  border-top: 1px solid #e0e0e0;
  margin: 16px 0;
}

/* 图片 */
.tiptap-content .tiptap-body img {
  max-width: 100%;
  height: auto;
  border-radius: 6px;
  margin: 8px 0;
  display: block;
}

/* 链接 */
.tiptap-content .tiptap-body a {
  color: #1989fa;
  text-decoration: none;
}

.tiptap-content .tiptap-body a:hover {
  text-decoration: underline;
}

/* 表格 */
.tiptap-content .tiptap-body table {
  border-collapse: collapse;
  width: 100%;
  margin: 8px 0;
}

.tiptap-content .tiptap-body th,
.tiptap-content .tiptap-body td {
  border: 1px solid #e0e0e0;
  padding: 6px 10px;
  font-size: 14px;
}

.tiptap-content .tiptap-body th {
  background: #f5f5f5;
  font-weight: 600;
}
</style>