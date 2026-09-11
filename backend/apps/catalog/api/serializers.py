from rest_framework import serializers

from apps.catalog.models import CatalogCategory, CatalogItem


class CatalogCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CatalogCategory
        fields = ['id', 'name', 'slug', 'description']


class CatalogItemSerializer(serializers.ModelSerializer):
    category_details = CatalogCategorySerializer(source='category', read_only=True)
    in_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = CatalogItem
        fields = [
            'id', 'sku', 'name', 'slug', 'category', 'category_details',
            'description', 'price', 'currency', 'stock_quantity', 'in_stock',
            'is_active', 'image_url', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_price(self, value):
        if value < 0:
            raise serializers.ValidationError('Price cannot be negative.')
        return value

    def validate_stock_quantity(self, value):
        if value < 0:
            raise serializers.ValidationError('Stock quantity cannot be negative.')
        return value
