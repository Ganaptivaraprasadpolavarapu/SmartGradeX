"""
Email notification system for SmartGradeX
Sends professional emails with exam results as Excel attachments
"""
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.conf import settings
from django.http import HttpResponse
import pandas as pd
import io
from .models import Exam, QuestionResult


def generate_results_excel(exam):
    """
    Generate Excel file with exam results
    Returns BytesIO object containing the Excel file
    """
    submissions = exam.student_answers.all().order_by('roll_number')
    
    # Prepare data
    data_for_excel = []
    question_numbers = sorted(
        list(QuestionResult.objects.filter(student_answer__exam=exam)
             .values_list('question_number', flat=True).distinct()),
        key=lambda x: int(x) if str(x).isdigit() else 0
    )
    
    for submission in submissions:
        row_data = {
            'Roll Number': submission.roll_number,
        }
        
        # Add marks for each question
        for q_num in question_numbers:
            row_data[f'Q{q_num}'] = 0
        
        # Fill in the actual marks
        for result in submission.question_results.all():
            row_data[f'Q{result.question_number}'] = result.awarded_marks
        
        row_data['Total Score'] = submission.score if submission.score else 0
        data_for_excel.append(row_data)
    
    # Create DataFrame
    df = pd.DataFrame(data_for_excel)
    
    # Define column order
    column_order = ['Roll Number'] + [f'Q{q_num}' for q_num in question_numbers] + ['Total Score']
    df = df[column_order]
    
    # Write to BytesIO object
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Results')
        
        # Get the workbook and worksheet
        workbook = writer.book
        worksheet = writer.sheets['Results']
        
        # Auto-adjust column widths
        for column in worksheet.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            worksheet.column_dimensions[column_letter].width = adjusted_width
    
    output.seek(0)
    return output


