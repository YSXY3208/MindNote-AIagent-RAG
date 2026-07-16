"""
MCP Server：笔记工具
提供 search_notes、get_note_stats、create_note、get_related_notes 四个工具

启动方式：python mcp_servers/note_server.py
"""
import sys
import os

# MCP Server 是独立进程，需要手动配置 Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP

from app.db.db_config import AsyncSessionLocal
from app.core.background_init import init_manager
from app.schemas.models import NoteCreate

mcp = FastMCP("note-server")


@mcp.tool()
async def search_notes(query: str, user_id: str, top_k: int = 5) -> str:
    """语义搜索用户的笔记。传入搜索关键词，返回最相关的笔记列表。

    Args:
        query: 搜索关键词
        user_id: 用户ID
        top_k: 返回结果数量（默认5）
    """
    async with AsyncSessionLocal() as db:
        try:
            results = await init_manager.note_service.search_notes(
                db, user_id, query, top_k=top_k
            )
            if not results:
                return "未找到相关笔记"
            lines = [f"找到 {len(results)} 篇相关笔记：\n"]
            for i, note in enumerate(results, 1):
                lines.append(f"{i}. **{note.title}**")
                if note.category:
                    lines.append(f"   分类: {note.category}")
                if note.tags:
                    lines.append(f"   标签: {', '.join(note.tags)}")
                lines.append(f"   内容预览: {note.content[:200]}...\n")
            return "\n".join(lines)
        except Exception as e:
            return f"搜索笔记时出错: {str(e)}"


@mcp.tool()
async def get_note_stats(user_id: str) -> str:
    """获取用户的笔记统计信息，包括总笔记数和各分类数量。

    Args:
        user_id: 用户ID
    """
    async with AsyncSessionLocal() as db:
        try:
            stats = await init_manager.note_service.get_category_stats(db, user_id)
            lines = ["📊 笔记统计\n"]
            lines.append(f"总笔记数: {stats['total']}\n")
            lines.append("各分类:")
            for cat in stats['categories']:
                emoji = {'work': '💼', 'study': '📖', 'life': '🏠', 'project': '🚀'}.get(cat['category'], '📄')
                lines.append(f"  {emoji} {cat['category']}: {cat['count']} 篇")
            if stats['uncategorized'] > 0:
                lines.append(f"  📄 未分类: {stats['uncategorized']} 篇")
            return "\n".join(lines)
        except Exception as e:
            return f"获取笔记统计时出错: {str(e)}"


@mcp.tool()
async def create_note(title: str, user_id: str, content: str = "") -> str:
    """创建一篇新笔记。创建后自动生成向量索引和智能标签。

    Args:
        title: 笔记标题
        user_id: 用户ID
        content: 笔记内容（支持Markdown，可选）
    """
    async with AsyncSessionLocal() as db:
        try:
            payload = NoteCreate(title=title, content=content)
            note = await init_manager.note_service.create_note(db, user_id, payload)
            return f"✅ 笔记创建成功！\n- 标题: {note.title}\n- ID: {note.id}\n- 标签和分类正在后台生成中..."
        except Exception as e:
            return f"创建笔记时出错: {str(e)}"


@mcp.tool()
async def get_related_notes(note_id: str, user_id: str, top_k: int = 3) -> str:
    """获取某篇笔记的关联推荐，包括语义相似的笔记和知识库文档。

    Args:
        note_id: 笔记ID
        user_id: 用户ID
        top_k: 返回数量（默认3）
    """
    async with AsyncSessionLocal() as db:
        try:
            related = await init_manager.note_service.get_related_notes(
                db, note_id, user_id, top_k=top_k
            )
            if not related:
                return "未找到关联笔记或知识库文档"
            lines = [f"🔗 关联推荐（共 {len(related)} 项）\n"]
            for i, item in enumerate(related, 1):
                source_label = "📝 笔记" if item['source'] == 'note' else "📚 知识库"
                lines.append(f"{i}. {source_label} — {item['title']}")
                lines.append(f"   相似度: {item['similarity']}")
                lines.append(f"   预览: {item['content_preview'][:100]}...\n")
            return "\n".join(lines)
        except Exception as e:
            return f"获取关联推荐时出错: {str(e)}"


if __name__ == "__main__":
    mcp.run(transport="stdio")