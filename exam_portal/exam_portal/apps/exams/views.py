from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import JsonResponse
from django.db import transaction
from django.db.models import Avg, Count
from django.db.models.functions import TruncDate
from django.core.paginator import Paginator
from django.contrib.auth import get_user_model
from datetime import datetime, timedelta
from django.utils import timezone
import pandas as pd
import json
import os

from .models import Test, Section, Question, Option
from .forms import TestForm, SectionForm, QuestionForm, BulkQuestionUploadForm
from apps.results.models import Attempt, UserAnswer

User = get_user_model()

def is_admin(user):
    return user.is_staff or user.user_type == 'admin'

# ==================== USER VIEWS ====================

@login_required
def dashboard_view(request):
    user = request.user
    available_tests = Test.objects.filter(is_active=True).count()
    attempted_tests = user.attempts.count()
    
    recent_attempts = user.attempts.select_related('test').order_by('-submitted_at')[:5]
    
    # Calculate average score
    attempts = user.attempts.all()
    avg_score = 0
    if attempts:
        total_score = sum(a.percentage for a in attempts)
        avg_score = round(total_score / len(attempts), 1)
    
    context = {
        'available_tests': available_tests,
        'attempted_tests': attempted_tests,
        'average_score': avg_score,
        'recent_attempts': recent_attempts,
    }
    return render(request, 'exams/dashboard.html', context)

@login_required
def test_list_view(request):
    tests = Test.objects.filter(is_active=True)
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        tests = tests.filter(title__icontains=search_query)
    
    # Filter by difficulty
    difficulty = request.GET.get('difficulty', '')
    if difficulty:
        tests = tests.filter(difficulty=difficulty)
    
    # Sort
    sort_by = request.GET.get('sort', '-created_at')
    if sort_by:
        tests = tests.order_by(sort_by)
    
    # Pagination
    paginator = Paginator(tests, 9)
    page = request.GET.get('page')
    tests_page = paginator.get_page(page)
    
    context = {
        'tests': tests_page,
        'search_query': search_query,
    }
    return render(request, 'exams/test_list.html', context)

@login_required
def take_test_view(request, test_id):
    test = get_object_or_404(Test, id=test_id, is_active=True)
    
    # Check if user already attempted this test
    if request.user.attempts.filter(test=test).exists():
        messages.warning(request, 'You have already attempted this test.')
        return redirect('test_list')
    
    sections = test.sections.prefetch_related('questions__options').all()
    
    total_questions = 0
    for section in sections:
        total_questions += section.questions.filter(is_active=True).count()
    
    # Store test data in session
    request.session['test_data'] = {
        'test_id': test.id,
        'start_time': str(datetime.now()),
    }
    
    context = {
        'test': test,
        'sections': sections,
        'total_questions': total_questions,
    }
    return render(request, 'exams/take_test.html', context)

@login_required
def submit_test_view(request, test_id):
    test = get_object_or_404(Test, id=test_id)
    
    if request.method == 'POST':
        with transaction.atomic():
            # Create attempt
            attempt = Attempt.objects.create(
                user=request.user,
                test=test,
                score=0,
                total_questions=0,
                correct_answers=0,
                wrong_answers=0,
                percentage=0
            )
            
            total_score = 0
            correct_count = 0
            wrong_count = 0
            
            # Process each question
            for key, value in request.POST.items():
                if key.startswith('question_'):
                    question_id = key.replace('question_', '')
                    option_id = value
                    
                    try:
                        question = Question.objects.get(id=question_id, is_active=True)
                        selected_option = Option.objects.get(id=option_id)
                        
                        # Check if correct
                        is_correct = selected_option.is_correct
                        
                        UserAnswer.objects.create(
                            attempt=attempt,
                            question=question,
                            selected_option=selected_option,
                            is_correct=is_correct
                        )
                        
                        if is_correct:
                            total_score += question.marks
                            correct_count += 1
                        else:
                            wrong_count += 1
                    except (Question.DoesNotExist, Option.DoesNotExist):
                        continue
            
            # Update attempt
            attempt.score = total_score
            attempt.total_questions = correct_count + wrong_count
            attempt.correct_answers = correct_count
            attempt.wrong_answers = wrong_count
            attempt.percentage = round((correct_count / (correct_count + wrong_count)) * 100, 1) if (correct_count + wrong_count) > 0 else 0
            attempt.save()
            
            messages.success(request, 'Test submitted successfully!')
            return redirect('test_result', attempt_id=attempt.id)
    
    return redirect('take_test', test_id=test_id)

