#!/usr/bin/env python
import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartgradex_project.settings')
django.setup()

from grading.models import Exam

def update_mcq_exam_totals():
    """Update total marks for all MCQ exams based on actual question count"""
    mcq_exams = Exam.objects.filter(exam_type='MCQ')
    
    print(f"Found {mcq_exams.count()} MCQ exams to update...")
    
    for exam in mcq_exams:
        old_total = exam.total_marks
        
        # Recalculate using the fixed method
        exam.total_marks = exam.calculate_total_marks()
        exam.save()
        
        print(f"Exam '{exam.subject}' (ID: {exam.id}): {old_total} → {exam.total_marks} marks")
    
    print("✅ MCQ exam totals updated successfully!")

if __name__ == '__main__':
    update_mcq_exam_totals()