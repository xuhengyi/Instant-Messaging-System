from django.contrib import admin
from django.urls import path, include

from common.http import success
from common.metrics import snapshot_metrics


def health(_request):
    return success({"service": "enterprise-im-backend"})


def ready(_request):
    return success(
        {
            "service": "enterprise-im-backend",
            "wsPath": "/ws/",
            "readiness": "ready",
        }
    )


def metrics(_request):
    return success({"metrics": snapshot_metrics()})


urlpatterns = [
    path('', health),
    path('health/', health),
    path('ready/', ready),
    path('metrics/', metrics),
    path('admin/', admin.site.urls),
    path('user/', include('user.urls')),
    path('friend/', include('friend.urls')),
    path('message/', include('message.urls')),
    path('conversation/', include('conversation.urls')),
]
