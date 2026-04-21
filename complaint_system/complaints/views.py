from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.mail import send_mail
from .models import CustomUser, Complaint, Comment

def get_user_role(user):
    return user.role if hasattr(user, 'role') else 'user'

def register_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        role = request.POST.get('role', 'user')

        if CustomUser.objects.filter(username=username).exists():
            messages.error(request, "Username already taken!")
            return render(request, 'complaints/register.html')

        user = CustomUser.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role
        )
        messages.success(request, "Account created successfully! Please login.")
        return redirect('login')

    return render(request, 'complaints/register.html')

def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f"Welcome {user.username}!")
            return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password!")

    return render(request, 'complaints/login.html')

def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out.")
    return redirect('login')


@login_required
def dashboard_view(request):
    role = get_user_role(request.user)
    
    total_complaints = Complaint.objects.count()
    pending = Complaint.objects.filter(status='Pending').count()
    resolved = Complaint.objects.filter(status='Resolved').count()

    context = {
        'role': role,
        'total_complaints': total_complaints,
        'pending': pending,
        'resolved': resolved,
    }
    
    if role == 'user':
        context['my_complaints'] = Complaint.objects.filter(created_by=request.user)
    elif role == 'staff':
        context['assigned_complaints'] = Complaint.objects.filter(assigned_to=request.user)
    elif role == 'admin':
        context['all_complaints'] = Complaint.objects.all()

    return render(request, 'complaints/dashboard.html', context)


@login_required
def create_complaint_view(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        category = request.POST.get('category')

        Complaint.objects.create(
            title=title,
            description=description,
            category=category,
            created_by=request.user
        )
        
        send_mail(
            'New Complaint Submitted',
            f'A new complaint "{title}" has been submitted by {request.user.username}.',
            'from@example.com',
            ['admin@example.com'],
            fail_silently=True,
        )
        
        messages.success(request, "Complaint submitted successfully!")
        return redirect('my_complaints')

    return render(request, 'complaints/create_complaint.html')


@login_required
def my_complaints_view(request):
    complaints = Complaint.objects.filter(created_by=request.user).order_by('-created_at')
    return render(request, 'complaints/my_complaints.html', {'complaints': complaints})


@login_required
def all_complaints_view(request):
    role = get_user_role(request.user)
    
    if role == 'user':
        return redirect('my_complaints')
    
    complaints = Complaint.objects.all().order_by('-created_at')
    return render(request, 'complaints/all_complaints.html', {'complaints': complaints})


@login_required
def complaint_detail_view(request, complaint_id):
    complaint = get_object_or_404(Complaint, id=complaint_id)
    comments = complaint.comments.all()

    if request.method == 'POST':
        text = request.POST.get('text')
        if text:
            Comment.objects.create(
                complaint=complaint,
                user=request.user,
                text=text
            )
            messages.success(request, "Comment added successfully!")
            return redirect('complaint_detail', complaint_id=complaint.id)

    context = {
        'complaint': complaint,
        'comments': comments,
        'role': get_user_role(request.user)
    }
    return render(request, 'complaints/complaint_detail.html', context)


@login_required
def update_status_view(request, complaint_id):
    complaint = get_object_or_404(Complaint, id=complaint_id)
    role = get_user_role(request.user)

    if role not in ['staff', 'admin']:
        messages.error(request, "You don't have permission to update status!")
        return redirect('complaint_detail', complaint_id=complaint.id)

    if request.method == 'POST':
        new_status = request.POST.get('status')
        assigned_to_id = request.POST.get('assigned_to')

        if new_status:
            complaint.status = new_status
        
        if assigned_to_id and role == 'admin':
            try:
                staff_user = CustomUser.objects.get(id=assigned_to_id, role='staff')
                complaint.assigned_to = staff_user
            except CustomUser.DoesNotExist:
                pass

        complaint.save()

        send_mail(
            'Complaint Status Updated',
            f'Your complaint "{complaint.title}" status changed to {complaint.status}.',
            'from@example.com',
            [complaint.created_by.email],
            fail_silently=True,
        )

        messages.success(request, "Status updated successfully!")
        return redirect('complaint_detail', complaint_id=complaint.id)

    staff_list = CustomUser.objects.filter(role='staff')
    context = {
        'complaint': complaint,
        'staff_list': staff_list,
        'role': role
    }
    return render(request, 'complaints/update_status.html', context)

@login_required
def delete_complaint_view(request, complaint_id):
    complaint = get_object_or_404(Complaint, id=complaint_id)
    
    if get_user_role(request.user) != 'admin':
        messages.error(request, "Only Admin can delete complaints!")
        return redirect('complaint_detail', complaint_id=complaint.id)

    if request.method == 'POST':
        complaint.delete()
        messages.success(request, "Complaint deleted successfully!")
        return redirect('all_complaints')

    return render(request, 'complaints/delete_confirm.html', {'complaint': complaint})