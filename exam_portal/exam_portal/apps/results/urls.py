from django.urls import path
from . import views

urlpatterns = [
    path('history/', views.test_history_view, name='test_history'),
    path('admin-panel/results/', views.view_all_results_view, name='view_all_results'),
]