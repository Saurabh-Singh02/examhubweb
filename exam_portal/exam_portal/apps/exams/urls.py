from django.urls import path
from . import views

urlpatterns = [
    # User URLs
    path('', views.dashboard_view, name='dashboard'),
    path('tests/', views.test_list_view, name='test_list'),
    path('test/<int:test_id>/take/', views.take_test_view, name='take_test'),
    path('test/<int:test_id>/submit/', views.submit_test_view, name='submit_test'),
    path('result/<int:attempt_id>/', views.test_result_view, name='test_result'),
    
    # Admin URLs
    path('admin-panel/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin-panel/tests/', views.manage_tests_view, name='manage_tests'),
    path('admin-panel/tests/create/', views.create_test_view, name='create_test'),
    path('admin-panel/tests/<int:test_id>/edit/', views.edit_test_view, name='edit_test'),
    path('admin-panel/tests/<int:test_id>/delete/', views.delete_test_view, name='delete_test'),
    
    path('admin-panel/test/<int:test_id>/sections/', views.manage_sections_view, name='manage_sections'),
    path('admin-panel/section/<int:section_id>/delete/', views.delete_section_view, name='delete_section'),
    path('admin-panel/section/<int:section_id>/edit/', views.edit_section_view, name='edit_section'),
    
    # Question management URLs
    # Option 1: Specific section questions (requires section_id)
    path('admin-panel/section/<int:section_id>/questions/', views.manage_questions_view, name='manage_questions'),
    
    # Option 2: All questions (no section_id required) - ADD THIS IF YOU WANT
    # path('admin-panel/questions/', views.manage_all_questions_view, name='manage_all_questions'),
    
    path('admin-panel/question/<int:question_id>/edit/', views.edit_question_view, name='edit_question'),
    path('admin-panel/question/<int:question_id>/delete/', views.delete_question_view, name='delete_question'),
    path('admin-panel/section/<int:section_id>/bulk-upload/', views.bulk_upload_questions_view, name='bulk_upload_questions'),
    
    path('admin-panel/users/', views.manage_users_view, name='manage_users'),
    path('admin-panel/user/<int:user_id>/toggle/', views.toggle_user_status_view, name='toggle_user_status'),
    path('admin-panel/user/<int:user_id>/delete/', views.delete_user_view, name='delete_user'),
]