from django.urls import path

from .views import git_smart_http

urlpatterns = [
    path("<str:owner>/<str:repo>.git/<path:suffix>", git_smart_http, name="git-smart-http"),
]