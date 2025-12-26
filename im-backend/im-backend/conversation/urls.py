# conversation/urls.py
from django.urls import path

from . import views


urlpatterns = [
    path('create', views.conversation_create),
    path('join', views.conversation_join),
    path('list', views.conversation_list)
]