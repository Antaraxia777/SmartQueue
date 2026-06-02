# C:\queue_system\pickup\views.py

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Count, Q, Avg
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from datetime import datetime, timedelta
import random
import json

from .models import PickupSchedule, QueueEntry, Notification, Counter
from .forms import CounterForm

# ========== AUTHENTICATION VIEWS ==========
def login_view(request):
    if request.user.is_authenticated:
        if request.user.is_staff:
            return redirect('pickup:admin_dashboard')
        else:
            return redirect('pickup:dashboard')
    
    if request.method == 'POST':
        email_or_username = request.POST.get('email')
        password = request.POST.get('password')
        remember = request.POST.get('remember')
        
        try:
            user_obj = User.objects.get(email=email_or_username)
        except User.DoesNotExist:
            try:
                user_obj = User.objects.get(username=email_or_username)
            except User.DoesNotExist:
                user_obj = None
        
        if user_obj is not None:
            user = authenticate(request, username=user_obj.username, password=password)
            if user is not None:
                login(request, user)
                if not remember:
                    request.session.set_expiry(0)
                else:
                    request.session.set_expiry(30 * 24 * 60 * 60)
                
                if user.is_staff:
                    return redirect('pickup:admin_dashboard')
                else:
                    return redirect('pickup:dashboard')
            else:
                messages.error(request, 'Invalid email or password')
        else:
            # Demo mode: buat user biasa
            new_user = User.objects.create_user(username=email_or_username, email=email_or_username, password=password)
            new_user.first_name = email_or_username.split('@')[0]
            new_user.save()
            login(request, new_user)
            return redirect('pickup:dashboard')
    
    return render(request, 'pickup/login.html')

def signup_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        password2 = request.POST.get('password2')
        
        if not email or not password:
            messages.error(request, 'Email dan password harus diisi')
            return render(request, 'pickup/signup.html')
        
        if password != password2:
            messages.error(request, 'Password dan konfirmasi password tidak cocok')
            return render(request, 'pickup/signup.html')
        
        if len(password) < 6:
            messages.error(request, 'Password minimal 6 karakter')
            return render(request, 'pickup/signup.html')
        
        if User.objects.filter(username=email).exists():
            messages.error(request, 'Email sudah terdaftar')
            return render(request, 'pickup/signup.html')
        
        user = User.objects.create_user(username=email, email=email, password=password)
        user.first_name = email.split('@')[0]
        user.save()
        login(request, user)
        messages.success(request, 'Pendaftaran berhasil! Selamat datang.')
        return redirect('pickup:dashboard')
    
    return render(request, 'pickup/signup.html')

def logout_view(request):
    logout(request)
    return redirect('pickup:login')

# ========== USER DASHBOARD & FEATURES ==========
@login_required
def dashboard(request):
    user = request.user
    
    total_pickups = PickupSchedule.objects.filter(user=user).count()
    completed_pickups = PickupSchedule.objects.filter(user=user, status='completed').count()
    completion_rate = (completed_pickups / total_pickups * 100) if total_pickups > 0 else 0
    
    avg_wait_qs = QueueEntry.objects.filter(user=user, status='completed').aggregate(Avg('estimated_wait_minutes'))
    avg_wait_time = avg_wait_qs['estimated_wait_minutes__avg'] or 0
    
    current_month = timezone.now().month
    current_year = timezone.now().year
    this_month_pickups = PickupSchedule.objects.filter(
        user=user,
        pickup_date__year=current_year,
        pickup_date__month=current_month
    ).count()
    pending_this_month = PickupSchedule.objects.filter(
        user=user,
        pickup_date__year=current_year,
        pickup_date__month=current_month,
        status='pending'
    ).count()
    
    active_queue = QueueEntry.objects.filter(user=user, status='waiting').first()
    if active_queue:
        progress_percent = active_queue.total_processed_before if active_queue.total_processed_before else 0
    else:
        active_queue = None
        progress_percent = 0
    
    upcoming_schedule = PickupSchedule.objects.filter(
        user=user,
        status__in=['pending', 'active']
    ).order_by('pickup_date').first()
    
    notifications = Notification.objects.filter(user=user)[:5]
    
    history = QueueEntry.objects.filter(user=user, status='completed').order_by('-created_at')[:5]
    for h in history:
        if h.schedule:
            h.item_name = h.schedule.item_name
            h.weight = h.schedule.weight
            h.pickup_date = h.schedule.pickup_date
            h.time_window = h.schedule.time_window
        else:
            h.item_name = 'Unknown Item'
            h.weight = '--'
    
    context = {
        'total_pickups': total_pickups,
        'completed_pickups': completed_pickups,
        'completion_rate': round(completion_rate, 1),
        'avg_wait_time': round(avg_wait_time),
        'this_month_pickups': this_month_pickups,
        'pending_this_month': pending_this_month,
        'active_queue': active_queue,
        'progress_percent': progress_percent,
        'upcoming_schedule': upcoming_schedule,
        'notifications': notifications,
        'history': history,
        'current_date': timezone.now(),
    }
    return render(request, 'pickup/dashboard.html', context)

