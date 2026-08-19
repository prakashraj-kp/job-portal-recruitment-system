from django.shortcuts import render, redirect,get_object_or_404
# for login and signup
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
# ends
from .models import Job, JobApplication
from .models import Quiz, Result,Question,Job
#timezone
from django.utils import timezone
from datetime import timedelta
from django.contrib import messages
from .forms import ApplyJobForm
from django.contrib.admin.views.decorators import staff_member_required
from .models import Profile



@login_required(login_url='login')
def base(request):
    return render(request,'base.html')

@login_required(login_url='login')
def index(request):
    return render(request, 'index.html')

def about(request):
    return render(request, 'about.html')
def contact(request):
    return render(request, 'contact.html')

def jobs(request):
    return render(request, 'jobs.html')

#register
@login_required
def register(request):
    selected_job = request.GET.get('job')

    if request.method == "POST":
        job_title = request.POST.get('job')
        resume = request.FILES.get('resume')

        job, _ = Job.objects.get_or_create(title=job_title)

        if JobApplication.objects.filter(user=request.user, job=job).exists():
            messages.error(request, "You already applied for this job")
            return redirect('candidate')
        
        JobApplication.objects.create(
            user=request.user,
            job=job,
            resume=resume
        )
        return redirect('candidate')

    return render(request, "register.html", {
        "selected_job": selected_job
    })
# candidate
@login_required
def candidate(request):
    applications = JobApplication.objects.filter(user=request.user)

    return render(request, "candidate.html", {
        "applications": applications
    })

# signup page setup
def signup(request):
    if request.method == "POST":
        username = request.POST['username']
        email = request.POST['email']
        password = request.POST['password']
        confirm = request.POST['confirm_password']
        role = request.POST['role']
        phone = request.POST.get('phone')
        # for confirm password
        if password != confirm:
            messages.error(request, "Passwords do not match")
            return redirect('signup')
        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return redirect('signup')

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        profile, created = Profile.objects.get_or_create(user=user)
        profile.phone = phone
        profile.save()
        user.save()

        # role will be handled next step
        messages.success(request, "Account created successfully")
        return redirect('index')

    return render(request, 'signup.html')

# login page setup
def login_page(request):

    # 🔒 If already logged in
    if request.user.is_authenticated:
        if request.user.is_staff:
           # return redirect('/admin/')
           print("Redirecting to HR Dashboard") # Check your terminal for this
           return redirect('hr_dashboard')
        return redirect('index')

    if request.method == "POST":
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)

            # 🔐 Admin / HR users
            if user.is_staff:
                print(f"User {username} is staff. Redirecting...")
                return redirect('hr_dashboard')
            return redirect('index')
        else:
            messages.error(request, "Invalid username or password")

    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    return redirect('login')

