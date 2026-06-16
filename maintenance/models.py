from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator

class Room(models.Model):
    hostel_block = models.CharField(max_length=50)
    room_number = models.CharField(max_length=10)

    def __str__(self):
        return f"{self.hostel_block}-{self.room_number}"

class Student(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile', null=True, blank=True)
    student_id = models.CharField(max_length=20, primary_key=True)
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=100)

    def __str__(self):
        if self.user:
            return f"{self.student_id} - {self.user.username}"
        return f"{self.student_id} - (No User Linked)"

class Staff(models.Model):
    ROLE_CHOICES = [
        ('Technician', 'Technician'),
        ('Electrician', 'Electrician'),
        ('Plumber', 'Plumber'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='staff_profile', null=True, blank=True)
    role = models.CharField(max_length=50, choices=ROLE_CHOICES)
    contact = models.CharField(max_length=20)

    def __str__(self):
        if self.user:
            return f"{self.role}: {self.user.username}"
        return f"{self.role} - (No User Linked)"

class MaintenanceRequest(models.Model):
    ITEM_CHOICES = [
        ('Electrical', 'Electrical'),
        ('Furniture', 'Furniture'),
        ('Plumbing', 'Plumbing'),
        ('Others', 'Others'),
    ]

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('In Progress', 'In Progress'),
        ('Completed', 'Completed'),
    ]

    PRIORITY_CHOICES = [
        ('Normal', 'Normal'),
        ('Urgent', 'Urgent'),
        ('Emergency', 'Emergency'),
    ]

    # Core Relationships
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    room = models.ForeignKey(Room, on_delete=models.CASCADE)
    # 🆕 优化：增加了 related_name，方便管理员做数据统计 (Dashboard)
    staff = models.ForeignKey(Staff, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tasks')

    # Issue Details
    item_type = models.CharField(max_length=50, choices=ITEM_CHOICES)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='Normal')
    description = models.TextField()
    image = models.ImageField(upload_to='maintenance_images/', blank=True, null=True)

    # Status & Tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Pending')
    date_submitted = models.DateTimeField(auto_now_add=True)
    date_updated = models.DateTimeField(auto_now=True)

    # Feedback Loop (完成后学生的评价)
    remark = models.TextField(blank=True)
    rating = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)], 
        null=True, blank=True
    )
    comment = models.TextField(blank=True)

    # 🆕 优化：让后台列表显示出单号、类型和状态，方便管理员快速扫视
    def __str__(self):
        return f"Req #{self.id} - {self.item_type} ({self.status})"

# ... 上面是 Room, Student, Staff, MaintenanceRequest 的定义 ...

# =========================================================
# 🆕 NEW: 留言板功能 (用于替代 WebSocket Chat Feature)
# =========================================================
class RequestComment(models.Model):
    maintenance_request = models.ForeignKey(
        MaintenanceRequest,
        on_delete=models.CASCADE,
        related_name='comments'   # 统一使用 'comments'
    )
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.author.username} on Req #{self.maintenance_request.id}"