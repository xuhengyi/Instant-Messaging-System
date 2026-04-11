from django.urls import path

import friend.views as views


urlpatterns = [
    path('', views.startup),
    path('list', views.legacy_friend_list),
    path('requests', views.requests),
    path('request/send', views.request_send),
    path('request/respond', views.request_respond),
    path('update', views.contact_update),
    path('search', views.search_user),
    path('operate', views.friend_operate),
    path('group', views.group),
]
