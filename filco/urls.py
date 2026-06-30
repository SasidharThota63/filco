"""
URL configuration for the FilCo project.
"""
from django.urls import path, include

urlpatterns = [
    path('', include('converter.urls')),
]
