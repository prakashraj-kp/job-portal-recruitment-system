from django.contrib import admin
from django.core.mail import EmailMultiAlternatives
from django.utils.html import strip_tags
from django.conf import settings
from .models import Job, JobApplication, Quiz, Result, Question

class QuestionInline(admin.TabularInline):
    model = Question
    extra = 1

# 1. Register Jobs
@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'location', 'job_type')
    list_filter = ('job_type', 'location')
  
# 2. Register Job Applications
@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('user', 'job', 'status', 'gmeet_link')
    list_editable = ('status', 'gmeet_link')
    
    def save_model(self, request, obj, form, change):
        # Trigger email only if status is changed
        if change and 'status' in form.changed_data:
            subject = ""
            html_content = ""
            
            # --- Condition 1: HR moves them to Interview ---
            if obj.status == 'Interview':
                subject = f"Interview Scheduled: {obj.job.title}"
                html_content = f"""
                <div style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                    <h2>Hi {obj.user.username},</h2>
                    <p>Your application for <strong>{obj.job.title}</strong> is moving to the interview round at 
                    <span style="color: #0ea5e9; font-weight: bold; font-size: 1.2em;">{obj.job.company}</span>.</p>
                    <p><strong>Join the meeting here:</strong> <a href="{obj.gmeet_link}" style="color: #2563eb;">{obj.gmeet_link}</a></p>
                    <p>Please be on time. Good luck!</p>
                </div>
                """

            # --- Condition 2: HR moves them to Selected (Quiz Access) ---
            elif obj.status == 'Exam Scheduled':
                 subject = f"Invitation: Technical Exam for {obj.job.title}"
                 html_content = f"""
                <h2>Hi {obj.user.username},</h2>
                <p>Your <strong>Technical Exam</strong> has been scheduled!</p>
                <p>Please log in to your dashboard to start the quiz round.</p>
            """
            elif obj.status == 'Rejected':
                subject = f"Application Update: {obj.job.title}"
                html_content = f"""
                <div style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
                    <p>Hi {obj.user.username},</p>
                    <p>Thank you for your interest in the {obj.job.title} position at {obj.job.company}.</p>
                    <p>At this time, we have decided to move forward with other candidates. We wish you the best in your job search.</p>
                </div>
                """
             # --- Condition: HR moves them to Selected (Final Hire) ---
            elif obj.status == 'Selected':
                subject = "Job Offer - Congratulations!"
                html_content = "<h2>You are Hired!</h2><p>Welcome to the team.</p>"
            # Send HTML Email if subject and content exist
            if subject and html_content:
                if obj.user.email:
                    text_content = strip_tags(html_content) # Plain text fallback
                    email = EmailMultiAlternatives(
                        subject, 
                        text_content, 
                        settings.EMAIL_HOST_USER, 
                        [obj.user.email]
                    )
                    email.attach_alternative(html_content, "text/html")
                    
                    try:
                        email.send()
                        print(f"HTML Email successfully sent to {obj.user.email}")
                    except Exception as e:
                        print(f"SMTP Error: {e}")
                else:
                    print(f"ERROR: User {obj.user.username} has no email address!")

        # Finalize the save to the database
        super().save_model(request, obj, form, change)

# 3. Register Quiz
@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ('title', 'job')
    inlines = [QuestionInline] 

# 4. Register Results
@admin.register(Result)
class ResultAdmin(admin.ModelAdmin):
    list_display = ('candidate', 'job', 'score', 'passed')