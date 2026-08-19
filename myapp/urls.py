from django.urls import path
from . import views
from .views import signup, login_page, logout_view
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', views.index, name='index'),
    path('base/', views.base, name='base'),
    path('login/', views.login_page, name='login'),
    path('logout/', logout_view, name='logout'),
    path('signup/', views.signup, name='signup'),
    path('about/', views.about, name='about'),
    path('contact/', views.contact, name='contact'),
    
    # CHANGE THIS LINE:
    path('jobs/', views.job_list, name='jobs'), 
    
    path('candidate/', views.candidate, name='candidate'),
    path('register/', views.register, name='register'),
    path('quiz/<int:job_id>/', views.start_quiz, name='start_quiz'),
    path('quiz/<int:job_id>/result/', views.quiz_result, name='quiz_result'),
    path('apply/<int:job_id>/', views.apply_now, name='apply_now'),
    path('hr/dashboard/', views.hr_dashboard, name='hr_dashboard'),
    path('hr/update-status/<int:app_id>/', views.update_status, name='update_status'),
    path('hr/create-job/', views.create_job, name='create_job'),
    path('hr/setup-quiz/', views.setup_quiz, name='setup_quiz'),
    path('hr/post-job/', views.post_job, name='post_job'),
    path('hr/edit-question/<int:q_id>/', views.edit_question, name='edit_question'),
    path('hr/candidate/<str:username>/', views.candidate_profile, name='candidate_profile'),
    path('delete-job/<int:job_id>/', views.delete_job, name='delete_job'),
    path('delete-app/<int:app_id>/', views.delete_application, name='delete_application'),
    path('delete-result/<int:res_id>/', views.delete_result, name='delete_result'),
   path('bulk-delete-questions/', views.bulk_delete_questions, name='bulk_delete_questions'),
   path('delete-quiz-question/<int:q_id>/', views.delete_quiz_question, name='delete_quiz_question'),
   path('add-quiz/', views.add_quiz, name='add_quiz'),
   path('edit-quiz/<int:quiz_id>/', views.edit_quiz, name='edit_quiz'),
   path('delete-quiz/<int:quiz_id>/', views.delete_quiz, name='delete_quiz'),
   path('edit-question/<int:question_id>/', views.edit_question, name='edit_question'),
   path('candidate/', views.candidate, name='candidate_dashboard'),
    
]+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
handler404 = 'myapp.views.custom_404'