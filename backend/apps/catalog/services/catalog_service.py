from decimal import Decimal
from typing import Optional

from apps.catalog.repositories.catalog_repository import CatalogItemRepository


class CatalogService:
    def __init__(self):
        self.repo = CatalogItemRepository()

    def search(self, query: str = '', category_slug: str = '',
               min_price: Optional[Decimal] = None, max_price: Optional[Decimal] = None):
        return self.repo.search(query=query, category_slug=category_slug,
                                 min_price=min_price, max_price=max_price)

    def get_item(self, item_id: str):
        return self.repo.get_by_id(item_id)

    def create_item(self, data: dict):
        return self.repo.create(**data)

    def update_item(self, item_id: str, data: dict):
        item = self.repo.get_by_id(item_id)
        if item:
            return self.repo.update(item, **data)
        return None

    def deactivate_item(self, item_id: str):
        item = self.repo.get_by_id(item_id)
        if item:
            return self.repo.update(item, is_active=False)
        return None
