from rest_framework.routers import DefaultRouter
from .views import IncidentViewSet

router = DefaultRouter()
router.register('security/incidents', IncidentViewSet, basename='incident')
urlpatterns = router.urls
