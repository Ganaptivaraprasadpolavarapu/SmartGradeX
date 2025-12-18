from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from django.contrib.auth.models import User
from .models import Exam, StudentAnswer, QuestionResult
from .text_processing import extract_text_from_pdf, evaluate_answer
import os
from django.conf import settings

class TextExtractionTest(TestCase):
    def setUp(self):
        # Create test user
        self.user = User.objects.create_user(
            username='testteacher',
            password='testpass123',
            email='teacher@test.com'
        )
        
        # Create test exam
        self.exam = Exam.objects.create(
            teacher=self.user,
            subject='Python Programming',
            num_students=2,
            roll_no_start=1,
            roll_no_end=2,
            exam_type='DESCRIPTIVE',
            descriptive_marking_scheme='1:10, 2:10, 3:10',
            mcq_marks_per_question=1.0
        )

    def test_descriptive_text_extraction(self):
        """Test the improved text extraction for descriptive answers"""
        # Get the test PDF path
        test_pdf_path = os.path.join(settings.MEDIA_ROOT, 'test_files', 'sample_answer.pdf')
        
        if os.path.exists(test_pdf_path):
            # Test text extraction
            extracted_text = extract_text_from_pdf(test_pdf_path, exam_type='DESCRIPTIVE')
            
            # Verify extraction succeeded
            self.assertIsNotNone(extracted_text)
            self.assertTrue(len(extracted_text) > 0)
            print("\nExtracted Text Sample:")
            print("="*50)
            print(extracted_text[:500])
            print("="*50)

    def test_answer_evaluation(self):
        """Test the enhanced answer evaluation system"""
        # Sample answers
        model_answer = """
        Python is a high-level, interpreted programming language. Key features include:
        1. Easy to read and write syntax
        2. Dynamic typing and binding
        3. Object-oriented programming support
        4. Large standard library
        5. Extensive third-party packages
        """
        
        good_student_answer = """
        Python is an interpreted, high-level programming language that is widely used.
        Its main features are easy syntax, dynamic typing, object-oriented programming,
        a comprehensive standard library, and many third-party packages available.
        """
        
        partial_student_answer = """
        Python is a programming language. It has easy syntax and can be used for
        many different types of programming.
        """
        
        poor_student_answer = """
        Python is used for coding. It is good for beginners.
        """
        
        # Test evaluation with different quality answers
        max_marks = 10
        good_score = evaluate_answer(good_student_answer, model_answer, max_marks)
        partial_score = evaluate_answer(partial_student_answer, model_answer, max_marks)
        poor_score = evaluate_answer(poor_student_answer, model_answer, max_marks)
        
        print("\nEvaluation Test Results:")
        print("="*50)
        print(f"Good Answer Score: {good_score:.2f}/10")
        print(f"Partial Answer Score: {partial_score:.2f}/10")
        print(f"Poor Answer Score: {poor_score:.2f}/10")
        print("="*50)
        
        # Verify scoring is reasonable
        self.assertTrue(good_score > partial_score > poor_score)
        self.assertTrue(good_score >= 7)  # Good answer should get at least 7/10
        self.assertTrue(partial_score >= 4)  # Partial answer should get at least 4/10
        self.assertTrue(poor_score < 4)  # Poor answer should get less than 4/10
