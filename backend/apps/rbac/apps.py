from django.apps import AppConfig


class RbacConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.rbac'
    verbose_name = 'Role-Based Access Control'

    # ----------------------------------------------------------------
    # INTENTIONAL DESIGN: This app has NO database models or migrations.
    #
    # KAVAN's RBAC is implemented as a permission-utility layer only.
    # Role data is stored directly on authentication.User.role (a CharField
    # with choices). Permission enforcement is done via DRF permission
    # classes in apps/rbac/permissions/decorators.py.
    #
    # This is the correct architecture for a flat, 3-persona RBAC model
    # (CUSTOMER / ADMIN / AUDITOR). There is no need for separate Role,
    # Permission, or Assignment tables at this stage.
    #
    # Phase 2+ may introduce fine-grained RBAC with database-backed
    # roles and permissions if the spec evolves to require it.
    # ----------------------------------------------------------------
