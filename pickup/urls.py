# C:\queue_system\pickup\urls.py

from django.urls import path
from . import views

app_name = 'pickup'

urlpatterns = [
    # Autentikasi
    path('', views.login_view, name='login'),
    path('signup/', views.signup_view, name='signup'),
    path('logout/', views.logout_view, name='logout'),
    
    # User dashboard dan fitur
    path('dashboard/', views.dashboard, name='dashboard'),
    path('my-queue/', views.my_queue, name='my_queue'),
    path('history/', views.history, name='history'),
    path('settings/', views.settings_view, name='settings'),
    
    # Aksi antrian user
    path('exit-wait/<int:queue_id>/', views.exit_wait, name='exit_wait'),
    path('cancel-queue/<int:queue_id>/', views.cancel_queue, name='cancel_queue'),
    path('refresh-queue/', views.refresh_queue, name='refresh_queue'),
    
    # Ambil antrian baru (user)
    path('create-queue/', views.create_queue, name='create_queue'),
    
    # API untuk user (real-time)
    path('api/user/queue/status/', views.user_queue_status_api, name='user_queue_status_api'),
    path('api/user/notifications/', views.user_notifications_api, name='user_notifications_api'),
    path('api/user/schedule/', views.user_schedule_api, name='user_schedule_api'),
    
    # Admin dashboard
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    
    # Admin: manajemen jadwal dan notifikasi (diubah dari 'admin/' menjadi 'staff/')
    path('staff/create-schedule/', views.admin_create_schedule, name='admin_create_schedule'),
    path('staff/send-notification/', views.admin_send_notification, name='admin_send_notification'),
    
    # CRUD Counter (admin)
    path('counter-management/', views.counter_list, name='counter_list'),
    path('counter-management/create/', views.counter_create, name='counter_create'),
    path('counter-management/edit/<int:pk>/', views.counter_edit, name='counter_edit'),
    path('counter-management/toggle/<int:pk>/', views.counter_toggle, name='counter_toggle'),
    path('counter-management/delete/<int:pk>/', views.counter_delete, name='counter_delete'),
    
    # Queue Management (real-time)
    path('queue-management/', views.queue_management, name='queue_management'),
    path('api/queues/', views.queue_data_api, name='queue_data_api'),
    path('api/queue/cancel/<int:queue_id>/', views.queue_cancel_api, name='queue_cancel_api'),
    path('api/queue/assign/<int:queue_id>/', views.queue_assign_api, name='queue_assign_api'),
    
    # Pickup Data (real-time)
    path('pickup-data/', views.pickup_data, name='pickup_data'),
    path('api/pickups/', views.pickup_data_api, name='pickup_data_api'),
    path('api/pickup/update/<int:pickup_id>/', views.pickup_update_status_api, name='pickup_update_status_api'),
    
    # User Management (admin)
    path('users/', views.user_management, name='user_management'),
    path('api/users/', views.users_api, name='users_api'),
    path('api/users/toggle-staff/<int:user_id>/', views.user_toggle_staff_api, name='user_toggle_staff_api'),
    
    # Reports (admin)
    path('reports/', views.reports, name='reports'),
]