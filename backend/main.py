import re
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from typing import List
from datetime import datetime
from contextlib import asynccontextmanager

from database import db_connect, db_disconnect
from models import Prompt, Category, Tag
from schemas import PromptCreate, PromptUpdate, PromptResponse, CategoryCreate, CategoryResponse, ReorderRequest, TagResponse, TagAttachRequest

@asynccontextmanager
async def lifespan(app: FastAPI):
    db_connect()
    if not Category.objects(name="默认分类").first():
        Category(name="默认分类").save()
        print("已初始化【默认分类】")
    try:
        for cat in Category.objects.all():
            items = Prompt.objects(category=cat).order_by('created_at')
            for idx, p in enumerate(items):
                if getattr(p, 'order', None) is None:
                    p.order = idx
                    p.save()
        for p in Prompt.objects.all():
            try:
                raw = p.tags or []
                if raw and all(isinstance(x, str) for x in raw):
                    names = [n.strip() for n in raw if n and n.strip()]
                    refs = []
                    for n in names:
                        t = Tag.objects(name=n).first()
                        if not t:
                            t = Tag(name=n)
                            t.save()
                        if t not in refs:
                            refs.append(t)
                    p.tags = refs
                    p.save()
            except Exception:
                pass
    except Exception as e:
        print("初始化顺序失败:", e)
    yield
    db_disconnect()