@login_required
def my_queue(request):
    queues = QueueEntry.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'pickup/my_queue.html', {
        'queues': queues,
        'current_date': timezone.now(),
    })

@login_required
def history(request):
    histories = QueueEntry.objects.filter(user=request.user, status='completed').order_by('-created_at')
    return render(request, 'pickup/history.html', {
        'histories': histories,
        'current_date': timezone.now(),
    })

@login_required
def settings_view(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '')
        if full_name:
            name_parts = full_name.split(' ', 1)
            request.user.first_name = name_parts[0]
            request.user.last_name = name_parts[1] if len(name_parts) > 1 else ''
            request.user.save()
            messages.success(request, 'Profil berhasil diperbarui')
        else:
            messages.error(request, 'Nama tidak boleh kosong')
        return redirect('pickup:settings')
    return render(request, 'pickup/settings.html', {
        'current_date': timezone.now(),
    })

@login_required
def exit_wait(request, queue_id):
    try:
        queue = QueueEntry.objects.get(id=queue_id, user=request.user)
        if queue.status == 'waiting':
            queue.status = 'cancelled'
            queue.save()
            messages.info(request, f'You have exited queue {queue.queue_number}')
    except QueueEntry.DoesNotExist:
        messages.error(request, 'Queue not found')
    return redirect('pickup:dashboard')

@login_required
def cancel_queue(request, queue_id):
    try:
        queue = QueueEntry.objects.get(id=queue_id, user=request.user)
        if queue.status == 'waiting':
            queue.status = 'cancelled'
            queue.save()
            messages.warning(request, f'Queue {queue.queue_number} cancelled')
        else:
            messages.error(request, 'Cannot cancel completed or already cancelled queue')
    except QueueEntry.DoesNotExist:
        messages.error(request, 'Queue not found')
    return redirect('pickup:my_queue')

@login_required
def refresh_queue(request):
    active_queue = QueueEntry.objects.filter(user=request.user, status='waiting').first()
    if active_queue:
        active_queue.position = max(0, active_queue.position - random.randint(1, 3))
        active_queue.estimated_wait_minutes = max(0, active_queue.estimated_wait_minutes - random.randint(1, 5))
        active_queue.save()
        messages.success(request, 'Queue status refreshed')
    else:
        messages.info(request, 'No active queue to refresh')
    return redirect('pickup:dashboard')

