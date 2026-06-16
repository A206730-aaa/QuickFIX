from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.conf import settings
from django.http import JsonResponse
from .models import Room, Student, Staff, MaintenanceRequest, RequestComment
from functools import wraps

# ========== 1. 职工专属权限装饰器 ==========
def staff_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if request.user.is_authenticated and (hasattr(request.user, 'staff_profile') or request.user.is_superuser):
            return view_func(request, *args, **kwargs)
        return render(request, 'error.html', {'error': 'Access Denied. Only staff members or superusers can access this page.'})
    return _wrapped_view

# ========== 2. 首页 ==========
def home(request):
    return render(request, 'home.html')

# ========== 3. 学生注册 ==========
def register_student(request):
    blocks = Room.objects.values_list('hostel_block', flat=True).distinct()
    if request.method == 'POST':
        full_name = request.POST.get('full_name')
        email = request.POST.get('email')
        student_id = request.POST.get('student_id')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')
        room_id = request.POST.get('room_id')

        error = None
        if password != confirm_password:
            error = "Passwords do not match."
        elif User.objects.filter(username=student_id).exists():
            error = "A user with this Student ID already exists."
        elif not room_id:
            error = "Please select a room."

        if error:
            return render(request, 'registration/register.html', {'blocks': blocks, 'error': error})

        user = User.objects.create_user(username=student_id, email=email, password=password)
        room = Room.objects.get(pk=room_id)
        Student.objects.create(user=user, student_id=student_id, room=room, full_name=full_name)
        login(request, user)
        return redirect('home')
    return render(request, 'registration/register.html', {'blocks': blocks})

# ========== 4. 动态获取房间 ==========
def get_rooms_by_block(request):
    block = request.GET.get('block')
    rooms = Room.objects.filter(hostel_block=block).values('id', 'room_number')
    return JsonResponse(list(rooms), safe=False)

# ========== 5. 提交报修 ==========
@login_required
def submit_request(request):
    try:
        student = request.user.student_profile
    except Student.DoesNotExist:
        return redirect('register')

    if request.method == 'POST':
        item_type = request.POST.get('item_type')
        other_type = request.POST.get('other_type')
        priority = request.POST.get('priority', 'Normal')
        description = request.POST.get('description')
        image = request.FILES.get('image')

        if item_type == 'Others' and other_type:
            item_type = other_type

        MaintenanceRequest.objects.create(
            student=student, room=student.room,
            item_type=item_type, priority=priority,
            description=description, image=image, status='Pending'
        )
        return redirect('view_status')

    return render(request, 'submit.html', {'student_profile': request.user.student_profile})

# ========== 6. 学生查看报修列表（自动分流） ==========
@login_required
def view_status(request):
    if hasattr(request.user, 'staff_profile') or request.user.is_superuser:
        return redirect('staff_dashboard')

    student = get_object_or_404(Student, user=request.user)
    requests = MaintenanceRequest.objects.filter(student=student).order_by('-date_submitted')
    return render(request, 'status.html', {'requests': requests})

# ========== 7. 职工独立登录 ==========
def staff_login(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(request, username=u, password=p)
        if user is not None:
            if hasattr(user, 'staff_profile') or user.is_superuser:
                login(request, user)
                return redirect('staff_dashboard')
            else:
                return render(request, 'staff_login.html', {'error': 'This account is not a staff member!'})
        else:
            return render(request, 'staff_login.html', {'error': 'Invalid username or password.'})
    return render(request, 'staff_login.html')

# ========== 8. 职工专属看板（按分配过滤） ==========
@staff_required
def staff_dashboard(request):
    try:
        staff = request.user.staff_profile
    except Staff.DoesNotExist:
        return render(request, 'error.html', {'error': 'Staff profile not found.'})

    # 分配给自己的任务
    my_requests = MaintenanceRequest.objects.filter(
        staff=staff
    ).exclude(status='Completed').order_by('-priority', '-date_submitted')

    # 未分配的任务
    unassigned = MaintenanceRequest.objects.filter(
        staff__isnull=True
    ).exclude(status='Completed').order_by('-priority', '-date_submitted')

    return render(request, 'staff_dashboard.html', {
        'my_requests': my_requests,
        'unassigned': unassigned
    })

# ========== 9. 状态更新 + 自动邮件 ==========
@staff_required
def update_status(request, request_id, new_status):
    req = get_object_or_404(MaintenanceRequest, id=request_id)
    if new_status not in dict(MaintenanceRequest.STATUS_CHOICES):
        return redirect('staff_dashboard')

    req.status = new_status
    req.save()

    # 邮件通知学生
    if req.student.user.email:
        try:
            send_mail(
                subject=f'[QuickFix] Maintenance Request #{req.id} Status Update',
                message=f'Hello {req.student.full_name},\nYour {req.item_type} maintenance request status has been updated to: {new_status}.\nPlease log in to the system for more details.',
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[req.student.user.email],
                fail_silently=True,
            )
        except Exception as e:
            print(f"Failed to send email: {e}")

    return redirect('request_detail', request_id=req.id)

# ========== 10. 管理员分配员工 ==========
@staff_required
def assign_staff(request, request_id):
    if not request.user.is_superuser:
        return redirect('staff_dashboard')

    req = get_object_or_404(MaintenanceRequest, id=request_id)
    if request.method == 'POST':
        staff_id = request.POST.get('staff_id')
        if staff_id:
            req.staff = get_object_or_404(Staff, id=staff_id)
        else:
            req.staff = None
        req.save()
    return redirect('request_detail', request_id=req.id)

# ========== 11. 报修详情 & 聊天留言 ==========
@login_required
def request_detail(request, request_id):
    req = get_object_or_404(MaintenanceRequest, id=request_id)
    is_staff = hasattr(request.user, 'staff_profile') or request.user.is_superuser

    # 权限：学生仅能看自己的
    if not is_staff and req.student.user != request.user:
        return redirect('view_status')

    if request.method == 'POST':
        msg = request.POST.get('message', '').strip()
        if msg:
            RequestComment.objects.create(
                maintenance_request=req,
                author=request.user,
                message=msg
            )
        return redirect('request_detail', request_id=req.id)

    comments = req.comments.all().order_by('created_at')
    return render(request, 'request_detail.html', {
        'req': req,
        'comments': comments,
        'is_staff': is_staff,
        'all_staff': Staff.objects.select_related('user').all()
    })

# ========== 12. 快速添加评论（供状态页使用） ==========
@login_required
def add_comment(request, request_id):
    req = get_object_or_404(MaintenanceRequest, id=request_id)
    if request.method == 'POST':
        text = request.POST.get('text', '').strip()
        if text:
            RequestComment.objects.create(
                maintenance_request=req,
                author=request.user,
                message=text
            )
    if request.user.is_staff or request.user.is_superuser:
        return redirect('request_detail', request_id=req.id)
    else:
        return redirect('view_status')