app = FastAPI(title="Prompt Manager Tree API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- 工具函数 ---
def extract_variables(content: str) -> List[str]:
    if not content: return []
    pattern = r"\{\{(.*?)\}\}"
    return list(set(re.findall(pattern, content)))


def doc_to_dict(doc):
    d = doc.to_mongo().to_dict()
    d['id'] = str(d['_id'])
    del d['_id']

    # 处理 Prompt 中的 category 引用
    if 'category' in d and d['category']:
        # 如果是 ObjectId，转为字符串
        d['category_id'] = str(d['category'])
        # 顺便放入 category_info 方便前端
        if hasattr(doc, 'category') and doc.category:
            d['category_info'] = {
                'id': str(doc.category.id),
                'name': doc.category.name
            }
    # 处理 Prompt 中的 tags 引用
    if hasattr(doc, 'tags'):
        tag_objs = [t for t in doc.tags if t]
        d['tag_info'] = [{'id': str(t.id), 'name': t.name} for t in tag_objs]
        d['tag_ids'] = [str(t.id) for t in tag_objs]
        d['tags'] = [t.name for t in tag_objs]
    return d


# --- Category APIs ---
@app.get("/categories/", response_model=List[CategoryResponse])
def get_categories():
    cats = Category.objects.all()
    return [doc_to_dict(c) for c in cats]


@app.post("/categories/", response_model=CategoryResponse)
def create_category(cat: CategoryCreate):
    if Category.objects(name=cat.name).first():
        raise HTTPException(status_code=400, detail="分类名已存在")
    new_cat = Category(name=cat.name)
    new_cat.save()
    return doc_to_dict(new_cat)


# --- Prompt APIs ---
@app.get("/prompts/", response_model=List[PromptResponse])
def read_prompts():
    prompts = Prompt.objects.all()
    return [doc_to_dict(p) for p in prompts]


@app.post("/prompts/", response_model=PromptResponse)
def create_prompt(prompt_in: PromptCreate):
    # 查找分类对象
    category_obj = None
    if prompt_in.category_id:
        category_obj = Category.objects(id=prompt_in.category_id).first()

    # 如果没传或没找到，使用默认分类
    if not category_obj:
        category_obj = Category.objects(name="默认分类").first()

    def get_or_create_tag(name: str):
        if not name:
            return None
        t = Tag.objects(name=name).first()
        if t:
            return t
        t = Tag(name=name)
        t.save()
        return t

    tag_objs = []
    for n in (prompt_in.tags or []):
        t = get_or_create_tag(n.strip())
        if t and t not in tag_objs:
            tag_objs.append(t)

    prompt = Prompt(
        title=prompt_in.title,
        content=prompt_in.content,
        description=prompt_in.description,
        tags=tag_objs,
        category=category_obj,
        variables=extract_variables(prompt_in.content),
        order=(Prompt.objects(category=category_obj).order_by('-order').first().order + 1) if Prompt.objects(category=category_obj).first() else 0
    )
    prompt.save()
    return doc_to_dict(prompt)


@app.put("/prompts/{prompt_id}", response_model=PromptResponse)
def update_prompt(prompt_id: str, prompt_in: PromptUpdate):
    try:
        prompt = Prompt.objects.get(id=prompt_id)
        data = prompt_in.model_dump(exclude_unset=True)

        update_kwargs = {}

        if 'title' in data:
            update_kwargs['set__title'] = data['title']
        if 'content' in data:
            update_kwargs['set__content'] = data['content']
            update_kwargs['set__variables'] = extract_variables(data['content'])
        if 'description' in data:
            update_kwargs['set__description'] = data['description']
        if 'tags' in data:
            names = [n.strip() for n in (data['tags'] or []) if n and n.strip()]
            new_tags = []
            for n in names:
                t = Tag.objects(name=n).first()
                if not t:
                    t = Tag(name=n)
                    t.save()
                if t not in new_tags:
                    new_tags.append(t)
            update_kwargs['set__tags'] = new_tags
        if 'order' in data:
            update_kwargs['set__order'] = data['order']
        if 'category_id' in data:
            cat_obj = Category.objects(id=data['category_id']).first()
            if cat_obj:
                update_kwargs['set__category'] = cat_obj

        update_kwargs['set__updated_at'] = datetime.utcnow()

        if update_kwargs:
            prompt.update(**update_kwargs)
        prompt.reload()
        return doc_to_dict(prompt)
    except Exception as e:
        print(e)
        raise HTTPException(status_code=404, detail="Update failed")


@app.delete("/prompts/{prompt_id}", status_code=204)
def delete_prompt(prompt_id: str):
    try:
        Prompt.objects.get(id=prompt_id).delete()
    except:
        raise HTTPException(404, "Not found")

@app.post("/prompts/reorder")
def reorder_prompts(req: ReorderRequest):
    try:
        cat = Category.objects(id=req.category_id).first()
        if not cat:
            raise HTTPException(status_code=404, detail="分类不存在")
        id_to_index = {pid: idx for idx, pid in enumerate(req.ordered_ids)}
        items = Prompt.objects(category=cat)
        for p in items:
            pid = str(p.id)
            if pid in id_to_index:
                p.order = id_to_index[pid]
                p.updated_at = datetime.utcnow()
                p.save()
        return {"ok": True}
    except HTTPException:
        raise
    except Exception as e:
        print("排序更新失败:", e)
        raise HTTPException(status_code=400, detail="排序更新失败")

# --- Tag APIs ---
@app.get("/tags/", response_model=List[TagResponse])
def get_tags():
    tags = Tag.objects.all()
    return [{'id': str(t.id), 'name': t.name} for t in tags]

@app.post("/prompts/{prompt_id}/tags", response_model=PromptResponse)
def attach_tag(prompt_id: str, body: TagAttachRequest):
    try:
        prompt = Prompt.objects.get(id=prompt_id)
        name = (body.name or '').strip()
        if not name:
            raise HTTPException(status_code=400, detail="标签名不能为空")
        tag = Tag.objects(name=name).first()
        if not tag:
            tag = Tag(name=name)
            tag.save()
        if tag not in prompt.tags:
            prompt.tags.append(tag)
            prompt.updated_at = datetime.utcnow()
            prompt.save()
        return doc_to_dict(prompt)
    except Exception:
        raise HTTPException(status_code=404, detail="操作失败")

@app.delete("/prompts/{prompt_id}/tags/{tag_id}", response_model=PromptResponse)
def detach_tag(prompt_id: str, tag_id: str):
    try:
        prompt = Prompt.objects.get(id=prompt_id)
        tag = Tag.objects(id=tag_id).first()
        if not tag:
            raise HTTPException(status_code=404, detail="标签不存在")
        if tag in prompt.tags:
            prompt.tags.remove(tag)
            prompt.updated_at = datetime.utcnow()
            prompt.save()
        return doc_to_dict(prompt)
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=404, detail="操作失败")

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
