from django import forms
from .models import Test, Section, Question, Option

class TestForm(forms.ModelForm):
    class Meta:
        model = Test
        fields = ['title', 'description', 'duration', 'difficulty', 'is_active']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg'}),
            'description': forms.Textarea(attrs={'class': 'w-full px-3 py-2 border rounded-lg', 'rows': 4}),
            'duration': forms.NumberInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg'}),
            'difficulty': forms.Select(attrs={'class': 'w-full px-3 py-2 border rounded-lg'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'h-4 w-4 text-blue-600'}),
        }

class SectionForm(forms.ModelForm):
    class Meta:
        model = Section
        fields = ['name', 'description', 'order']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg'}),
            'description': forms.Textarea(attrs={'class': 'w-full px-3 py-2 border rounded-lg', 'rows': 3}),
            'order': forms.NumberInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg'}),
        }

class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ['question_text', 'marks', 'explanation', 'order']
        widgets = {
            'question_text': forms.Textarea(attrs={'class': 'w-full px-3 py-2 border rounded-lg', 'rows': 3}),
            'marks': forms.NumberInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg'}),
            'explanation': forms.Textarea(attrs={'class': 'w-full px-3 py-2 border rounded-lg', 'rows': 3}),
            'order': forms.NumberInput(attrs={'class': 'w-full px-3 py-2 border rounded-lg'}),
        }

class BulkQuestionUploadForm(forms.Form):
    file = forms.FileField(
        label='Upload Excel/CSV File',
        help_text='File should have columns: question_text, marks, option_a, option_b, option_c, option_d, correct_answer, explanation'
    )