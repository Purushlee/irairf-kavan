from rest_framework.routers import DefaultRouter
from .views import SecurityEventViewSet

router = DefaultRouter()
router.register('security/events', SecurityEventViewSet, basename='security-event')
urlpatterns = router.urls
