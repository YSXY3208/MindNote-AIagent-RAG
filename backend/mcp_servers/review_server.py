"""
MCP Server：回顾工具
提供 get_today_reviews、mark_reviewed 两个工具

启动方式：python mcp_servers/review_server.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP

from app.db.db_config import AsyncSessionLocal
from app.services.review_service import review_service

mcp = FastMCP("review-server")


@mcp.tool()
async def get_today_reviews(user_id: str) -> str:
    """获取今日待回顾的笔记列表，帮助用户进行间隔重复复习。

    Args:
        user_id: 用户ID
    """
    async with AsyncSessionLocal() as db:
        try:
            reviews = await review_service.get_today_reviews(db, user_id)
            if not reviews:
                return "今日没有待回顾的笔记，继续保持！"
            lines = [f"📅 今日待回顾笔记（共 {len(reviews)} 篇）\n"]
            for i, rv in enumerate(reviews, 1):
                lines.append(f"{i}. **{rv['title']}**")
                lines.append(f"   回顾次数: 第 {rv['review_count'] + 1} 次")
                lines.append(f"   内容预览: {rv['content_preview'][:100]}...\n")
            return "\n".join(lines)
        except Exception as e:
            return f"获取今日回顾时出错: {str(e)}"


@mcp.tool()
async def mark_reviewed(note_id: str, user_id: str) -> str:
    """标记一篇笔记为已回顾。调用成功后笔记的下次回顾时间会自动按艾宾浩斯遗忘曲线延后。

    Args:
        note_id: 笔记ID
        user_id: 用户ID
    """
    async with AsyncSessionLocal() as db:
        try:
            result = await review_service.mark_reviewed(db, note_id, user_id)
            if result["success"]:
                return f"✅ 已标记回顾完成！第 {result['review_count']} 次回顾，下次回顾间隔 {result['interval_days']} 天。"
            else:
                return f"标记失败: {result['message']}"
        except Exception as e:
            return f"标记回顾时出错: {str(e)}"


if __name__ == "__main__":
    mcp.run(transport="stdio")