# ========== AMBIL ANTRIAN (CREATE QUEUE) ==========
@login_required
def create_queue(request):
    if request.method == 'POST':
        item_name = request.POST.get('item_name')
        location = request.POST.get('location')
        category = request.POST.get('category', 'other')
        quantity = request.POST.get('quantity', 1)
        
        if not item_name:
            messages.error(request, "Nama barang harus diisi")
            return redirect('pickup:dashboard')
        
        try:
            quantity = int(quantity)
        except:
            quantity = 1
        
        reference = f"REF-{timezone.now().strftime('%Y%m%d%H%M%S')}-{request.user.id}"
        schedule = PickupSchedule.objects.create(
            user=request.user,
            item_name=item_name,
            item_location=location or 'Warehouse A',
            pickup_date=timezone.now().date(),
            time_window="As soon as possible",
            reference=reference,
            status='pending',
            category=category,
            quantity=quantity
        )
        
        active_counter = Counter.objects.filter(status='active').first()
        counter_name = active_counter.name if active_counter else 'A'
        
        last_queue = QueueEntry.objects.order_by('-id').first()
        if last_queue and last_queue.queue_number:
            try:
                num = int(last_queue.queue_number.split('-')[-1]) + 1
            except:
                num = 1
        else:
            num = 1
        queue_number = f"{counter_name}-{num:03d}"
        
        queue = QueueEntry.objects.create(
            user=request.user,
            schedule=schedule,
            queue_number=queue_number,
            position=QueueEntry.objects.filter(status='waiting').count() + 1,
            estimated_wait_minutes=random.randint(2, 15),
            counter_assigned=counter_name,
            status='waiting',
            total_processed_before=random.randint(10, 50)
        )
        
        messages.success(request, f"Antrian berhasil! Nomor antrian Anda: {queue_number}")
        return redirect('pickup:dashboard')
    return redirect('pickup:dashboard')

# ========== API UNTUK USER (REAL-TIME) ==========
@login_required
def user_queue_status_api(request):
    queue = QueueEntry.objects.filter(user=request.user, status='waiting').first()
    if queue:
        return JsonResponse({
            'has_queue': True,
            'queue_number': queue.queue_number,
            'queue_id': queue.id,
            'position': queue.position,
            'progress': queue.total_processed_before,
            'est_wait': queue.estimated_wait_minutes,
            'counter': queue.counter_assigned or 'A'
        })
    return JsonResponse({'has_queue': False})

@login_required
def user_notifications_api(request):
    notif = Notification.objects.filter(user=request.user, is_read=False)[:5]
    data = [{'message': n.message, 'time': n.created_at.strftime('%H:%M')} for n in notif]
    return JsonResponse({'notifications': data})

@login_required
def user_schedule_api(request):
    schedule = PickupSchedule.objects.filter(
        user=request.user, 
        status__in=['pending', 'active']
    ).order_by('pickup_date').first()
    if schedule:
        return JsonResponse({
            'has_schedule': True,
            'item_name': schedule.item_name,
            'category': schedule.get_category_display(),
            'quantity': schedule.quantity,
            'location': schedule.item_location,
            'pickup_date': schedule.pickup_date.strftime('%Y-%m-%d'),
            'time_window': schedule.time_window,
            'reference': schedule.reference,
        })
    return JsonResponse({'has_schedule': False})

# ========== ADMIN DASHBOARD ==========
@login_required
def admin_dashboard(request):
    if not request.user.is_staff:
        messages.error(request, "Akses admin ditolak.")
        return redirect('pickup:dashboard')
    
    total_queues = QueueEntry.objects.count()
    completed = QueueEntry.objects.filter(status='completed').count()
    waiting = QueueEntry.objects.filter(status='waiting').count()
    active = QueueEntry.objects.filter(status='called').count()
    cancelled = QueueEntry.objects.filter(status='cancelled').count()
    
    completed_rate = round((completed / total_queues) * 100) if total_queues else 0
    waiting_percent = round((waiting / total_queues) * 100) if total_queues else 0
    cancelled_percent = round((cancelled / total_queues) * 100) if total_queues else 0
    
    today = timezone.now().date()
    queues_today = QueueEntry.objects.filter(created_at__date=today)
    hours = [8, 9, 10, 11, 12, 13, 14, 15]
    volume = []
    for h in hours:
        count = queues_today.filter(created_at__hour=h).count()
        volume.append(count)
    
    activities = QueueEntry.objects.select_related('user').order_by('-updated_at')[:5]
    all_queues = QueueEntry.objects.select_related('user', 'schedule').order_by('-created_at')[:8]
    
    counters = Counter.objects.all()
    
    context = {
        'total_queues': total_queues,
        'completed_rate': completed_rate,
        'waiting_percent': waiting_percent,
        'cancelled_percent': cancelled_percent,
        'volume': volume,
        'activities': activities,
        'queues': all_queues,
        'breakdown': {
            'completed': completed,
            'waiting': waiting,
            'active': active,
            'cancelled': cancelled,
        },
        'counters': counters,
        'current_date': timezone.now(),
    }
    return render(request, 'pickup/admin_dashboard.html', context)

