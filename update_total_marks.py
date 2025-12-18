#!/usr/bin/env python
import os
import sys
import django

# Add the project directory to the Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smartgradex_project.settings')
django.setup()

from grading.models import Exam

def update_exam_total_marks():
    """Update total_marks for all existing exams based on their marking schemes"""
    exams = Exam.objects.all()
    
    for exam in exams:
        print(f"Processing exam: {exam.subject} (ID: {exam.id})")
        print(f"  Current total_marks: {exam.total_marks}")
        print(f"  Marking scheme: {exam.descriptive_marking_scheme}")
        
        if exam.descriptive_marking_scheme:
            try:
                total = 0
                pairs = exam.descriptive_marking_scheme.split(',')
                for pair in pairs:
                    if ':' in pair:
                        parts = pair.strip().split(':')
                        if len(parts) == 2:
                            marks = float(parts[1].strip())
                            total += marks
                
                if total > 0:
                    exam.total_marks = total
                    exam.save()
                    print(f"  Updated total_marks to: {total}")
                else:
                    print(f"  No valid marks found, keeping default: {exam.total_marks}")
            except Exception as e:
                print(f"  Error processing marking scheme: {e}")
        else:
            print(f"  No marking scheme found, keeping default: {exam.total_marks}")
        
        print("---")

if __name__ == "__main__":
    update_exam_total_marks()
    print("Total marks update complete!")