from django.contrib import admin
from .models import Attempt, UserAnswer

@admin.register(Attempt)
class AttemptAdmin(admin.ModelAdmin):
    list_display = ['user', 'test', 'score', 'percentage', 'submitted_at']
    list_filter = ['test', 'submitted_at']
    search_fields = ['user__email', 'test__title']
    readonly_fields = ['submitted_at']
    ordering = ['-submitted_at']

@admin.register(UserAnswer)
class UserAnswerAdmin(admin.ModelAdmin):
    list_display = ['attempt', 'question', 'selected_option', 'is_correct']
    list_filter = ['is_correct']
    search_fields = ['attempt__user__email', 'question__question_text']