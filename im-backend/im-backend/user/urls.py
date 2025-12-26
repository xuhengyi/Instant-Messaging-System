from django.urls import path, include
from django.contrib import admin
import user.views as views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.startup),
    path('login', views.login),
    path('register', views.register),
    path('user_delete', views.user_delete),
    path('logout', views.logout),
    path('info', views.user_info),
    path('private', views.user_private),
    path('edit', views.user_edit),
    path('rename', views.user_rename),
]
