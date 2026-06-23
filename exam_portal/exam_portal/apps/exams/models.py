from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class Test(models.Model):
    DIFFICULTY_CHOICES = (
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    )
    
    title = models.CharField(max_length=255)
    description = models.TextField()
    duration = models.IntegerField(help_text='Duration in minutes')
    total_marks = models.IntegerField(default=0)
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_tests')
    
    def __str__(self):
        return self.title
    
    def get_questions_count(self):
        return Question.objects.filter(section__test=self).count()
    
    def update_total_marks(self):
        total = Question.objects.filter(section__test=self).aggregate(
            models.Sum('marks')
        )['marks__sum'] or 0
        self.total_marks = total
        self.save()

class Section(models.Model):
    test = models.ForeignKey(Test, on_delete=models.CASCADE, related_name='sections')
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    order = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return f"{self.test.title} - {self.name}"
    
    def get_questions_count(self):
        return self.questions.count()

class Question(models.Model):
    section = models.ForeignKey(Section, on_delete=models.CASCADE, related_name='questions')
    question_text = models.TextField()
    marks = models.IntegerField(default=1)
    explanation = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return self.question_text[:50]
    
    def get_correct_option(self):
        return self.options.filter(is_correct=True).first()

class Option(models.Model):
    question = models.ForeignKey(Question, on_delete=models.CASCADE, related_name='options')
    option_text = models.CharField(max_length=500)
    is_correct = models.BooleanField(default=False)
    order = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['order']
    
    def __str__(self):
        return self.option_text[:50]