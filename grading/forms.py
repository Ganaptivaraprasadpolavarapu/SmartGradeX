from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import UserCreationForm, PasswordResetForm, SetPasswordForm
from django.contrib.auth.models import User
from .models import Exam

class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=30, required=True)
    last_name = forms.CharField(max_length=30, required=True)

    class Meta:
        model = User
        fields = ("username", "email", "first_name", "last_name", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add form-control class and placeholder attributes for form-floating
        self.fields['first_name'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'First Name',
            'autocomplete': 'given-name'
        })
        self.fields['last_name'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Last Name',
            'autocomplete': 'family-name'
        })
        self.fields['username'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Username',
            'autocomplete': 'username'
        })
        self.fields['email'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Email Address',
            'autocomplete': 'email'
        })
        self.fields['password1'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Password',
            'autocomplete': 'new-password'
        })
        self.fields['password2'].widget.attrs.update({
            'class': 'form-control',
            'placeholder': 'Confirm Password',
            'autocomplete': 'new-password'
        })

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        if commit:
            user.save()
        return user

class CustomPasswordResetForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].widget.attrs.update({'class': 'form-control'})

class VerificationCodeForm(forms.Form):
    code = forms.CharField(
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': 'Enter 6-digit code',
        })
    )

    def clean_code(self):
        code = self.cleaned_data.get('code')
        if not code.isdigit():
            raise forms.ValidationError('Code must contain only numbers.')
        return code

class SetNewPasswordForm(SetPasswordForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['new_password1'].widget.attrs.update({'class': 'form-control'})
        self.fields['new_password2'].widget.attrs.update({'class': 'form-control'})

class LoginForm(forms.Form):
    username = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Username',
            'autocomplete': 'username'
        })
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Password',
            'autocomplete': 'current-password'
        })
    )
    remember_me = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input'
        })
    )

    def clean(self):
        cleaned_data = super().clean()
        username = cleaned_data.get('username')
        password = cleaned_data.get('password')
        
        if username and password:
            user = authenticate(username=username, password=password)
            if user is None:
                raise forms.ValidationError('Invalid username or password.')
            elif not user.is_active:
                raise forms.ValidationError('This account is inactive.')
            
        return cleaned_data

class ExamCreationForm(forms.ModelForm):
    class Meta:
        model = Exam
        fields = [
            'subject', 'num_students', 'roll_no_start', 'roll_no_end',
            'exam_type', 'answer_key_pdf', 'mcq_answer_key',
            'descriptive_marking_scheme', 'mcq_marks_per_question', 'total_marks'
        ]
        widgets = {
            'subject': forms.TextInput(attrs={'class': 'form-control'}),
            'num_students': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'roll_no_start': forms.NumberInput(attrs={'class': 'form-control'}),
            'roll_no_end': forms.NumberInput(attrs={'class': 'form-control'}),
            'exam_type': forms.Select(attrs={'class': 'form-control'}),
            'answer_key_pdf': forms.FileInput(attrs={'class': 'form-control'}),
            'mcq_answer_key': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'descriptive_marking_scheme': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 1:7, 2:7, 3:4, 4:4'}),
            'mcq_marks_per_question': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.5'}),
            'total_marks': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.5', 'readonly': True, 'placeholder': 'Auto-calculated from marking scheme'})
        }

    def clean(self):
        cleaned_data = super().clean()
        exam_type = cleaned_data.get('exam_type')
        answer_key_pdf = cleaned_data.get('answer_key_pdf')
        mcq_answer_key = cleaned_data.get('mcq_answer_key')
        descriptive_marking_scheme = cleaned_data.get('descriptive_marking_scheme')
        roll_no_start = cleaned_data.get('roll_no_start')
        roll_no_end = cleaned_data.get('roll_no_end')
        num_students = cleaned_data.get('num_students')

        # Validate roll number range
        if roll_no_start and roll_no_end and num_students:
            if roll_no_end < roll_no_start:
                raise forms.ValidationError('End roll number must be greater than start roll number.')
            if (roll_no_end - roll_no_start + 1) != num_students:
                raise forms.ValidationError('Number of students does not match the roll number range.')

        # Validate exam type specific fields
        if exam_type == 'DESCRIPTIVE':
            if not answer_key_pdf:
                raise forms.ValidationError('Answer key PDF is required for descriptive exams.')
            if not descriptive_marking_scheme:
                raise forms.ValidationError('Marking scheme is required for descriptive exams.')
            
            # Validate marking scheme format
            try:
                scheme_parts = descriptive_marking_scheme.split(',')
                for part in scheme_parts:
                    q_num, marks = part.strip().split(':')
                    if not q_num.isdigit() or not float(marks) > 0:
                        raise ValueError
            except ValueError:
                raise forms.ValidationError('Invalid marking scheme format. Use format like "1:7, 2:7, 3:4"')
                
        elif exam_type == 'MCQ':
            if not mcq_answer_key:
                raise forms.ValidationError('Answer key is required for MCQ exams.')
            
            # Validate MCQ answer key format
            try:
                answers = mcq_answer_key.split(',')
                for answer in answers:
                    q_num, option = answer.strip().split(':')
                    if not q_num.isdigit() or not option.strip().upper() in ['A', 'B', 'C', 'D']:
                        raise ValueError
            except ValueError:
                raise forms.ValidationError('Invalid MCQ answer key format. Use format like "1:A, 2:C, 3:B"')

        return cleaned_data