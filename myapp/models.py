from django.db import models
from django.contrib.auth.models import User
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User

  # This is correct for views

class Job(models.Model):
    title = models.CharField(max_length=100)
    company = models.CharField(max_length=100, default="Smart HR")
    location = models.CharField(max_length=100, default="Remote") 
    # <-- Must be exactly 'location'
    JOB_TYPE_CHOICES = [
        ('Full-time', 'Full-time'),
        ('Part-time', 'Part-time'),
        ('Remote', 'Remote'),
        ('Internship', 'Internship'),
    ]
    job_type = models.CharField(
        max_length=20, 
        choices=JOB_TYPE_CHOICES, 
        default='Full-time'
    )

    def __str__(self):
        return f"{self.title} - {self.company} ({self.location})"
    
class JobApplication(models.Model):
    STATUS_CHOICES = (
        ('Applied', 'Applied'),
        ('Exam Scheduled', 'Exam Scheduled'),
        ('Interview', 'Interview'),
        ('Selected', 'Selected'),
        ('Rejected', 'Rejected'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    # --- New Fields ---
    full_name = models.CharField(max_length=100, null=True, blank=True)
    email = models.EmailField(null=True, blank=True)
    phone = models.CharField(max_length=15, null=True, blank=True)
    # ------------------
    resume = models.FileField(upload_to='resumes/', null=True, blank=True)
    applied_date = models.DateField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Applied')
    gmeet_link = models.URLField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.job.title}"
    
class Quiz(models.Model):
    job = models.OneToOneField(Job, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
   
    def __str__(self):
        return f"{self.job.title} Quiz"

class Question(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    
    question = models.TextField()
    option_a = models.CharField(max_length=100)
    option_b = models.CharField(max_length=100)
    option_c = models.CharField(max_length=100)
    option_d = models.CharField(max_length=100)
    correct_ans = models.CharField(max_length=1, choices=[('A','A'),('B','B'),('C','C'),('D','D')])

    def __str__(self):
        return self.question

class Result(models.Model):
    candidate = models.ForeignKey(User, on_delete=models.CASCADE)
    job = models.ForeignKey(Job, on_delete=models.CASCADE)
    score = models.FloatField()
    passed = models.BooleanField(default=False)
    # REMOVED: scheduled_time is gone from here too

    def __str__(self):
        return f"{self.candidate.username} - {self.job.title} - {'Pass' if self.passed else 'Fail'}"
    
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone = models.CharField(max_length=15, blank=True, null=True)
    resume = models.FileField(upload_to='resumes/', blank=True, null=True)

# CORRECT SIGNALS (No Import Needed)
@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        # We can use 'Profile' directly because it is in this file
        Profile.objects.get_or_create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    if hasattr(instance, 'profile'):
        instance.profile.save()