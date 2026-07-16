from sqlalchemy import Boolean, Column, DateTime, Integer, String
from sqlalchemy.sql import func

from app.models.chat_history import Base


class Notebook(Base):
    __tablename__ = "notebooks"

    id = Column(String(36), primary_key=True, comment="UUID")
    user_id = Column(String(36), index=True, nullable=False, comment="用户ID")
    name = Column(String(100), nullable=False, comment="笔记本名称")
    icon = Column(String(10), default="📓", comment="笔记本图标(emoji)")
    sort_order = Column(Integer, default=0, comment="排序序号")
    is_pinned = Column(Boolean, default=False, comment="是否置顶")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), comment="创建时间")
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), comment="更新时间")