# ========== ADMIN: CREATE SCHEDULE ==========
@login_required
def admin_create_schedule(request):
    if not request.user.is_staff:
        return redirect('pickup:dashboard')
    if request.method == 'POST':
        user_id = request.POST.get('user')
        item_name = request.POST.get('item_name')
        location = request.POST.get('location')
        pickup_date = request.POST.get('pickup_date')
        time_window = request.POST.get('time_window')
        category = request.POST.get('category')
        quantity = request.POST.get('quantity', 1)
        reference = f"ADM-{timezone.now().strftime('%Y%m%d%H%M%S')}"
        
        try:
            user = User.objects.get(id=user_id)
            schedule = PickupSchedule.objects.create(
                user=user,
                item_name=item_name,
                item_location=location or 'Warehouse A',
                pickup_date=pickup_date,
                time_window=time_window or '08:00 - 17:00',
                reference=reference,
                status='pending',
                category=category,
                quantity=quantity
            )
            messages.success(request, f"Jadwal pickup untuk {user.username} berhasil dibuat.")
        except Exception as e:
            messages.error(request, f"Gagal: {e}")
        return redirect('pickup:admin_dashboard')
    users = User.objects.all()
    return render(request, 'pickup/admin/create_schedule.html', {'users': users})

# ========== ADMIN: SEND NOTIFICATION ==========
@login_required
def admin_send_notification(request):
    if not request.user.is_staff:
        return redirect('pickup:dashboard')
    if request.method == 'POST':
        user_id = request.POST.get('user')
        message = request.POST.get('message')
        try:
            if user_id == 'all':
                for u in User.objects.all():
                    Notification.objects.create(user=u, message=message)
                messages.success(request, "Notifikasi dikirim ke semua user.")
            else:
                user = User.objects.get(id=user_id)
                Notification.objects.create(user=user, message=message)
                messages.success(request, f"Notifikasi dikirim ke {user.username}")
        except Exception as e:
            messages.error(request, f"Gagal: {e}")
        return redirect('pickup:admin_dashboard')
    users = User.objects.all()
    return render(request, 'pickup/admin/send_notification.html', {'users': users})

# ========== CRUD COUNTER (ADMIN) ==========
@login_required
def counter_list(request):
    if not request.user.is_staff:
        messages.error(request, "Akses admin ditolak.")
        return redirect('pickup:dashboard')
    counters = Counter.objects.all()
    return render(request, 'pickup/admin/counter_list.html', {'counters': counters})

@login_required
def counter_create(request):
    if not request.user.is_staff:
        return redirect('pickup:dashboard')
    if request.method == 'POST':
        form = CounterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Counter berhasil ditambahkan.")
            return redirect('pickup:counter_list')
        else:
            messages.error(request, "Terjadi kesalahan. Periksa kembali data Anda.")
    else:
        form = CounterForm()
    return render(request, 'pickup/admin/counter_create.html', {'form': form, 'title': 'Tambah Counter'})

