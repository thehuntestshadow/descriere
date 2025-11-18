# describer/urls.py

from django.urls import path
from . import views

urlpatterns = [
    path('', views.generate_description_view, name='generator_form'),
]