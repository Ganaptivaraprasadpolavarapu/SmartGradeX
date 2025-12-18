from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import random
import string
import json

class Notification(models.Model):
    NOTIFICATION_TYPES = [
        ('EVAL_COMPLETE', 'Evaluation Complete'),
        ('RESULT_PUBLISHED', 'Result Published'),
        ('PROGRESS_UPDATE', 'Progress Update'),
        ('SYSTEM', 'System Notification')
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=255)
    message = models.TextField()
    data = models.JSONField(null=True, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.type} - {self.title} for {self.user.username}"

    @property
    def short_message(self):
        return self.message[:100] + '...' if len(self.message) > 100 else self.message

    def mark_as_read(self):
        self.is_read = True
        self.save()

    @classmethod
    def create_notification(cls, user, type, title, message, data=None):
        notification = cls.objects.create(
            user=user,
            type=type,
            title=title,
            message=message,
            data=data
        )
        # Send real-time notification via WebSocket (will implement later)
        return notification

class UserNotificationSettings(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_settings')
    email_notifications = models.BooleanField(default=True)
    sms_notifications = models.BooleanField(default=False)
    push_notifications = models.BooleanField(default=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    
    def __str__(self):
        return f"Notification settings for {self.user.username}"

class PasswordResetCode(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)

    @classmethod
    def generate_code(cls):
        return ''.join(random.choices(string.digits, k=6))

class Exam(models.Model):
    """
    Represents a single exam, keeping all your original features and adding
    the new fields for per-question marking schemes.
    """
    STATUS_CHOICES = [
        ('PENDING', 'Pending Evaluation'),
        ('COMPLETED', 'Evaluation Completed'),
    ]
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    # --- END OF ADDITION ---

    EXAM_TYPES = [
        ('DESCRIPTIVE', 'Descriptive'),
        ('MCQ', 'Multiple Choice'),
    ]

    # --- Your Original, Working Fields ---
    teacher = models.ForeignKey(User, on_delete=models.CASCADE)
    subject = models.CharField(max_length=100)
    num_students = models.PositiveIntegerField()
    roll_no_start = models.IntegerField()
    roll_no_end = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    exam_type = models.CharField(max_length=20, choices=EXAM_TYPES, default='DESCRIPTIVE')
    answer_key_pdf = models.FileField(upload_to='answer_keys/', blank=True, null=True)
    answer_key_text = models.TextField(blank=True, null=True) # Will store the full text of the key
    keywords = models.CharField(max_length=500, blank=True, null=True, help_text="Optional: Enter comma-separated keywords.")
    mcq_answer_key = models.TextField(blank=True, null=True, help_text="For MCQs, e.g., 1:A, 2:C, 3:B")

    # --- NEW: Fields for the Per-Question Marking Scheme ---
    total_marks = models.FloatField(
        default=100.0,
        help_text="Total marks for this exam (will be calculated from marking scheme)"
    )
    descriptive_marking_scheme = models.TextField(
        blank=True, null=True, 
        help_text="e.g., 1:7, 2:7, 3:4 (QuestionNumber:MaxMarks)"
    )
    mcq_marks_per_question = models.FloatField(
        default=1.0,
        help_text="Marks awarded for each correct MCQ answer."
    )

    def __str__(self):
        return f"{self.subject} ({self.exam_type}) - by {self.teacher.username}"
    
    def calculate_total_marks(self):
        """Calculate total marks based on marking scheme"""
        if self.exam_type == 'DESCRIPTIVE' and self.descriptive_marking_scheme:
            try:
                total = 0
                for pair in self.descriptive_marking_scheme.split(','):
                    if ':' in pair:
                        marks = float(pair.split(':')[1].strip())
                        total += marks
                return total
            except (ValueError, IndexError):
                return self.total_marks
        elif self.exam_type == 'MCQ' and self.mcq_answer_key:
            # For MCQ, calculate based on actual number of questions and marks per question
            try:
                num_questions = len([q for q in self.mcq_answer_key.split(',') if ':' in q.strip()])
                return self.mcq_marks_per_question * num_questions
            except (ValueError, AttributeError):
                return self.total_marks
        return self.total_marks
    
    def save(self, *args, **kwargs):
        """Auto-calculate total marks when saving"""
        if self.descriptive_marking_scheme or (self.exam_type == 'MCQ' and self.mcq_answer_key):
            calculated_total = self.calculate_total_marks()
            if calculated_total != self.total_marks:
                self.total_marks = calculated_total
        super().save(*args, **kwargs)

class StudentAnswer(models.Model):
    """
    Represents a single student's entire submission. The 'score' field
    will now be the calculated TOTAL score.
    """
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name='student_answers')
    roll_number = models.IntegerField()
    answer_sheet_pdf = models.FileField(upload_to='student_sheets/')
    extracted_text = models.TextField(blank=True, null=True) # Full text from the PDF
    score = models.FloatField(blank=True, null=True) # This will be the TOTAL score

    # The old component fields are no longer needed, as this is handled by QuestionResult
    # but we will leave them for now to avoid breaking your existing templates if you switch back.
    semantic_component = models.FloatField(blank=True, null=True) 
    keyword_component = models.FloatField(blank=True, null=True)
    concept_component = models.FloatField(blank=True, null=True)

    def __str__(self):
        return f"Roll No: {self.roll_number} for Exam: {self.exam.subject}"

class QuestionResult(models.Model):
    """
    --- NEW MODEL ---
    This stores the result for each individual question within a student's submission.
    """
    student_answer = models.ForeignKey(StudentAnswer, on_delete=models.CASCADE, related_name='question_results')
    question_number = models.CharField(max_length=10)
    extracted_answer_text = models.TextField(blank=True, null=True) # The text for just this question
    awarded_marks = models.FloatField(blank=True, null=True)
    max_marks = models.FloatField()

    def __str__(self):
        return f"Q{self.question_number} for Roll No: {self.student_answer.roll_number}"
