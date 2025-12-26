# chat/urls.py
from django.urls import path

from . import views


urlpatterns = [
    path('send', views.message_send),
    path('pull', views.message_pull),
    path('history', views.message_history)
]