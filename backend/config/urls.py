from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "במה — ניהול הפלטפורמה"
admin.site.site_title = "במה"
admin.site.index_title = "לוח בקרה"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("core.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
