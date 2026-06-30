"""
URL configuration for the converter app.
"""
from django.urls import path

from . import views

app_name = 'converter'

urlpatterns = [
    path('', views.index, name='index'),
    path('upload/', views.upload, name='upload'),
    path('convert/', views.convert_file, name='convert'),
]
