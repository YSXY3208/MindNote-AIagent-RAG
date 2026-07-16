"""
笔记本(Notebook)管理 API 路由 —— CRUD、置顶。
"""

from fastapi import Depends
from fastapi.routing import APIRouter
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rate_limit import rate_limit
from app.core.success_response import success_response
from app.db.db_config import get_db
from app.schemas.models import NotebookCreate, NotebookListResponse, NotebookUpdate
from app.services.notebook_service import NotebookService
from app.utils.auth_utils import get_current_user_id

notebook_router = APIRouter(prefix="/notebook", tags=["notebook"])

# 笔记本服务单例
_notebook_service = NotebookService()


@notebook_router.post("/create")
async def create_notebook(
    payload: NotebookCreate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
    _: None = Depends(rate_limit(limit=20, window=60)),
):
    """创建笔记本"""
    nb = await _notebook_service.create_notebook(db, user_id, payload)
    return success_response(message="笔记本创建成功", data=nb)


@notebook_router.get("/list")
async def list_notebooks(
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """列出用户的所有笔记本（置顶优先）"""
    notebooks = await _notebook_service.list_notebooks(db, user_id)
    return success_response(data=NotebookListResponse(notebooks=notebooks, total_count=len(notebooks)))


@notebook_router.put("/{nb_id}")
async def update_notebook(
    nb_id: str,
    payload: NotebookUpdate,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """更新笔记本（名称、图标、排序、置顶）"""
    nb = await _notebook_service.update_notebook(db, nb_id, user_id, payload)
    if not nb:
        return success_response(message="笔记本不存在", data=None)
    return success_response(message="更新成功", data=nb)


@notebook_router.delete("/{nb_id}")
async def delete_notebook(
    nb_id: str,
    user_id: str = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
):
    """删除笔记本（其中的笔记不会被删除，notebook_id 置空）"""
    ok = await _notebook_service.delete_notebook(db, nb_id, user_id)
    if not ok:
        return success_response(message="笔记本不存在", data=None)
    return success_response(message="删除成功", data=None)