@login_required
def counter_edit(request, pk):
    if not request.user.is_staff:
        return redirect('pickup:dashboard')
    counter = get_object_or_404(Counter, pk=pk)
    if request.method == 'POST':
        form = CounterForm(request.POST, instance=counter)
        if form.is_valid():
            form.save()
            messages.success(request, "Counter berhasil diupdate.")
            return redirect('pickup:counter_list')
        else:
            messages.error(request, "Terjadi kesalahan. Periksa kembali data Anda.")
    else:
        form = CounterForm(instance=counter)
    return render(request, 'pickup/admin/counter_edit.html', {'form': form, 'title': 'Edit Counter', 'counter': counter})

@login_required
def counter_toggle(request, pk):
    if not request.user.is_staff:
        return redirect('pickup:dashboard')
    counter = get_object_or_404(Counter, pk=pk)
    if counter.status == 'active':
        counter.status = 'inactive'
    else:
        counter.status = 'active'
    counter.save()
    messages.success(request, f"Status Counter {counter.name} diubah menjadi {counter.get_status_display()}.")
    return redirect('pickup:counter_list')

@login_required
def counter_delete(request, pk):
    if not request.user.is_staff:
        return redirect('pickup:dashboard')
    counter = get_object_or_404(Counter, pk=pk)
    if request.method == 'POST':
        counter.delete()
        messages.success(request, "Counter berhasil dihapus.")
        return redirect('pickup:counter_list')
    return render(request, 'pickup/admin/counter_confirm_delete.html', {'counter': counter})

# ========== QUEUE MANAGEMENT (REAL-TIME) ==========
@login_required
def queue_management(request):
    if not request.user.is_staff:
        return redirect('pickup:dashboard')
    counters = Counter.objects.all()
    return render(request, 'pickup/admin/queue_management.html', {'counters': counters})

@login_required
def queue_data_api(request):
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    queues = QueueEntry.objects.select_related('user', 'schedule').all().order_by('-created_at')
    data = []
    for q in queues:
        data.append({
            'id': q.id,
            'queue_number': q.queue_number,
            'customer': q.user.get_full_name() or q.user.username,
            'item': q.schedule.item_name if q.schedule else '-',
            'status': q.status,
            'time': q.created_at.strftime('%H:%M'),
            'counter': q.counter_assigned or '-',
        })
    return JsonResponse({'queues': data})

@login_required
@csrf_exempt
def queue_cancel_api(request, queue_id):
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    try:
        queue = QueueEntry.objects.get(id=queue_id)
        if queue.status in ['waiting', 'called']:
            queue.status = 'cancelled'
            queue.save()
            return JsonResponse({'success': True})
    except QueueEntry.DoesNotExist:
        pass
    return JsonResponse({'error': 'Gagal membatalkan'}, status=400)