@login_required
def test_result_view(request, attempt_id):
    attempt = get_object_or_404(Attempt, id=attempt_id, user=request.user)
    test = attempt.test
    
    # Get all questions with answers
    questions_data = []
    section_performance = {}
    
    for section in test.sections.all():
        section_data = {
            'total': 0,
            'correct': 0,
            'percentage': 0
        }
        
        for question in section.questions.filter(is_active=True):
            user_answer = UserAnswer.objects.filter(attempt=attempt, question=question).first()
            options = question.options.all()
            
            question_data = {
                'id': question.id,
                'text': question.question_text,
                'marks': question.marks,
                'explanation': question.explanation,
                'options': [],
                'is_correct': user_answer.is_correct if user_answer else False,
                'selected_option': user_answer.selected_option.id if user_answer and user_answer.selected_option else None,
            }
            
            section_data['total'] += 1
            if user_answer and user_answer.is_correct:
                section_data['correct'] += 1
            
            for option in options:
                question_data['options'].append({
                    'id': option.id,
                    'text': option.option_text,
                    'is_correct': option.is_correct,
                    'is_selected': user_answer and user_answer.selected_option and user_answer.selected_option.id == option.id
                })
            
            questions_data.append(question_data)
        
        if section_data['total'] > 0:
            section_data['percentage'] = round((section_data['correct'] / section_data['total']) * 100, 1)
        section_performance[section.name] = section_data
    
    context = {
        'attempt': attempt,
        'test': test,
        'questions': questions_data,
        'section_performance': section_performance,
        'section_labels': json.dumps(list(section_performance.keys())),
        'section_percentages': json.dumps([data['percentage'] for data in section_performance.values()]),
        'correct_answers': attempt.correct_answers,
        'wrong_answers': attempt.wrong_answers,
    }
    return render(request, 'exams/result.html', context)

# ==================== ADMIN VIEWS ====================

@user_passes_test(is_admin)
def admin_dashboard_view(request):
    # Get recent activity (last 10 attempts)
    recent_activities = Attempt.objects.select_related('user', 'test').order_by('-submitted_at')[:10]
    
    # Get weekly activity (last 7 days)
    week_ago = timezone.now() - timedelta(days=7)
    weekly_activity = Attempt.objects.filter(
        submitted_at__gte=week_ago
    ).annotate(
        date=TruncDate('submitted_at')
    ).values('date').annotate(
        count=Count('id')
    ).order_by('date')
    
    activity_labels = [item['date'].strftime('%a') for item in weekly_activity]
    activity_data = [item['count'] for item in weekly_activity]
    
    # Get the first section for manage_questions link
    first_section = Section.objects.first()
    default_section_id = first_section.id if first_section else None
    
    context = {
        'total_tests': Test.objects.count(),
        'total_users': User.objects.count(),
        'total_questions': Question.objects.filter(is_active=True).count(),
        'total_attempts': Attempt.objects.count(),
        'recent_activities': recent_activities,
        'activity_labels': json.dumps(activity_labels),
        'activity_data': json.dumps(activity_data),
        'default_section_id': default_section_id,  # Add this for the template
    }
    return render(request, 'admin_panel/admin_dashboard.html', context)

@user_passes_test(is_admin)
def manage_tests_view(request):
    tests = Test.objects.all().order_by('-created_at')
    context = {'tests': tests}
    return render(request, 'admin_panel/manage_tests.html', context)

