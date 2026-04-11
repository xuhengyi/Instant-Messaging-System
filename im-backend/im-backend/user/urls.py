from django.urls import path

import user.views as views


urlpatterns = [
    path('', views.startup),
    path('login', views.login),
    path('register', views.register),
    path('profile', views.profile),
    path('profile/update', views.profile_update),
    path('directory', views.directory),
    path('info', views.user_info),
    path('private', views.user_private),
    path('edit', views.user_edit),
    path('rename', views.user_rename),
    path('logout', views.logout),
    path('user_delete', views.user_delete),
]
