"""
MCP Server：RAG 工具
提供 rag_summary 工具，从向量数据库检索文档并生成摘要

启动方式：python mcp_servers/rag_server.py
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP

from app.rag.rag_service import RagService

mcp = FastMCP("rag-server")


@mcp.tool()
async def rag_summary(query: str, user_id: str) -> str:
    """从向量数据库检索文档并生成摘要。文档已经过自动重排序。

    Args:
        query: 查询内容
        user_id: 用户ID
    """
    try:
        # thinking_callback 无法跨进程，传 None
        rag_service = RagService(user_id, thinking_callback=None)
        result = await rag_service.get_documents_and_summary(query)

        documents = result.get("documents", [])
        summary = result.get("summary", "")

        formatted = f"摘要: {summary}\n\n检索到的文档列表（已重排序）:\n"
        for i, doc in enumerate(documents, 1):
            formatted += f"{i}. {doc}\n"

        return formatted
    except Exception as e:
        return f"RAG 检索时出错: {str(e)}"


if __name__ == "__main__":
    mcp.run(transport="stdio")