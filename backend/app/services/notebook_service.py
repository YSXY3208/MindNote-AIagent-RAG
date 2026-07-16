"""
笔记本(Notebook)服务 —— 管理笔记本的 CRUD 和笔记归属。
"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.note import Note
from app.models.notebook import Notebook
from app.schemas.models import (
    NotebookCreate,
    NotebookResponse,
    NotebookUpdate,
)


class NotebookService:
    """笔记本服务：CRUD + 笔记计数"""

    def _doc_to_response(self, nb: Notebook, note_count: int = 0) -> NotebookResponse:
        return NotebookResponse(
            id=nb.id,
            user_id=nb.user_id,
            name=nb.name,
            icon=nb.icon or "📓",
            sort_order=nb.sort_order or 0,
            is_pinned=nb.is_pinned if nb.is_pinned else False,
            note_count=note_count,
            created_at=str(nb.created_at) if nb.created_at else None,
            updated_at=str(nb.updated_at) if nb.updated_at else None,
        )

    async def create_notebook(self, db: AsyncSession, user_id: str, payload: NotebookCreate) -> NotebookResponse:
        nb_id = str(uuid.uuid4())
        nb = Notebook(
            id=nb_id,
            user_id=user_id,
            name=payload.name,
            icon=payload.icon or "📓",
        )
        db.add(nb)
        await db.commit()
        await db.refresh(nb)
        return self._doc_to_response(nb, 0)

    async def list_notebooks(self, db: AsyncSession, user_id: str) -> list[NotebookResponse]:
        """列出用户的所有笔记本，置顶优先，然后按 sort_order、创建时间排序"""
        stmt = (
            select(Notebook)
            .where(Notebook.user_id == user_id)
            .order_by(Notebook.is_pinned.desc(), Notebook.sort_order.asc(), Notebook.created_at.asc())
        )
        result = await db.execute(stmt)
        notebooks = result.scalars().all()

        # 批量查询每个笔记本的笔记数
        count_stmt = (
            select(Note.notebook_id, func.count(Note.id))
            .where(Note.user_id == user_id, Note.notebook_id.isnot(None))
            .group_by(Note.notebook_id)
        )
        count_result = await db.execute(count_stmt)
        count_map = {row[0]: row[1] for row in count_result.fetchall()}

        return [self._doc_to_response(nb, count_map.get(nb.id, 0)) for nb in notebooks]

    async def update_notebook(self, db: AsyncSession, nb_id: str, user_id: str, payload: NotebookUpdate) -> NotebookResponse | None:
        stmt = select(Notebook).where(Notebook.id == nb_id, Notebook.user_id == user_id)
        result = await db.execute(stmt)
        nb = result.scalar_one_or_none()
        if not nb:
            return None

        if payload.name is not None:
            nb.name = payload.name
        if payload.icon is not None:
            nb.icon = payload.icon
        if payload.sort_order is not None:
            nb.sort_order = payload.sort_order
        if payload.is_pinned is not None:
            nb.is_pinned = payload.is_pinned

        await db.commit()
        await db.refresh(nb)
        return self._doc_to_response(nb)

    async def delete_notebook(self, db: AsyncSession, nb_id: str, user_id: str) -> bool:
        """删除笔记本，其中的笔记 notebook_id 置空（不删除笔记）"""
        stmt = select(Notebook).where(Notebook.id == nb_id, Notebook.user_id == user_id)
        result = await db.execute(stmt)
        nb = result.scalar_one_or_none()
        if not nb:
            return False

        # 将该笔记本下的笔记的 notebook_id 置空
        note_stmt = select(Note).where(Note.notebook_id == nb_id, Note.user_id == user_id)
        note_result = await db.execute(note_stmt)
        notes = note_result.scalars().all()
        for note in notes:
            note.notebook_id = None

        from sqlalchemy import delete as sa_delete
        await db.execute(sa_delete(Notebook).where(Notebook.id == nb_id))
        await db.commit()
        return True
