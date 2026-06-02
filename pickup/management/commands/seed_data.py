# pickup/management/commands/seed_data.py

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from pickup.models import PickupSchedule, QueueEntry, Notification
from datetime import date, timedelta
import random
import uuid

class Command(BaseCommand):
    help = 'Seed database with dummy data'
    
    def handle(self, *args, **kwargs):
        # Buat user demo jika belum ada
        demo_user, created = User.objects.get_or_create(
            username='john@company.com',
            defaults={
                'email': 'john@company.com',
                'first_name': 'John',
                'last_name': 'Doe'
            }
        )
        if created:
            demo_user.set_password('demo123')
            demo_user.save()
            self.stdout.write('Demo user created: john@company.com / demo123')
        
        # Buat 2 user tambahan
        user2, _ = User.objects.get_or_create(username='sarah@company.com', defaults={'email': 'sarah@company.com'})
        if _:
            user2.set_password('demo123')
            user2.save()
            
        # Buat PickupSchedule untuk demo_user
        schedule, created = PickupSchedule.objects.get_or_create(
            reference='REF-20260524-001',
            defaults={
                'user': demo_user,
                'item_name': 'Laptop Package #1P_2-045',
                'item_location': 'Zone B, Day 2',
                'pickup_date': date(2026, 5, 25),
                'time_window': '10:00 AM - 12:00 PM',
                'weight': 2.4,
                'status': 'active'
            }
        )
        
        if created:
            self.stdout.write('Pickup schedule created')
            
        # Buat QueueEntry aktif untuk demo_user
        queue, created = QueueEntry.objects.get_or_create(
            queue_number='A-058',
            defaults={
                'user': demo_user,
                'schedule': schedule,
                'position': 15,
                'estimated_wait_minutes': 12,
                'counter_assigned': 'B',
                'status': 'waiting',
                'total_processed_before': 63  # persentase
            }
        )
        
        # History pickup (completed)
        history_items = [
            ('Q-1042', 'Electronics Package', date(2026,5,24), '10:32 AM', 2.4, 'completed'),
            ('Q-1038', 'Office Supplies Box', date(2026,5,23), '2:15 PM', 5.1, 'completed'),
            ('Q-1029', 'Furniture Parts', date(2026,5,21), '11:50 AM', 12.8, 'completed'),
            ('Q-1017', 'Medical Equipment', date(2026,5,19), '9:05 AM', 3.2, 'completed'),
            ('Q-1009', 'Computer Peripherals', date(2026,5,16), '3:40 PM', 1.8, 'completed'),
        ]
        
        for q_num, item, dt, tm, w, st in history_items:
            hist_schedule, _ = PickupSchedule.objects.get_or_create(
                reference=f'REF-{q_num}',
                defaults={
                    'user': demo_user,
                    'item_name': item,
                    'pickup_date': dt,
                    'time_window': tm,
                    'weight': w,
                    'status': 'completed'
                }
            )
            QueueEntry.objects.get_or_create(
                queue_number=q_num,
                defaults={
                    'user': demo_user,
                    'schedule': hist_schedule,
                    'status': 'completed',
                    'estimated_wait_minutes': random.randint(5, 20)
                }
            )
        
        # Notifikasi
        notifications = [
            ('Your queue A-058 is now active', False),
            ('Pickup Q-1042 completed successfully', False),
            ('Estimated wait extended by 5 minutes', False),
        ]
        
        for msg, read in notifications:
            Notification.objects.get_or_create(
                user=demo_user,
                message=msg,
                defaults={'is_read': read}
            )
        
        self.stdout.write(self.style.SUCCESS('Database seeded successfully!'))