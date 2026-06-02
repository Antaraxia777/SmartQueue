# C:\queue_system\pickup\models.py

from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
import uuid

class PickupSchedule(models.Model):
    CATEGORY_CHOICES = [
        ('electronics', 'Elektronik'),
        ('furniture', 'Furniture'),
        ('medical', 'Alat Medis'),
        ('office', 'Perlengkapan Kantor'),
        ('other', 'Lainnya'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pickup_schedules')
    item_name = models.CharField(max_length=200)
    item_location = models.CharField(max_length=200, default='Warehouse A')
    pickup_date = models.DateField()
    time_window = models.CharField(max_length=100)  # e.g., "10:00 AM - 12:00 PM"
    reference = models.CharField(max_length=100, unique=True)
    weight = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='other')
    quantity = models.PositiveIntegerField(default=1, help_text="Jumlah koli")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.reference} - {self.user.username}"
    
    class Meta:
        ordering = ['-pickup_date', '-created_at']


class QueueEntry(models.Model):
    STATUS_CHOICES = [
        ('waiting', 'Waiting'),
        ('called', 'Called'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='queue_entries')
    schedule = models.ForeignKey(PickupSchedule, on_delete=models.SET_NULL, null=True, blank=True)
    queue_number = models.CharField(max_length=20, unique=True)
    position = models.IntegerField(default=0)
    estimated_wait_minutes = models.IntegerField(default=0)
    counter_assigned = models.CharField(max_length=10, blank=True, null=True)  # e.g., "A", "B"
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='waiting')
    total_processed_before = models.IntegerField(default=0)  # untuk progress percentage
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.queue_number} - {self.user.username} ({self.status})"
    
    class Meta:
        ordering = ['-created_at']


class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=500)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username}: {self.message[:50]}"
    
    class Meta:
        ordering = ['-created_at']


class UserActivityLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=100)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.action} at {self.timestamp}"


class Counter(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('offline', 'Offline'),
    ]
    
    name = models.CharField(max_length=5, unique=True)  # A, B, C, D
    staff_name = models.CharField(max_length=100, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='inactive')
    current_queue = models.ForeignKey(
        'QueueEntry', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='assigned_counter'
    )
    avg_processing_time = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    satisfaction_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    abandonment_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0.0)
    total_processed = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Counter {self.name} ({self.get_status_display()})"
    
    class Meta:
        ordering = ['name']