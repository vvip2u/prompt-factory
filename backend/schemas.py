from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

# --- Category Schemas ---
class CategoryBase(BaseModel):
    name: str

class CategoryCreate(CategoryBase):
    pass

class CategoryResponse(CategoryBase):
    id: str
    class Config:
        from_attributes = True

# --- Tag Schemas ---
class TagCreate(BaseModel):
    name: str

class TagResponse(BaseModel):
    id: str
    name: str
    class Config:
        from_attributes = True

class TagAttachRequest(BaseModel):
    name: str

# --- Prompt Schemas ---
class PromptBase(BaseModel):
    title: str
    content: str
    description: Optional[str] = ""
    tags: List[str] = []
    category_id: Optional[str] = None  # 前端传分类ID

class PromptCreate(PromptBase):
    pass

class PromptUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    category_id: Optional[str] = None
    order: Optional[int] = None

class PromptResponse(PromptBase):
    id: str
    variables: List[str]
    # 返回分类的详细信息，而不仅是ID，方便前端展示
    category_info: Optional[CategoryResponse] = None
    tag_info: Optional[List[TagResponse]] = None
    tag_ids: Optional[List[str]] = None
    created_at: datetime
    updated_at: datetime
    order: int

    class Config:
        from_attributes = True

class ReorderRequest(BaseModel):
    category_id: str
    ordered_ids: List[str]
