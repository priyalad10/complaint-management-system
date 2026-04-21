from django.db import models
from django.contrib.auth.models import AbstractUser

# Simple roles for users
ROLE_CHOICES = [
    ('user', 'User'),
    ('staff', 'Staff'),
    ('admin', 'Admin'),
]

STATUS_CHOICES = [
    ('Pending', 'Pending'),
    ('In Progress', 'In Progress'),
    ('Resolved', 'Resolved'),
]

CATEGORY_CHOICES = [
    ('Academic', 'Academic'),
    ('Hostel', 'Hostel'),
    ('Library', 'Library'),
    ('Fees', 'Fees'),
    ('Other', 'Other'),
]

class CustomUser(AbstractUser):
    role = models.CharField(
        max_length=10, 
        choices=ROLE_CHOICES, 
        default='user'
    )
    
    def __str__(self):
        return f"{self.username} ({self.role})"

 
class Complaint(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='Other')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    created_by = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='my_complaints')
    assigned_to = models.ForeignKey(CustomUser, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_complaints')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} - {self.status}"


class Comment(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.user.username} on {self.complaint.title}"