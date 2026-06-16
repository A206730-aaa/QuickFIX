from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('submit/', views.submit_request, name='submit_request'),
    path('status/', views.view_status, name='view_status'),
    path('register/', views.register_student, name='register'),
    path('get-rooms/', views.get_rooms_by_block, name='get_rooms'),
    path('request/<int:request_id>/', views.request_detail, name='request_detail'),
    path('add-comment/<int:request_id>/', views.add_comment, name='add_comment'),
    path('staff/dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('request/<int:request_id>/update/<str:new_status>/', views.update_status, name='update_status'),
      path('staff/login/', views.staff_login, name='staff_login'),
      path('request/<int:request_id>/assign/', views.assign_staff, name='assign_staff'),

]