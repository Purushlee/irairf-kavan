# Catalog Permissions
# These align with the RBAC (Layer 4) permission-code convention used
# across the codebase (see apps.marketplace.permissions for reference).

PLATFORM_PERMISSIONS = [
    "catalog:create",
    "catalog:update",
    "catalog:delete",
    "catalog:manage_stock",
]

TENANT_PERMISSIONS = [
    "catalog:view",
    "catalog:search",
]