@user_passes_test(is_admin)
def create_test_view(request):
    if request.method == 'POST':
        form = TestForm(request.POST)
        if form.is_valid():
            test = form.save(commit=False)
            test.created_by = request.user
            test.save()
            messages.success(request, 'Test created successfully!')
            return redirect('manage_tests')
    else:
        form = TestForm()
    
    return render(request, 'admin_panel/create_test.html', {'form': form})

@user_passes_test(is_admin)
def edit_test_view(request, test_id):
    test = get_object_or_404(Test, id=test_id)
    
    if request.method == 'POST':
        form = TestForm(request.POST, instance=test)
        if form.is_valid():
            form.save()
            messages.success(request, 'Test updated successfully!')
            return redirect('manage_tests')
    else:
        form = TestForm(instance=test)
    
    return render(request, 'admin_panel/edit_test.html', {'form': form, 'test': test})

@user_passes_test(is_admin)
def delete_test_view(request, test_id):
    test = get_object_or_404(Test, id=test_id)
    
    if request.method == 'POST':
        test.delete()
        messages.success(request, 'Test deleted successfully!')
        return redirect('manage_tests')
    
    return render(request, 'admin_panel/confirm_delete.html', {'object': test})

@user_passes_test(is_admin)
def manage_sections_view(request, test_id):
    test = get_object_or_404(Test, id=test_id)
    sections = test.sections.all()
    
    if request.method == 'POST':
        form = SectionForm(request.POST)
        if form.is_valid():
            section = form.save(commit=False)
            section.test = test
            section.save()
            messages.success(request, 'Section added successfully!')
            return redirect('manage_sections', test_id=test.id)
    else:
        form = SectionForm()
    
    context = {
        'test': test,
        'sections': sections,
        'form': form,
    }
    return render(request, 'admin_panel/manage_sections.html', context)

@user_passes_test(is_admin)
def edit_section_view(request, section_id):
    section = get_object_or_404(Section, id=section_id)
    
    if request.method == 'POST':
        form = SectionForm(request.POST, instance=section)
        if form.is_valid():
            form.save()
            messages.success(request, 'Section updated successfully!')
            return redirect('manage_sections', test_id=section.test.id)
    else:
        form = SectionForm(instance=section)
    
    context = {
        'form': form,
        'section': section,
    }
    return render(request, 'admin_panel/edit_section.html', context)

@user_passes_test(is_admin)
def delete_section_view(request, section_id):
    section = get_object_or_404(Section, id=section_id)
    test_id = section.test.id
    
    if request.method == 'POST':
        section.delete()
        messages.success(request, 'Section deleted successfully!')
        return redirect('manage_sections', test_id=test_id)
    
    return render(request, 'admin_panel/confirm_delete.html', {'object': section})

@user_passes_test(is_admin)
def manage_questions_view(request, section_id):
    section = get_object_or_404(Section, id=section_id)
    questions = section.questions.filter(is_active=True)
    
    if request.method == 'POST':
        form = QuestionForm(request.POST)
        if form.is_valid():
            question = form.save(commit=False)
            question.section = section
            question.save()
            
            # Save options
            option_texts = [
                request.POST.get('option_a'),
                request.POST.get('option_b'),
                request.POST.get('option_c'),
                request.POST.get('option_d'),
            ]
            correct_answer = request.POST.get('correct_answer')
            
            for i, text in enumerate(option_texts):
                if text:
                    Option.objects.create(
                        question=question,
                        option_text=text,
                        is_correct=(str(i) == correct_answer),
                        order=i
                    )
            
            section.test.update_total_marks()
            messages.success(request, 'Question added successfully!')
            return redirect('manage_questions', section_id=section.id)
    else:
        form = QuestionForm()
    
    context = {
        'section': section,
        'questions': questions,
        'form': form,
    }
    return render(request, 'admin_panel/manage_questions.html', context)

