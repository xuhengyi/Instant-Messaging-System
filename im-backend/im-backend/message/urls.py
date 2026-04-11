from django.urls import path

from . import views


urlpatterns = [
    path('list', views.message_list),
    path('search', views.message_search),
    path('send', views.message_send),
    path('edit', views.message_edit),
    path('delete', views.message_delete),
    path('pull', views.message_pull),
    path('history', views.message_history),
]
