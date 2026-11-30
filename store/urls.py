from django.urls import path
from django.conf import settings
from django.conf.urls.static import static

from store import views

app_name="store"

urlpatterns=[
    path("", views.home, name="home"),
]