@user_passes_test(is_admin)
def edit_question_view(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    
    if request.method == 'POST':
        form = QuestionForm(request.POST, instance=question)
        if form.is_valid():
            form.save()
            
            # Update options
            option_texts = [
                request.POST.get('option_a'),
                request.POST.get('option_b'),
                request.POST.get('option_c'),
                request.POST.get('option_d'),
            ]
            correct_answer = request.POST.get('correct_answer')
            
            options = question.options.all()
            for i, option in enumerate(options):
                if i < len(option_texts) and option_texts[i]:
                    option.option_text = option_texts[i]
                    option.is_correct = (str(i) == correct_answer)
                    option.save()
            
            question.section.test.update_total_marks()
            messages.success(request, 'Question updated successfully!')
            return redirect('manage_questions', section_id=question.section.id)
    else:
        form = QuestionForm(instance=question)
        options = question.options.all()
        correct_option = question.get_correct_option()
    
    context = {
        'form': form,
        'question': question,
        'options': options,
        'correct_option': correct_option,
    }
    return render(request, 'admin_panel/edit_question.html', context)

@user_passes_test(is_admin)
def delete_question_view(request, question_id):
    question = get_object_or_404(Question, id=question_id)
    section_id = question.section.id
    
    if request.method == 'POST':
        question.delete()
        question.section.test.update_total_marks()
        messages.success(request, 'Question deleted successfully!')
        return redirect('manage_questions', section_id=section_id)
    
    return render(request, 'admin_panel/confirm_delete.html', {'object': question})

@user_passes_test(is_admin)
def bulk_upload_questions_view(request, section_id):
    section = get_object_or_404(Section, id=section_id)
    
    if request.method == 'POST':
        form = BulkQuestionUploadForm(request.POST, request.FILES)
        if form.is_valid():
            file = request.FILES['file']
            
            try:
                # Read file
                if file.name.endswith('.csv'):
                    df = pd.read_csv(file)
                else:
                    df = pd.read_excel(file)
                
                # Validate required columns
                required_columns = ['question_text', 'option_a', 'option_b', 'option_c', 'option_d', 'correct_answer']
                missing_columns = [col for col in required_columns if col not in df.columns]
                if missing_columns:
                    messages.error(request, f'Missing columns: {", ".join(missing_columns)}')
                    return redirect('bulk_upload_questions', section_id=section.id)
                
                # Process each row
                with transaction.atomic():
                    uploaded_count = 0
                    for index, row in df.iterrows():
                        try:
                            # Skip empty rows
                            if pd.isna(row['question_text']) or str(row['question_text']).strip() == '':
                                continue
                            
                            # Create question
                            question = Question.objects.create(
                                section=section,
                                question_text=str(row['question_text']),
                                marks=int(row.get('marks', 1)) if not pd.isna(row.get('marks', 1)) else 1,
                                explanation=str(row.get('explanation', '')) if not pd.isna(row.get('explanation', '')) else '',
                                order=index
                            )
                            
                            # Create options
                            correct_answer = str(row['correct_answer']).lower().strip()
                            
                            options = [
                                {'text': str(row['option_a']) if not pd.isna(row['option_a']) else '', 'is_correct': correct_answer in ['a', '0']},
                                {'text': str(row['option_b']) if not pd.isna(row['option_b']) else '', 'is_correct': correct_answer in ['b', '1']},
                                {'text': str(row['option_c']) if not pd.isna(row['option_c']) else '', 'is_correct': correct_answer in ['c', '2']},
                                {'text': str(row['option_d']) if not pd.isna(row['option_d']) else '', 'is_correct': correct_answer in ['d', '3']},
                            ]
                            
                            for i, opt in enumerate(options):
                                if opt['text'] and opt['text'].strip():
                                    Option.objects.create(
                                        question=question,
                                        option_text=opt['text'].strip(),
                                        is_correct=opt['is_correct'],
                                        order=i
                                    )
                            
                            uploaded_count += 1
                            
                        except Exception as e:
                            print(f"Error processing row {index}: {str(e)}")
                            continue
                    
                    section.test.update_total_marks()
                    messages.success(request, f'Successfully uploaded {uploaded_count} questions!')
                    return redirect('manage_questions', section_id=section.id)
                    
            except Exception as e:
                messages.error(request, f'Error uploading file: {str(e)}')
    else:
        form = BulkQuestionUploadForm()
    
    context = {
        'section': section,
        'form': form,
    }
    return render(request, 'admin_panel/bulk_upload_questions.html', context)

@user_passes_test(is_admin)
def manage_users_view(request):
    users = User.objects.all().order_by('-date_joined')
    
    # Add attempt count for each user
    for user in users:
        user.attempt_count = user.attempts.count()
    
    context = {'users': users}
    return render(request, 'admin_panel/manage_users.html', context)

@user_passes_test(is_admin)
def toggle_user_status_view(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if user != request.user:
        user.is_active = not user.is_active
        user.save()
        status = 'activated' if user.is_active else 'deactivated'
        messages.success(request, f'User {status} successfully!')
    else:
        messages.error(request, 'You cannot change your own status.')
    return redirect('manage_users')

@user_passes_test(is_admin)
def delete_user_view(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if user != request.user:
        user.delete()
        messages.success(request, 'User deleted successfully!')
    else:
        messages.error(request, 'You cannot delete yourself.')
    return redirect('manage_users')

# ==================== API VIEWS (Optional) ====================

@login_required
def get_test_stats_api(request):
    """API endpoint for test statistics"""
    if request.method == 'GET':
        from django.db.models import Avg
        data = {
            'total_tests': Test.objects.filter(is_active=True).count(),
            'attempted_tests': request.user.attempts.count(),
            'average_score': request.user.attempts.aggregate(Avg('percentage'))['percentage__avg'] or 0,
        }
        return JsonResponse(data)

@user_passes_test(is_admin)
def get_admin_stats_api(request):
    """API endpoint for admin statistics"""
    if request.method == 'GET':
        data = {
            'total_tests': Test.objects.count(),
            'total_users': User.objects.count(),
            'total_questions': Question.objects.filter(is_active=True).count(),
            'total_attempts': Attempt.objects.count(),
            'recent_activity': list(Attempt.objects.select_related('user', 'test')
                                   .order_by('-submitted_at')[:10]
                                   .values('user__full_name', 'test__title', 'score', 'submitted_at')),
        }
        return JsonResponse(data)

# ==================== SAMPLE DATA GENERATION (Optional) ====================

@user_passes_test(is_admin)
def generate_sample_data_view(request):
    """Generate sample test data for testing"""
    if request.method == 'POST':
        try:
            from django.contrib.auth import get_user_model
            User = get_user_model()
            admin_user = User.objects.filter(is_staff=True).first()
            
            if not admin_user:
                messages.error(request, 'No admin user found. Please create a superuser first.')
                return redirect('admin_dashboard')
            
            # Create sample test
            test = Test.objects.create(
                title="Sample Test",
                description="This is a sample test generated automatically.",
                duration=30,
                difficulty="medium",
                created_by=admin_user,
                is_active=True
            )
            
            # Create sections
            section_names = ["Mathematics", "English", "Science"]
            for sec_name in section_names:
                section = Section.objects.create(
                    test=test,
                    name=sec_name,
                    description=f"{sec_name} section",
                    order=0
                )
                
                # Create questions
                for q in range(3):
                    question = Question.objects.create(
                        section=section,
                        question_text=f"Sample question {q+1} for {sec_name}?",
                        marks=1,
                        explanation="This is a sample explanation.",
                        order=q
                    )
                    
                    # Create options
                    options = [
                        {"text": "Option A", "is_correct": q == 0},
                        {"text": "Option B", "is_correct": q == 1},
                        {"text": "Option C", "is_correct": q == 2},
                        {"text": "Option D", "is_correct": False},
                    ]
                    
                    for i, opt in enumerate(options):
                        Option.objects.create(
                            question=question,
                            option_text=opt['text'],
                            is_correct=opt['is_correct'],
                            order=i
                        )
            
            test.update_total_marks()
            messages.success(request, 'Sample test generated successfully!')
            
        except Exception as e:
            messages.error(request, f'Error generating sample data: {str(e)}')
        
        return redirect('manage_tests')
    
    return render(request, 'admin_panel/generate_sample.html')