#!/usr/bin/env python
import os
import sys
import django

# Add the project root to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartgradex_project.settings')
django.setup()

from grading.models import Exam

def fix_mcq_total_marks():
    """Fix total marks for all MCQ exams"""
    mcq_exams = Exam.objects.filter(exam_type='MCQ')
    
    for exam in mcq_exams:
        old_total = exam.total_marks
        # Recalculate based on the new logic
        new_total = exam.calculate_total_marks()
        
        if old_total != new_total:
            exam.total_marks = new_total
            exam.save()
            print(f"Updated exam '{exam.subject}': {old_total} → {new_total} marks")
        else:
            print(f"Exam '{exam.subject}' already has correct total marks: {exam.total_marks}")

if __name__ == '__main__':
    fix_mcq_total_marks()
    print("MCQ total marks fixed successfully!")