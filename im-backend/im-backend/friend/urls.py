from django.urls import path, include
from django.contrib import admin
import friend.views as views

urlpatterns = [
    # Don't copy the admin url! It will be unique 'user/admin'
    path('', views.startup),
    path('search', views.search_user),
    path('operate', views.friend),
    path('group', views.group),
    path('list', views.friend_list),
    path('requests', views.requests)
]