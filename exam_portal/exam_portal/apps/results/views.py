from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Avg, Count, Q
from django.core.paginator import Paginator
from .models import Attempt, UserAnswer
from apps.exams.models import Test

@login_required
def test_history_view(request):
    attempts = request.user.attempts.select_related('test').all()
    
    # Pagination
    paginator = Paginator(attempts, 10)
    page = request.GET.get('page')
    attempts_page = paginator.get_page(page)
    
    context = {
        'attempts': attempts_page,
    }
    return render(request, 'exams/test_history.html', context)

@user_passes_test(lambda u: u.is_staff or u.user_type == 'admin')
def view_all_results_view(request):
    attempts = Attempt.objects.select_related('user', 'test').all().order_by('-submitted_at')
    
    # Filters
    test_id = request.GET.get('test')
    if test_id:
        attempts = attempts.filter(test_id=test_id)
    
    user_search = request.GET.get('user')
    if user_search:
        attempts = attempts.filter(user__email__icontains=user_search)
    
    # Statistics
    total_attempts = attempts.count()
    avg_score = attempts.aggregate(Avg('percentage'))['percentage__avg'] or 0
    passed = attempts.filter(percentage__gte=40).count()
    
    # Pagination
    paginator = Paginator(attempts, 20)
    page = request.GET.get('page')
    attempts_page = paginator.get_page(page)
    
    context = {
        'attempts': attempts_page,
        'tests': Test.objects.all(),
        'total_attempts': total_attempts,
        'avg_score': round(avg_score, 1),
        'passed': passed,
        'failed': total_attempts - passed,
    }
    return render(request, 'admin_panel/view_results.html', context)