# start quiz
@login_required
def start_quiz(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    application = get_object_or_404(JobApplication, user=request.user, job=job)
    
    # 1. Status Check
    allowed_statuses = ['Exam Scheduled', 'Interview', 'Selected']
    if application.status not in allowed_statuses:
        messages.error(request, "Access Denied. Your exam has not been scheduled yet.")
        return redirect('candidate')
            
    # 2. Duplicate Attempt Check
    if Result.objects.filter(candidate=request.user, job=job).exists():
        return redirect('quiz_result', job_id=job.id)

    # 3. THE FIX: Safe Quiz Retrieval
    # filter().first() returns None instead of crashing if the quiz isn't created yet
    quiz = Quiz.objects.filter(job=job).first()

    if not quiz:
        messages.error(request, "The HR has not initialized the quiz for this job yet. Please try again later.")
        return redirect('candidate')

    questions = Question.objects.filter(quiz=quiz)
    
    if not questions.exists():
        messages.error(request, "This quiz exists but has no questions yet. Please wait for HR to add them.")
        return redirect('candidate')

    if request.method == "POST":
        total_questions = questions.count()
        correct = 0
        for q in questions:
            answer = request.POST.get(str(q.id))
            if answer == q.correct_ans: 
                correct += 1
        
        score = (correct / total_questions) * 100 if total_questions > 0 else 0
        passed = score >= 75
        
        Result.objects.update_or_create(
            candidate=request.user,
            job=job,
            defaults={'score': score, 'passed': passed}
        )
        
        if passed:
            application.status = 'Interview'
            application.save()
            messages.success(request, "Congratulations! You passed the exam.")

        return redirect('quiz_result', job_id=job.id)

    return render(request, 'quiz.html', {'job': job, 'questions': questions})


# Unified Quiz Result View (Removed the duplicates)
@login_required
def quiz_result(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    
    # Try to get the result, but don't crash if it's missing
    result = Result.objects.filter(candidate=request.user, job=job).first()
    
    if not result:
        messages.warning(request, "You haven't completed the quiz for this job yet.")
        return redirect('candidate')
        
    return render(request, 'quiz_result.html', {'result': result, 'job': job})

@login_required
def quiz_dashboard(request):
    results = Result.objects.filter(user=request.user)
    return render(request, 'quiz_dashboard.html', {'results': results})




@login_required
def job_list(request):
    jobs = Job.objects.all()
    
    # Get a list of job IDs the current user has already applied for
    applied_job_ids = JobApplication.objects.filter(user=request.user).values_list('job_id', flat=True)
    
    context = {
        'jobs': jobs,
        'applied_job_ids': applied_job_ids
    }
    return render(request, 'jobs.html', context)

from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings

@login_required
def apply_now(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    
    if JobApplication.objects.filter(user=request.user, job=job).exists():
        return render(request, 'already_applied.html', {'job': job})

    if request.method == 'POST':
        form = ApplyJobForm(request.POST, request.FILES)
        if form.is_valid():
            application = form.save(commit=False)
            application.user = request.user
            application.job = job
            application.save()

        phone = request.POST.get('phone')
        if phone:
            profile, _ = Profile.objects.get_or_create(user=request.user)
            profile.phone = phone
            profile.save()
            
            # --- NEW: SEND APPLICATION RECEIVED EMAIL ---
            subject = f"Application Received: {job.title}"
            

            # HTML Body with Colorful Company Name
            html_content = f"""
                <div style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; border: 1px solid #e2e8f0; padding: 20px; border-radius: 10px;">
                    <h2 style="color: #0f172a;">Hello {request.user.username},</h2>
                    <p>Thank you for applying for the <strong>{job.title}</strong> position.</p>
                    <p>Your application has been successfully received by 
                       <span style="color: #0ea5e9; font-weight: bold; font-size: 1.2em;">{job.company}</span>.
                    </p>
                    <p>Our HR team will review your profile and contact you if your skills match our requirements.</p>
                    <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;" />
                    <p style="font-size: 0.8em; color: #64748b;">This is an automated message from the {job.company} Career Portal.</p>
                </div>
            """
            
            text_content = strip_tags(html_content) # Fallback for old email apps
            email = EmailMultiAlternatives(subject, text_content, settings.EMAIL_HOST_USER, [request.user.email])
            email.attach_alternative(html_content, "text/html")
            
            try:
                email.send()
            except Exception as e:
                print(f"Apply Email Error: {e}")

            return render(request, 'success.html', {'job': job})
    else:
        form = ApplyJobForm()
    
    return render(request, 'apply_form.html', {'form': form, 'job': job})


@staff_member_required
def hr_dashboard(request):
    try:
        query = request.GET.get('q', '') 
        
        if query:
            applications = JobApplication.objects.filter(user__username__icontains=query)
        else:
            applications = JobApplication.objects.all().order_by('-applied_date')

        # --- NEW LOGIC: Attach Results to Applications ---
        for app in applications:
            # Look for a result that matches THIS user and THIS job
            exam_data = Result.objects.filter(candidate=app.user, job=app.job).first()
            app.exam_score = exam_data.score if exam_data else None
            app.exam_passed = exam_data.passed if exam_data else None
        # ------------------------------------------------

        context = {
            'results': Result.objects.all(),
            'applications': applications,
            'jobs': Job.objects.all(),
            'quizzes': Quiz.objects.all(),
            'query': query,
        }
        return render(request, 'hr_dashboard.html', context)
    except Exception as e:
        print(f"CRITICAL ERROR IN HR DASHBOARD: {e}")
        raise e
    

# View to handle the status update form
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from .models import JobApplication

def update_status(request, app_id):
    if request.method == "POST":
        # Get data from the form 'name' attributes
        status_from_form = request.POST.get('status')
        link_from_form = request.POST.get('meeting_link') # Matches HTML name="meeting_link"
        
        # Get the object
        application = get_object_or_404(JobApplication, id=app_id)
        
        # Update the model fields
        application.status = status_from_form
        application.gmeet_link = link_from_form # Matches your Model field 'gmeet_link'
        
        # Save to database
        application.save()
        
        messages.success(request, f"Status and link updated for {application.user.username}!")
    
    return redirect('hr_dashboard')

@staff_member_required
def create_job(request):
    if request.method == "POST":
        title = request.POST.get('title')
        company = request.POST.get('company')
        location = request.POST.get('location')
        job_type = request.POST.get('job_type')
        Job.objects.create(title=title, company=company, location=location, job_type=job_type)
        messages.success(request, "New Job Posted Successfully!")
    return redirect('hr_dashboard')

@staff_member_required
def setup_quiz(request):
    if request.method == "POST":
        job_id = request.POST.get('job_id')
        job = get_object_or_404(Job, id=job_id)
        Quiz.objects.get_or_create(job=job)
        messages.success(request, f"Quiz Environment ready for {job.title}")
    return redirect('hr_dashboard')

@staff_member_required
def post_job(request):
    if request.method == "POST":
        Job.objects.create(
            title=request.POST.get('title'),
            company=request.POST.get('company'),
            location=request.POST.get('location'),
            job_type=request.POST.get('job_type')
        )
        messages.success(request, "New Job Posted!")
    return redirect('hr_dashboard')

@staff_member_required
def edit_question(request, q_id):
    question = get_object_or_404(Question, id=q_id)
    if request.method == "POST":
        question.question = request.POST.get('question_text')
        question.correct_ans = request.POST.get('correct_ans')
        question.save()
        messages.success(request, "Question Updated!")
    return redirect('hr_dashboard')



@staff_member_required
def candidate_profile(request, username):
    user_obj = get_object_or_404(User, username=username)
    user_profile, _ = Profile.objects.get_or_create(user=user_obj)
    
    # Get all applications for this user
    applied_jobs = JobApplication.objects.filter(user=user_obj).order_by('-applied_date')
    
    # NEW LOGIC: If the profile resume is empty, 
    # grab the resume from their most recent job application.
    latest_app = applied_jobs.first()
    display_resume = None
    
    if user_profile.resume:
        display_resume = user_profile.resume.url
    elif latest_app and latest_app.resume:
        display_resume = latest_app.resume.url

    context = {
        'candidate': user_obj,
        'profile_data': user_profile,
        'applied_jobs': applied_jobs,
        'resume_url': display_resume, # Use this in the template
    }
    return render(request, 'candidate_profile.html', context)

# Add this new view for deleting questions
@staff_member_required
def delete_question(request, q_id):
    question = get_object_or_404(Question, id=q_id)
    question.delete()
    messages.success(request, "Question deleted successfully.")
    return redirect('hr_dashboard')

# Update your update_status view
from django.shortcuts import get_object_or_404, redirect
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.conf import settings
from django.utils.html import strip_tags
from django.core.mail import EmailMultiAlternatives
from django.urls import reverse

@staff_member_required
def update_status(request, app_id):
    if request.method == "POST":
        new_status = request.POST.get('status')
        new_link = request.POST.get('meeting_link')
        application = get_object_or_404(JobApplication, id=app_id)

        # Update status
        application.status = new_status
        application.gmeet_link = new_link
        application.save()

        # 🎨 STATUS CONFIG
        status_configs = {

            'Applied': {
                'subject': "Application Received 📩",
                'title': "Application Submitted",
                'color': "#0ea5e9",
                'bg_color': "#f0f9ff",
                'icon': "📩",
                'message': f"""
Thank you for applying for the <b>{application.job.title}</b> position at <b>{application.job.company}</b>.

✨ Your application has been successfully received and is now under review by our hiring team.

We truly appreciate your interest in joining us. Stay tuned for the next update!
"""
            },

            'Exam Scheduled': {
                'subject': "Assessment Scheduled 📝",
                'title': "Assessment Round",
                'color': "#f59e0b",
                'bg_color': "#fffbeb",
                'icon': "📝",
                'message': f"""
                            Great news! 🎯
                           You have been shortlisted for the next stage of the hiring process for <b>{application.job.title}</b>.
                          📝 An online assessment has been scheduled for you.  
                          Please log in to your dashboard and complete the test within the given time.
                         💡 Give your best — this is your chance to shine!"""},

        

            'Interview': {
                'subject': f"Interview Invitation - {application.job.title}",
                'title': "Interview Invitation",
                'color': "#2563eb",
                'bg_color': "#eff6ff",
                'icon': "📅",
                'message': f"""
Congratulations! 🎉

Based on your performance, we are excited to invite you for the interview round for <b>{application.job.title}</b>.

💬 This is a great opportunity to showcase your skills and interact with our team.

🔗 <b>Meeting Link:</b><br>
{application.gmeet_link or 'Will be shared shortly.'}

We look forward to speaking with you!
"""},

            'Selected': {
                'subject': "Congratulations! You’re Selected 🎊",
                'title': "You're Hired!",
                'color': "#7c3aed",
                'bg_color': "#f5f3ff",
                'icon': "🚀",
                'message': f"""
🎊 Congratulations {application.user.username}! 🎊

We are delighted to inform you that you have been <b>selected</b> for the role of <b>{application.job.title}</b>.

Welcome to the <b>{application.job.company}</b> family! 🚀

Your skills and performance truly stood out, and we are excited to have you on board.

📌 Further onboarding details will be shared soon.
"""},

            'Rejected': {
                'subject': "Application Update",
                'title': "Thank You",
                'color': "#6b7280",
                'bg_color': "#f9fafb",
               'icon': "📄",
                'message': f"""
Thank you for your interest in the <b>{application.job.title}</b> position at <b>{application.job.company}</b>.

After careful consideration, we regret to inform you that we will not be moving forward with your application at this time.

💡 We encourage you to apply again in the future and wish you all the best in your career journey.

Stay confident and keep growing! 🌱
"""}
        }

        config = status_configs.get(new_status, {
            'subject': "Status Updated",
            'title': "Application Update",
            'color': "#0ea5e9",
            'bg_color': "#f0f9ff",
            'icon': "🔔",
            'message': f"Your application status is now <b>{new_status}</b>."
        })


        login_url = request.build_absolute_uri(reverse('login'))

        # 💎 BEAUTIFUL EMAIL TEMPLATE
        html_content = f"""
<div style="font-family: 'Segoe UI', sans-serif; background:#f1f5f9; padding:40px 0;">
    
    <div style="max-width:650px; margin:auto; background:#ffffff; border-radius:18px; overflow:hidden; box-shadow:0 10px 30px rgba(0,0,0,0.15);">

        <!-- 🔥 HEADER WITH GRADIENT -->
        <div style="background: linear-gradient(135deg, {config['color']}, #1e293b); padding:40px; text-align:center; color:white;">
            <div style="font-size:50px;">{config['icon']}</div>
            <h1 style="margin:10px 0 5px; font-size:26px;">{config['title']}</h1>
            <p style="margin:0; opacity:0.9;">Smart HR Recruitment System</p>
        </div>

        <!-- 📩 BODY -->
        <div style="padding:35px;">
            <p style="font-size:16px; color:#334155;">
                Hello <strong>{application.user.username}</strong>,
            </p>

            <p style="font-size:15px; color:#475569; line-height:1.7;">
                {config['message']}
            </p>

            <!-- 🌟 STATUS CARD -->
            <div style="margin:30px 0; padding:20px; border-radius:14px; background:{config['bg_color']}; border:2px solid {config['color']}; text-align:center;">
                
                <p style="margin:0; font-size:13px; color:#64748b;">CURRENT STATUS</p>
                
                <h2 style="margin:8px 0; color:{config['color']}; font-size:22px;">
                    {config['icon']} {new_status}
                </h2>

            </div>
       
            <!-- 🚀 CTA BUTTON -->
            <div style="text-align:center; margin-top:25px;">
                <a href="{login_url}"
                   style="display:inline-block; padding:12px 26px; background:{config['color']}; color:white; text-decoration:none; border-radius:10px; font-weight:600;">
                   View Dashboard
                </a>
            </div>

            <!-- 💬 EXTRA NOTE -->
            <p style="margin-top:30px; font-size:13px; color:#94a3b8; text-align:center;">
                Please login to your account to track your progress.
            </p>
        </div>

        <!-- 📌 FOOTER -->
        <div style="background:#0f172a; color:#cbd5f5; text-align:center; padding:20px;">
            <p style="margin:0; font-size:13px;">
                © {application.job.company} | Recruitment System
            </p>
        </div>

    </div>

</div>
"""

        # 📧 SEND EMAIL
        email = EmailMultiAlternatives(
            config['subject'],
            strip_tags(html_content),
            settings.EMAIL_HOST_USER,
            [application.user.email]
        )
        email.attach_alternative(html_content, "text/html")

        try:
           email.send()
    # 🟢 Remove the messages.success line
           return redirect('/hr/dashboard/?sent=success') # Add a custom tag to the URL
        except Exception as e:
          return redirect('/hr/dashboard/?sent=failed')
    

@staff_member_required
def delete_job(request, job_id):
    job = get_object_or_404(Job, id=job_id)
    job.delete()
    return redirect('hr_dashboard')

@staff_member_required
def delete_application(request, app_id):
    application = get_object_or_404(JobApplication, id=app_id)
    application.delete()
    return redirect('hr_dashboard')

@staff_member_required
def delete_result(request, res_id):
    result = get_object_or_404(Result, id=res_id)
    result.delete()
    messages.success(request, "Result deleted successfully.")
    return redirect('hr_dashboard')

@staff_member_required
def bulk_delete_questions(request):
    if request.method == "POST":
        # Get the list of IDs from the checkboxes
        question_ids = request.POST.getlist('question_ids')
        if question_ids:
            # Delete all selected questions in one query
            Question.objects.filter(id__in=question_ids).delete()
            
    return redirect('hr_dashboard')

def delete_quiz_question(request, q_id):
    question = get_object_or_404(Question, id=q_id)
    question.delete()
    return redirect('hr_dashboard')



# D:\hr management (3)\hr management\myapp\views.py

@staff_member_required
def add_quiz(request):
    if request.method == "POST":
        job_id = request.POST.get('job_id')
        title = request.POST.get('quiz_title')
        job = get_object_or_404(Job, id=job_id)

        quiz, created = Quiz.objects.get_or_create(
            job=job, 
            defaults={'title': title}
        )

        Question.objects.create(
            quiz=quiz,
            question=request.POST.get('question_text'),
            option_a=request.POST.get('option_a'),
            option_b=request.POST.get('option_b'),
            option_c=request.POST.get('option_c'),
            # 🟢 Change this line to provide a fallback empty string
            option_d=request.POST.get('option_d', ''), 
            correct_ans=request.POST.get('correct_ans')
        )
        return redirect('hr_dashboard')
    
    def custom_404(request, exception):
     return render(request, '404.html', status=404)
    
def job_search(request):
    # Everything below this line MUST be indented by 4 spaces
    query = request.GET.get('q', '') 
    
    if query:
        results = Job.objects.filter(title__icontains=query)
    else:
        results = Job.objects.all()
    
    return render(request, 'search_results.html', {
        'results': results, 
        'query': query
    })

def edit_quiz(request, quiz_id):
    # For now, just a placeholder so the error goes away
    quiz = get_object_or_404(Quiz, id=quiz_id)
    # Your logic to edit the quiz goes here
    return render(request, 'edit_quiz.html', {'quiz': quiz})

# myapp/views.py

# Ensure this name is exactly 'delete_quiz' with an underscore
def delete_quiz(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    quiz.delete()
    messages.warning(request, "Quiz deleted successfully.")
    return redirect('hr_dashboard')

def edit_question(request, question_id):
    question_obj = get_object_or_404(Question, id=question_id)
    if request.method == "POST":
        question_obj.question = request.POST.get('question_text')
        question_obj.option_a = request.POST.get('a')
        question_obj.option_b = request.POST.get('b')
        question_obj.option_c = request.POST.get('c')
        question_obj.option_d = request.POST.get('d')
        question_obj.correct_ans = request.POST.get('correct')
        question_obj.save()
        messages.success(request, "Question updated!")
        return redirect('edit_quiz', quiz_id=question_obj.quiz.id)
    
    return render(request, 'edit_question.html', {'q': question_obj})