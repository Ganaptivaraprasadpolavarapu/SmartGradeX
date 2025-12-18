from django.urls import path
from . import views

urlpatterns = [
    # Authentication URLs
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('profile/', views.profile_view, name='profile'),

    # Password Reset URLs
    path('password-reset/', views.send_verification_code, name='password_reset'),
    path('password-reset/verify/', views.verify_code, name='verify_code'),
    path('password-reset/set-new-password/', views.set_new_password, name='set_new_password'),
    
    # Main Dashboard and Exam Management
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('my-exams/', views.my_exams_view, name='my_exams'),
    path('exam/create/', views.create_exam, name='create_exam'),
    path('exam/<int:exam_id>/view/', views.exam_router_view, name='exam_router'),
    # New, simplified workflow
    path('upload_answers/<int:exam_id>/', views.upload_answers_view, name='upload_answers'),
    path('process_exam/<int:exam_id>/', views.process_exam_view, name='process_exam'),
    path('evaluate_exam/<int:exam_id>/', views.evaluate_exam_view, name='evaluate_exam'),
    path('results/<int:exam_id>/', views.results_view, name='results'),
    path('results/<int:exam_id>/export/', views.export_results_to_excel, name='export_results'),

    # Default home page
    path('', views.dashboard_view, name='home'),
]
