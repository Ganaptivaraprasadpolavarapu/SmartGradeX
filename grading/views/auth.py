from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from django.urls import reverse_lazy
from django.contrib.auth.views import (
    PasswordResetView, PasswordResetDoneView,
    PasswordResetConfirmView, PasswordResetCompleteView
)
from django.utils import timezone
from datetime import timedelta
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from ..forms import (
    CustomUserCreationForm, CustomPasswordResetForm, LoginForm, 
    ExamCreationForm, VerificationCodeForm, SetNewPasswordForm
)
from ..models import Exam, StudentAnswer, QuestionResult, PasswordResetCode
import os
from django.conf import settings
import traceback
import re
import unicodedata
import pandas as pd

def register_view(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, 'Registration successful! Please login to continue.')
            return redirect('login')
        else:
            messages.error(request, 'Registration failed. Please correct the errors.')
    else:
        form = CustomUserCreationForm()
    return render(request, 'grading/register.html', {'form': form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            user = authenticate(
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password']
            )
            if user is not None:
                login(request, user)
                
                # Handle remember me functionality
                if not form.cleaned_data.get('remember_me', False):
                    request.session.set_expiry(0)
                
                # Set a welcome message
                name = user.get_full_name() or user.username
                messages.success(request, f'Welcome back, {name}!')
                
                # Redirect to next page if specified, otherwise dashboard
                next_page = request.GET.get('next')
                if next_page and next_page.startswith('/'):
                    return redirect(next_page)
                return redirect('dashboard')
    else:
        form = LoginForm()
    
    return render(request, 'grading/login.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('login')

@login_required
def profile_view(request):
    from django.db.models import Sum
    
    # Calculate user statistics
    user_exams = Exam.objects.filter(teacher=request.user)
    total_exams = user_exams.count()
    
    # Calculate total students across all user's exams
    total_students = 0
    for exam in user_exams:
        students_count = StudentAnswer.objects.filter(exam=exam).values('roll_number').distinct().count()
        total_students += students_count
    
    # Calculate dynamic time saved
    # Assumptions:
    # - Manual grading takes about 10-15 minutes per student on average
    # - AI grading takes about 1-2 minutes per student
    # - Time saved = (manual_time - ai_time) * total_students
    if total_students > 0:
        manual_time_per_student = 12  # minutes (average)
        ai_time_per_student = 1.5    # minutes
        time_saved_minutes = (manual_time_per_student - ai_time_per_student) * total_students
        time_saved_hours = round(time_saved_minutes / 60, 1)
    else:
        time_saved_hours = 0
    
    context = {
        'user': request.user,
        'total_exams': total_exams,
        'total_students': total_students,
        'time_saved': time_saved_hours
    }
    
    return render(request, 'grading/profile.html', context)

@login_required
def create_exam(request):
    if request.method == 'POST':
        form = ExamCreationForm(request.POST, request.FILES)
        if form.is_valid():
            exam = form.save(commit=False)
            exam.teacher = request.user
            exam.save()
            
            messages.success(request, 'Exam created successfully!')
            return redirect('dashboard')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ExamCreationForm()
    
    return render(request, 'grading/create_exam.html', {'form': form})

def send_verification_code(request):
    if request.method == 'POST':
        form = CustomPasswordResetForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            try:
                user = get_user_model().objects.get(email=email)
                
                # Generate and save verification code
                code = PasswordResetCode.generate_code()
                PasswordResetCode.objects.create(
                    user=user,
                    code=code
                )
                
                # Send email with verification code
                context = {
                    'user': user,
                    'code': code
                }
                html_message = render_to_string('grading/password_reset_email.html', context)
                plain_message = strip_tags(html_message)
                
                send_mail(
                    'Password Reset Verification Code - SmartGradeX',
                    plain_message,
                    None,  # Use DEFAULT_FROM_EMAIL from settings
                    [user.email],
                    html_message=html_message,
                    fail_silently=False,
                )
                
                # Store email in session for verification
                request.session['reset_email'] = email
                messages.success(request, 'Verification code has been sent to your email.')
                return redirect('verify_code')
                
            except get_user_model().DoesNotExist:
                messages.error(request, 'No user found with this email address.')
    else:
        form = CustomPasswordResetForm()
    
    return render(request, 'grading/password_reset.html', {'form': form})

def verify_code(request):
    email = request.session.get('reset_email')
    if not email:
        messages.error(request, 'Please request a verification code first.')
        return redirect('password_reset')
    
    if request.method == 'POST':
        form = VerificationCodeForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']
            user = get_user_model().objects.get(email=email)
            
            # Check if code exists and is valid
            reset_code = PasswordResetCode.objects.filter(
                user=user,
                code=code,
                is_used=False,
                created_at__gte=timezone.now() - timedelta(minutes=15)
            ).first()
            
            if reset_code:
                reset_code.is_used = True
                reset_code.save()
                request.session['reset_user_id'] = user.id
                return redirect('set_new_password')
            else:
                messages.error(request, 'Invalid or expired code.')
    else:
        form = VerificationCodeForm()
    
    return render(request, 'grading/verify_code.html', {'form': form})

def set_new_password(request):
    user_id = request.session.get('reset_user_id')
    if not user_id:
        messages.error(request, 'Password reset session expired.')
        return redirect('password_reset')
    
    user = get_user_model().objects.get(id=user_id)
    if request.method == 'POST':
        form = SetNewPasswordForm(user, request.POST)
        if form.is_valid():
            form.save()
            # Clear session data
            del request.session['reset_user_id']
            if 'reset_email' in request.session:
                del request.session['reset_email']
            
            messages.success(request, 'Your password has been changed successfully.')
            return redirect('login')
    else:
        form = SetNewPasswordForm(user)
    
    return render(request, 'grading/password_reset_confirm.html', {'form': form})

class CustomPasswordResetDoneView(PasswordResetDoneView):
    template_name = 'grading/password_reset_done.html'

class CustomPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = 'grading/password_reset_confirm.html'
    success_url = reverse_lazy('password_reset_complete')

class CustomPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = 'grading/password_reset_complete.html'

# --- Libraries ---
import pytesseract
from pdf2image import convert_from_path, exceptions
from PIL import Image
from ..text_processing import evaluate_answer

# --- HELPER FUNCTIONS ---

def extract_text_from_descriptive_pdf(pdf_path):
    """
    Text extractor for DESCRIPTIVE exams. Uses a robust OCR mode for
    complex page layouts with paragraphs and headings.
    """
    try:
        images = convert_from_path(pdf_path)
        full_text = ""
        for pil_image in images:
            config = r'--oem 3 --psm 3'
            full_text += pytesseract.image_to_string(pil_image, config=config) + "\n"
        return full_text
    except exceptions.PDFInfoNotInstalledError:
        return "Error: 'Poppler' is not installed. Please install it and add to PATH."
    except Exception as e:
        traceback.print_exc()
        return f"Error: Could not process PDF. Details: {e}"

def extract_text_from_mcq_pdf(pdf_path):
    """
    Specialized text extractor for MCQ exams.
    Cleans OCR output, fixes common misreads, and robustly splits
    multiple answers on the same line into separate lines.
    """
    try:
        OCR_FIX_MAP = { "¢": "c", "©": "c", "€": "c", "§": "s" }

        images = convert_from_path(pdf_path)
        full_text = ""
        for i, pil_image in enumerate(images):
            gray_image = pil_image.convert('L')
            config = r'--oem 3 --psm 6'
            ocr_text = pytesseract.image_to_string(gray_image, config=config)

            # --- FINAL FIX: Pre-clean common number recognition errors ---
            ocr_text = ocr_text.replace('ll.', '11.')
            ocr_text = ocr_text.replace('l.', '1.')
            ocr_text = ocr_text.replace('%', '9')
            # --- END OF FINAL FIX ---

            ocr_text = unicodedata.normalize("NFKC", ocr_text)

            for wrong, correct in OCR_FIX_MAP.items():
                ocr_text = ocr_text.replace(wrong, correct)

            ocr_text = re.sub(r'[^\S\r\n]+', ' ', ocr_text)
            ocr_text = re.sub(r'(\s+)(?=\b\d{1,2}\b\s*[:.])', r'\n', ocr_text)

            lines = [line.strip() for line in ocr_text.splitlines() if line.strip()]
            full_text += "\n".join(lines) + "\n"

        return full_text

    except exceptions.PDFInfoNotInstalledError:
        return "Error: 'Poppler' is not installed. Please install it and add to PATH."
    except Exception as e:
        traceback.print_exc()
        return f"Error: Could not process PDF. Details: {e}"


def parse_descriptive_answers(answer_sheet_text, total_questions):
    """
    Parses descriptive answers using the "Number.Question" format.
    """
    question_pattern = re.compile(
        r'^\s*(\d+)\.\s*Question',
        re.MULTILINE | re.IGNORECASE
    )
    
    matches = sorted(list(question_pattern.finditer(answer_sheet_text)), key=lambda m: m.start())
    extracted_answers = {}
    for i, match in enumerate(matches):
        try:
            q_num = int(match.group(1))
            start_pos = match.end()
            end_pos = matches[i + 1].start() if i + 1 < len(matches) else len(answer_sheet_text)
            answer_text = re.sub(r'^[:\s]*', '', answer_sheet_text[start_pos:end_pos]).strip()
            if q_num not in extracted_answers:
                extracted_answers[q_num] = answer_text
        except (ValueError, IndexError):
            continue
    results = []
    for i in range(1, total_questions + 1):
        results.append({
            'question_number': i,
            'answer_text': extracted_answers.get(i, "")
        })
    return results

def parse_mcq_answers(answer_sheet_text):
    """
    Parses MCQ answers from OCR text using a robust single-pass regex.
    It looks for a number at the beginning of a line.
    """
    answers = {}
    pattern = re.compile(r'^\s*(\d{1,2})\s*[.\-:\)]?\s*([a-zA-Z])', re.MULTILINE)
    
    for match in pattern.finditer(answer_sheet_text):
        try:
            q_num = int(match.group(1))
            choice = match.group(2).lower()

            if choice == "o": choice = "a"
            elif choice in ["e", "¢", "©", "€"]: choice = "c"
            
            if choice in ['a', 'b', 'c', 'd']:
                answers[q_num] = choice
                
        except (ValueError, IndexError):
            continue
            
    return answers


# --- MAIN VIEWS (No changes below this line) ---

@login_required
def dashboard_view(request):
    """Main dashboard with welcome and action buttons."""
    exams = Exam.objects.filter(teacher=request.user).order_by('-created_at')
    total_students = sum(exam.num_students for exam in exams)
    
    # Calculate dynamic time saved percentage
    if total_students > 0:
        manual_time_per_student = 12  # minutes (average)
        ai_time_per_student = 1.5    # minutes
        time_saved_percentage = round(((manual_time_per_student - ai_time_per_student) / manual_time_per_student) * 100)
    else:
        time_saved_percentage = 87  # Default percentage when no data
    
    return render(request, 'grading/main_dashboard.html', {
        'exams': exams,
        'total_students': total_students,
        'time_saved_percentage': time_saved_percentage
    })

@login_required
def my_exams_view(request):
    """Display list of user's exams."""
    exams = Exam.objects.filter(teacher=request.user).order_by('-created_at')
    return render(request, 'grading/my_exams.html', {'exams': exams})

@login_required
def create_exam(request):
    """Handles the creation of a new exam."""
    if request.method == 'POST':
        exam = Exam.objects.create(
            teacher=request.user,
            subject=request.POST.get('subject'),
            num_students=request.POST.get('num_students'),
            roll_no_start=request.POST.get('roll_no_start'),
            roll_no_end=request.POST.get('roll_no_end'),
            exam_type=request.POST.get('exam_type'),
            descriptive_marking_scheme=request.POST.get('descriptive_marking_scheme'),
            mcq_marks_per_question=request.POST.get('mcq_marks_per_question', 1.0),
            answer_key_pdf=request.FILES.get('answer_key_pdf'),
            mcq_answer_key=request.POST.get('mcq_answer_key')
        )
        return redirect('upload_answers', exam_id=exam.id)
    
    form = ExamCreationForm()
    return render(request, 'grading/create_exam.html', {'form': form})

@login_required
def upload_answers_view(request, exam_id):
    """Handles the uploading of multiple student answer sheets."""
    exam = get_object_or_404(Exam, id=exam_id)
    if request.method == 'POST':
        for roll_number_str in request.POST.getlist('roll_numbers'):
            pdf_file = request.FILES.get(f'file_{roll_number_str}')
            if pdf_file:
                StudentAnswer.objects.update_or_create(
                    exam=exam,
                    roll_number=int(roll_number_str),
                    defaults={'answer_sheet_pdf': pdf_file}
                )
        return redirect('process_exam', exam_id=exam.id)
    roll_numbers = range(exam.roll_no_start, exam.roll_no_end + 1)
    return render(request, 'grading/upload_answers.html', {'exam': exam, 'roll_numbers': roll_numbers})

@login_required
def process_exam_view(request, exam_id):
    """Shows the button to start the main evaluation process."""
    exam = get_object_or_404(Exam, id=exam_id)
    return render(request, 'grading/process_exam.html', {'exam': exam})

@login_required
def evaluate_exam_view(request, exam_id):
    """
    Acts as a router, calling the correct evaluation function
    based on the exam type.
    """
    exam = get_object_or_404(Exam, id=exam_id)

    if exam.exam_type == 'DESCRIPTIVE':
        evaluate_descriptive_exam(exam)
    elif exam.exam_type == 'MCQ':
        evaluate_mcq_exam(exam)
    
    # Mark exam as completed
    exam.status = 'COMPLETED'
    exam.save()
    
    # Send email notification with results
    from ..email_notifications import send_evaluation_complete_email
    try:
        print(f"📧 Attempting to send email to: {exam.teacher.email}")
        email_sent = send_evaluation_complete_email(exam)
        if email_sent:
            messages.success(request, f'✅ Evaluation completed! Results have been emailed to {exam.teacher.email}')
            print(f"✅ Email sent successfully to {exam.teacher.email}")
        else:
            messages.warning(request, f'⚠️ Evaluation completed but email could not be sent. Check server logs.')
            print(f"❌ Email sending failed - send_evaluation_complete_email returned False")
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        messages.error(request, f'❌ Evaluation completed but email failed: {str(e)}')
        print(f"❌ Email sending error: {str(e)}")
        print(f"Error details:\n{error_details}")

    return redirect('results', exam_id=exam.id)

# Add this entire new function to grading/views.py

@login_required
def exam_router_view(request, exam_id):
    """
    Checks the exam status and redirects to the correct page.
    """
    exam = get_object_or_404(Exam, id=exam_id)
    if exam.status == 'COMPLETED':
        # If evaluation is done, go to the results page
        return redirect('results', exam_id=exam.id)
    else:
        # If not done, go to the page with the "Start Evaluation" button
        return redirect('process_exam', exam_id=exam.id)
    

def evaluate_descriptive_exam(exam):
    """Handles the evaluation logic for descriptive exams."""
    marking_scheme = {}
    scheme_pattern = re.compile(r'(\d+)\s*[:.]\s*(\d+\.?\d*)')
    for q_num, marks in scheme_pattern.findall(exam.descriptive_marking_scheme):
        marking_scheme[int(q_num)] = float(marks)

    total_exam_questions = max(marking_scheme.keys()) if marking_scheme else 0
    
    model_answers = {}
    if exam.answer_key_pdf:
        key_text = extract_text_from_descriptive_pdf(exam.answer_key_pdf.path)
        model_answers_list = parse_descriptive_answers(key_text, total_exam_questions)
        model_answers = {item['question_number']: item['answer_text'] for item in model_answers_list if item['answer_text']}

    for submission in exam.student_answers.all():
        submission.extracted_text = extract_text_from_descriptive_pdf(submission.answer_sheet_pdf.path)
        processed_results = parse_descriptive_answers(submission.extracted_text, total_exam_questions)
        total_score = 0
        submission.question_results.all().delete()

        for result in processed_results:
            q_num = result['question_number']
            student_ans = result['answer_text']
            max_marks = marking_scheme.get(q_num, 0)
            model_ans = model_answers.get(q_num, "")
            awarded_marks = evaluate_answer(student_ans, model_ans, max_marks)
            
            QuestionResult.objects.create(
                student_answer=submission, question_number=q_num,
                extracted_answer_text=student_ans[:150], awarded_marks=awarded_marks, max_marks=max_marks
            )
            total_score += awarded_marks
        submission.score = total_score
        submission.save()

def evaluate_mcq_exam(exam):
    """Handles the evaluation logic for MCQ exams."""
    answer_key = {int(q.strip()): a.strip().lower()
                  for q, a in (item.split(':') for item in exam.mcq_answer_key.split(',') if ':' in item)}

    print("\n" + "="*50)
    print(f"STARTING MCQ EVALUATION FOR EXAM: {exam.subject} (ID: {exam.id})")
    print(f"OFFICIAL ANSWER KEY: {answer_key}")
    print("="*50 + "\n")

    for submission in exam.student_answers.all():
        submission.extracted_text = extract_text_from_mcq_pdf(submission.answer_sheet_pdf.path)
        student_answers = parse_mcq_answers(submission.extracted_text)

        print(f"--- Processing Roll Number: {submission.roll_number} ---")
        print(f"Extracted Student Answers: {student_answers}")

        total_score = 0
        submission.question_results.all().delete()

        for q_num in sorted(answer_key.keys()):
            correct_ans = answer_key.get(q_num)
            student_ans = student_answers.get(q_num, "")
            awarded_marks = exam.mcq_marks_per_question if student_ans == correct_ans else 0

            status = "CORRECT" if awarded_marks > 0 else "INCORRECT"
            print(f"   Q{q_num}: Key='{correct_ans}', Student='{student_ans}' -> {status}")

            QuestionResult.objects.create(
                student_answer=submission,
                question_number=q_num,
                extracted_answer_text=student_ans,
                awarded_marks=awarded_marks,
                max_marks=exam.mcq_marks_per_question
            )
            total_score += awarded_marks

        submission.score = total_score
        submission.save()
        print(f"--- Total Score for Roll {submission.roll_number}: {total_score} ---\n")

    print("="*50)
    print("MCQ EVALUATION COMPLETE")
    print("="*50 + "\n")

@login_required
def results_view(request, exam_id):
    """Displays the final, detailed results for all students."""
    exam = get_object_or_404(Exam, id=exam_id)
    submissions = exam.student_answers.all().order_by('roll_number')
    
    # Calculate statistics
    total_students = submissions.count()
    total_marks = exam.total_marks
    
    if total_students > 0:
        scores = [submission.score for submission in submissions if submission.score is not None]
        print(f"DEBUG - Scores array: {scores}")
        if scores:
            average_score = sum(scores) / len(scores)
            highest_score = max(scores)
            average_percentage = (average_score / total_marks) * 100 if total_marks > 0 else 0
            highest_percentage = (highest_score / total_marks) * 100 if total_marks > 0 else 0
        else:
            average_score = 0
            highest_score = 0
            average_percentage = 0
            highest_percentage = 0
    else:
        average_score = 0
        highest_score = 0
        average_percentage = 0
        highest_percentage = 0
    
    context = {
        'exam': exam,
        'submissions': submissions,
        'total_students': total_students,
        'total_marks': total_marks,
        'average_score': average_score,
        'highest_score': highest_score,
        'average_percentage': average_percentage,
        'highest_percentage': highest_percentage,
    }
    
    # Debug print to check values
    print(f"DEBUG - Exam total_marks: {exam.total_marks}")
    print(f"DEBUG - Context total_marks: {total_marks}")
    print(f"DEBUG - Average score: {average_score}")
    print(f"DEBUG - Highest score: {highest_score}")
    print(f"DEBUG - Average percentage: {average_percentage}")
    print(f"DEBUG - Highest percentage: {highest_percentage}")
    
    return render(request, 'grading/results.html', context)

def home_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return redirect('login')

@login_required
def export_results_to_excel(request, exam_id):
    """
    Fetches exam results, formats them, and returns them as an
    Excel file download.
    """
    exam = get_object_or_404(Exam, id=exam_id)
    submissions = exam.student_answers.all().order_by('roll_number')

    # 1. Prepare the data in a flat list
    data_for_excel = []
    # Get all unique question numbers for the header
    question_numbers = sorted(
        list(QuestionResult.objects.filter(student_answer__exam=exam)
             .values_list('question_number', flat=True).distinct()),
        key=int
    )

    for submission in submissions:
        row_data = {
            'Roll Number': submission.roll_number,
            'Total Score': submission.score
        }
        # Initialize all question marks to 0 for this student
        for q_num in question_numbers:
            row_data[f'Q{q_num} Marks'] = 0

        # Fill in the marks for the questions the student answered
        for result in submission.question_results.all():
            row_data[f'Q{result.question_number} Marks'] = result.awarded_marks

        data_for_excel.append(row_data)

    # 2. Create a Pandas DataFrame
    if not data_for_excel:
        return HttpResponse("No data available to export.", status=404)

    df = pd.DataFrame(data_for_excel)

    # 3. Define the column order for the Excel sheet
    column_order = ['Roll Number'] + [f'Q{q_num} Marks' for q_num in question_numbers] + ['Total Score']
    df = df[column_order]

    # 4. Create the HTTP response with the Excel file
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    # Sanitize the subject name for the filename
    safe_subject_name = "".join([c for c in exam.subject if c.isalpha() or c.isdigit() or c.isspace()]).rstrip()
    response['Content-Disposition'] = f'attachment; filename="exam_results_{safe_subject_name}.xlsx"'

    # Write the DataFrame to the response object
    df.to_excel(response, index=False)

    return response