@login_required
@csrf_exempt
def queue_assign_api(request, queue_id):
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    if request.method == 'POST':
        try:
            body = json.loads(request.body)
            counter_name = body.get('counter')
            if not counter_name:
                return JsonResponse({'error': 'Counter name required'}, status=400)
            queue = QueueEntry.objects.get(id=queue_id)
            queue.counter_assigned = counter_name
            queue.status = 'called'
            queue.save()

            # Update the selected counter model if it exists
            counter = Counter.objects.filter(name=counter_name).first()
            if counter:
                counter.current_queue = queue
                counter.status = 'active'
                counter.save()

            return JsonResponse({'success': True})
        except QueueEntry.DoesNotExist:
            return JsonResponse({'error': 'Queue not found'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Invalid method'}, status=405)

# ========== PICKUP DATA (REAL-TIME) ==========
@login_required
def pickup_data(request):
    if not request.user.is_staff:
        return redirect('pickup:dashboard')
    return render(request, 'pickup/admin/pickup_data.html')

@login_required
def pickup_data_api(request):
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    schedules = PickupSchedule.objects.select_related('user').all().order_by('-pickup_date', '-created_at')
    data = []
    for s in schedules:
        data.append({
            'id': s.id,
            'reference': s.reference,
            'customer': s.user.get_full_name() or s.user.username,
            'item_name': s.item_name,
            'location': s.item_location,
            'pickup_date': s.pickup_date.strftime('%Y-%m-%d'),
            'time_window': s.time_window,
            'weight': str(s.weight) if s.weight else '-',
            'status': s.status,
            'created_at': s.created_at.strftime('%H:%M'),
            'category': s.get_category_display(),
            'quantity': s.quantity,
        })
    return JsonResponse({'pickups': data})

@login_required
@csrf_exempt
def pickup_update_status_api(request, pickup_id):
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    if request.method == 'POST':
        try:
            body = json.loads(request.body)
            new_status = body.get('status')
            if new_status not in ['pending', 'active', 'completed', 'cancelled']:
                return JsonResponse({'error': 'Invalid status'}, status=400)
            pickup = PickupSchedule.objects.get(id=pickup_id)
            pickup.status = new_status
            pickup.save()
            return JsonResponse({'success': True})
        except PickupSchedule.DoesNotExist:
            return JsonResponse({'error': 'Pickup not found'}, status=404)
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=400)
    return JsonResponse({'error': 'Invalid method'}, status=405)

# ========== USER MANAGEMENT (ADMIN) ==========
@login_required
def user_management(request):
    if not request.user.is_staff:
        return redirect('pickup:dashboard')
    return render(request, 'pickup/admin/users.html')

@login_required
def users_api(request):
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    users = User.objects.all().order_by('-id')[:10]
    data = []
    for u in users:
        data.append({
            'id': u.id,
            'username': u.username,
            'email': u.email,
            'full_name': u.get_full_name(),
            'first_name': u.first_name,
            'last_name': u.last_name,
            'is_staff': u.is_staff,
            'is_active': u.is_active,
            'date_joined': u.date_joined.strftime('%Y-%m-%d %H:%M'),
        })
    return JsonResponse({'users': data})

@login_required
@csrf_exempt
def user_toggle_staff_api(request, user_id):
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    if request.method == 'POST':
        try:
            user = User.objects.get(id=user_id)
            if user.id == request.user.id:
                return JsonResponse({'error': 'Tidak bisa mengubah status sendiri'}, status=400)
            user.is_staff = not user.is_staff
            user.save()
            return JsonResponse({'success': True, 'is_staff': user.is_staff})
        except User.DoesNotExist:
            return JsonResponse({'error': 'User not found'}, status=404)
    return JsonResponse({'error': 'Invalid method'}, status=405)

# ========== REPORTS (ADMIN) ==========
@login_required
def reports(request):
    if not request.user.is_staff:
        return redirect('pickup:dashboard')
    
    total_users = User.objects.count()
    total_pickups = PickupSchedule.objects.count()
    total_queues = QueueEntry.objects.count()
    completed_queues = QueueEntry.objects.filter(status='completed').count()
    completion_rate = round((completed_queues / total_queues) * 100) if total_queues else 0
    
    today = timezone.now().date()
    queues_today = QueueEntry.objects.filter(created_at__date=today)
    hours = list(range(0, 24))
    hourly_counts = []
    for h in hours:
        count = queues_today.filter(created_at__hour=h).count()
        hourly_counts.append(count)
    
    pickup_status_counts = {
        'pending': PickupSchedule.objects.filter(status='pending').count(),
        'active': PickupSchedule.objects.filter(status='active').count(),
        'completed': PickupSchedule.objects.filter(status='completed').count(),
        'cancelled': PickupSchedule.objects.filter(status='cancelled').count(),
    }
    
    context = {
        'total_users': total_users,
        'total_pickups': total_pickups,
        'total_queues': total_queues,
        'completion_rate': completion_rate,
        'hourly_counts': hourly_counts,
        'hours': hours,
        'pickup_status_counts': pickup_status_counts,
        'current_date': timezone.now(),
    }
    return render(request, 'pickup/admin/reports.html', context)