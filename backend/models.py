from mongoengine import Document, StringField, ListField, DateTimeField, ReferenceField, IntField, PULL
from datetime import datetime


class Category(Document):
    name = StringField(required=True, unique=True, max_length=50)
    created_at = DateTimeField(default=datetime.utcnow)

    meta = {'collection': 'categories'}

class Tag(Document):
    name = StringField(required=True, unique=True, max_length=64)
    created_at = DateTimeField(default=datetime.utcnow)

    meta = {'collection': 'tags'}


class Prompt(Document):
    title = StringField(required=True, max_length=200)
    content = StringField(required=True)
    description = StringField()
    tags = ListField(ReferenceField(Tag, reverse_delete_rule=PULL))
    variables = ListField(StringField())
    order = IntField(default=0)
    # 关联分类，如果分类被删，这里设为 null (实际业务中建议设为默认分类，这里简化处理)
    category = ReferenceField(Category, reverse_delete_rule=PULL)
    created_at = DateTimeField(default=datetime.utcnow)
    updated_at = DateTimeField(default=datetime.utcnow)

    meta = {
        'collection': 'prompts',
        'ordering': ['-updated_at']
    }
