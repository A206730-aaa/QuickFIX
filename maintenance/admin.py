from django.contrib import admin
from django.core.mail import send_mail
from .models import Room, Student, Staff, MaintenanceRequest, RequestComment

@admin.action(description='Mark selected requests as Completed')
def mark_as_completed(modeladmin, request, queryset):
    for req in queryset:
        req.status = 'Completed'
        req.save()
        if req.student.user.email:
            send_mail(
                f'QuickFix: Your request #{req.id} status updated',
                'Your request status has changed to Completed.',
                'noreply@quickfix.com',
                [req.student.user.email],
                fail_silently=False,
            )

@admin.register(MaintenanceRequest)
class MaintenanceRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'student', 'item_type', 'status', 'staff', 'date_submitted')
    list_filter = ('status', 'item_type', 'staff', 'date_submitted')
    search_fields = ('student__student_id', 'description')
    list_editable = ('status', 'staff')
    actions = [mark_as_completed]

admin.site.register(Room)
admin.site.register(Student)
admin.site.register(Staff)
admin.site.register(RequestComment)