from django.contrib import admin
from .models import Exam, StudentAnswer, QuestionResult

# Register your models here.
admin.site.register(Exam)
admin.site.register(StudentAnswer)
admin.site.register(QuestionResult)