def send_evaluation_complete_email(exam, teacher_email=None):
    """
    Send a professional email to the teacher when evaluation is complete
    Includes Excel file with results as attachment
    """
    print(f"\n{'='*60}")
    print(f"📧 EMAIL NOTIFICATION PROCESS STARTED")
    print(f"{'='*60}")
    
    # Use teacher's email from exam or provided email
    recipient_email = teacher_email or exam.teacher.email
    
    print(f"Teacher: {exam.teacher.username}")
    print(f"Email: {recipient_email}")
    
    if not recipient_email:
        print(f"❌ ERROR: No email address found for teacher {exam.teacher.username}")
        return False
    
    # Calculate statistics
    submissions = exam.student_answers.all()
    total_students = submissions.count()
    
    print(f"Total submissions: {total_students}")
    
    if total_students == 0:
        print("❌ ERROR: No submissions found for this exam")
        return False
    
    scores = [s.score for s in submissions if s.score is not None]
    average_score = sum(scores) / len(scores) if scores else 0
    highest_score = max(scores) if scores else 0
    lowest_score = min(scores) if scores else 0
    
    print(f"Average Score: {average_score:.2f}")
    print(f"Highest Score: {highest_score:.2f}")
    print(f"Lowest Score: {lowest_score:.2f}")
    
    # Email context
    context = {
        'teacher_name': exam.teacher.get_full_name() or exam.teacher.username,
        'exam_subject': exam.subject,
        'exam_type': exam.get_exam_type_display(),
        'total_students': total_students,
        'average_score': round(average_score, 2),
        'highest_score': round(highest_score, 2),
        'lowest_score': round(lowest_score, 2),
        'exam_date': exam.created_at.strftime('%B %d, %Y'),
    }
    
    # Render HTML email
    html_message = f"""
<!DOCTYPE html>
<html>
<head>
    <style>
        body {{
            font-family: 'Arial', sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
        }}
        .header {{
            background: linear-gradient(135deg, #4F46E5 0%, #7C3AED 100%);
            color: white;
            padding: 30px;
            border-radius: 10px 10px 0 0;
            text-align: center;
        }}
        .header h1 {{
            margin: 0;
            font-size: 28px;
        }}
        .content {{
            background: #ffffff;
            padding: 30px;
            border: 1px solid #e5e7eb;
            border-top: none;
        }}
        .greeting {{
            font-size: 18px;
            margin-bottom: 20px;
        }}
        .info-box {{
            background: #f9fafb;
            border-left: 4px solid #4F46E5;
            padding: 15px;
            margin: 20px 0;
        }}
        .info-box h3 {{
            margin-top: 0;
            color: #4F46E5;
        }}
        .stats {{
            display: table;
            width: 100%;
            margin: 20px 0;
        }}
        .stat-item {{
            display: table-row;
        }}
        .stat-label {{
            display: table-cell;
            font-weight: bold;
            padding: 8px 0;
            width: 50%;
        }}
        .stat-value {{
            display: table-cell;
            text-align: right;
            padding: 8px 0;
        }}
        .highlight {{
            background: #fef3c7;
            padding: 2px 6px;
            border-radius: 3px;
            font-weight: bold;
        }}
        .footer {{
            background: #f9fafb;
            padding: 20px;
            border-radius: 0 0 10px 10px;
            text-align: center;
            font-size: 14px;
            color: #6b7280;
        }}
        .button {{
            display: inline-block;
            background: #4F46E5;
            color: white;
            padding: 12px 30px;
            text-decoration: none;
            border-radius: 5px;
            margin: 20px 0;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>✅ Evaluation Complete!</h1>
        <p style="margin: 10px 0 0 0; opacity: 0.9;">SmartGradeX AI Evaluator</p>
    </div>
    
    <div class="content">
        <p class="greeting">Dear {context['teacher_name']},</p>
        
        <p>Great news! The AI-powered evaluation for your <span class="highlight">{context['exam_subject']}</span> exam has been completed successfully.</p>
        
        <div class="info-box">
            <h3>📊 Exam Summary</h3>
            <div class="stats">
                <div class="stat-item">
                    <span class="stat-label">Subject:</span>
                    <span class="stat-value">{context['exam_subject']}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Exam Type:</span>
                    <span class="stat-value">{context['exam_type']}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Date Created:</span>
                    <span class="stat-value">{context['exam_date']}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Total Students:</span>
                    <span class="stat-value">{context['total_students']}</span>
                </div>
            </div>
        </div>
        
        <div class="info-box">
            <h3>📈 Performance Statistics</h3>
            <div class="stats">
                <div class="stat-item">
                    <span class="stat-label">Average Score:</span>
                    <span class="stat-value">{context['average_score']}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Highest Score:</span>
                    <span class="stat-value">{context['highest_score']}</span>
                </div>
                <div class="stat-item">
                    <span class="stat-label">Lowest Score:</span>
                    <span class="stat-value">{context['lowest_score']}</span>
                </div>
            </div>
        </div>
        
        <p style="margin-top: 25px;">📎 <strong>Attached File:</strong> Detailed results in Excel format with individual student scores and question-wise breakdown.</p>
        
        <p style="margin-top: 20px;">The results are ready for your review. You can also access them anytime from your SmartGradeX dashboard.</p>
        
        <p style="margin-top: 20px; color: #6b7280; font-size: 14px;">
            <em>This evaluation was performed using advanced AI algorithms including semantic analysis, keyword matching, and concept coverage assessment to ensure accurate and fair grading.</em>
        </p>
    </div>
    
    <div class="footer">
        <p style="margin: 0;"><strong>SmartGradeX</strong> - AI-Powered Exam Evaluation System</p>
        <p style="margin: 10px 0 0 0;">Powered by Natural Language Processing & Machine Learning</p>
    </div>
</body>
</html>
    """
    
    # Plain text version
    plain_message = f"""
SmartGradeX - Evaluation Complete

Dear {context['teacher_name']},

Great news! The AI-powered evaluation for your {context['exam_subject']} exam has been completed successfully.

EXAM SUMMARY:
- Subject: {context['exam_subject']}
- Exam Type: {context['exam_type']}
- Date Created: {context['exam_date']}
- Total Students: {context['total_students']}

PERFORMANCE STATISTICS:
- Average Score: {context['average_score']}
- Highest Score: {context['highest_score']}
- Lowest Score: {context['lowest_score']}

The detailed results are attached as an Excel file. You can also access them from your SmartGradeX dashboard.

Thank you for using SmartGradeX!

---
SmartGradeX - AI-Powered Exam Evaluation System
    """
    
    print("📝 Generating Excel file...")
    try:
        # Generate Excel attachment
        excel_file = generate_results_excel(exam)
        print("✅ Excel file generated successfully")
    except Exception as e:
        print(f"❌ ERROR generating Excel: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
    
    # Create safe filename
    safe_subject = "".join([c for c in exam.subject if c.isalnum() or c in (' ', '-', '_')]).strip()
    filename = f"Results_{safe_subject}_{exam.created_at.strftime('%Y%m%d')}.xlsx"
    
    print(f"📎 Attachment filename: {filename}")
    print(f"📧 Email subject: ✅ Evaluation Complete - {exam.subject} ({exam.get_exam_type_display()})")
    
    # Create email
    email = EmailMultiAlternatives(
        subject=f'✅ Evaluation Complete - {exam.subject} ({exam.get_exam_type_display()})',
        body=plain_message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[recipient_email],
    )
    
    # Attach HTML version
    email.attach_alternative(html_message, "text/html")
    
    # Attach Excel file
    email.attach(filename, excel_file.getvalue(), 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    
    print(f"🚀 Sending email to {recipient_email}...")
    
    # Send email
    try:
        email.send(fail_silently=False)
        print(f"✅ Email sent successfully to {recipient_email}!")
        print(f"{'='*60}\n")
        return True
    except Exception as e:
        print(f"❌ Failed to send email: {str(e)}")
        import traceback
        print("Error traceback:")
        traceback.print_exc()
        print(f"{'='*60}\n")
        return False


def send_test_email(recipient_email, exam):
    """
    Send a test email to verify email configuration
    """
    return send_evaluation_complete_email(exam, recipient_email)
