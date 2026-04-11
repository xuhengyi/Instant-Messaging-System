from django.urls import path

from . import views


urlpatterns = [
    path('list', views.conversation_list),
    path('discover', views.conversation_discover),
    path('detail', views.conversation_detail),
    path('create', views.conversation_create),
    path('update', views.conversation_update),
    path('member/add', views.conversation_add_member),
    path('member/remove', views.conversation_remove_member),
    path('preferences', views.conversation_preferences),
    path('read', views.conversation_mark_read),
    path('markread', views.conversation_mark_read),
    path('invite', views.conversation_invite),
    path('quit', views.conversation_quit),
    path('owner', views.conversation_owner),
    path('admin', views.conversation_admin),
    path('remove', views.conversation_remove),
    path('notice', views.conversation_notice),
    path('request/create', views.conversation_request_create),
    path('requests', views.conversation_requests),
    path('accept', views.conversation_accept),
    path('request/respond', views.conversation_accept),
]
