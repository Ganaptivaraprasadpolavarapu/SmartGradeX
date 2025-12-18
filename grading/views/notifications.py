from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator
from django.db.models import F
import pusher
from django.conf import settings
from ..models import Notification, UserNotificationSettings

# Initialize Pusher
pusher_client = pusher.Pusher(
    app_id=settings.PUSHER_APP_ID,
    key=settings.PUSHER_KEY,
    secret=settings.PUSHER_SECRET,
    cluster=settings.PUSHER_CLUSTER,
    ssl=True
)

@login_required
def notification_list(request):
    """Get paginated list of notifications for the current user."""
    notifications = request.user.notifications.all()
    paginator = Paginator(notifications, 10)  # 10 notifications per page
    page = request.GET.get('page')
    notifications = paginator.get_page(page)
    
    return render(request, 'grading/notifications/list.html', {
        'notifications': notifications
    })

@login_required
@require_http_methods(['POST'])
def mark_notification_read(request, notification_id):
    """Mark a specific notification as read."""
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.mark_as_read()
    
    return JsonResponse({
        'status': 'success',
        'unread_count': request.user.notifications.filter(is_read=False).count()
    })

@login_required
@require_http_methods(['POST'])
def mark_all_read(request):
    """Mark all notifications as read for the current user."""
    request.user.notifications.filter(is_read=False).update(is_read=True)
    
    return JsonResponse({
        'status': 'success',
        'unread_count': 0
    })

@login_required
@require_http_methods(['POST'])
def update_notification_settings(request):
    """Update notification settings for the current user."""
    settings, created = UserNotificationSettings.objects.get_or_create(user=request.user)
    
    settings.email_notifications = request.POST.get('email_notifications') == 'on'
    settings.sms_notifications = request.POST.get('sms_notifications') == 'on'
    settings.push_notifications = request.POST.get('push_notifications') == 'on'
    settings.phone_number = request.POST.get('phone_number')
    settings.save()
    
    return JsonResponse({
        'status': 'success',
        'settings': {
            'email_notifications': settings.email_notifications,
            'sms_notifications': settings.sms_notifications,
            'push_notifications': settings.push_notifications,
            'phone_number': settings.phone_number
        }
    })

def send_notification(user, type, title, message, data=None):
    """Helper function to send a notification to a user."""
    # Create notification in database
    notification = Notification.create_notification(
        user=user,
        type=type,
        title=title,
        message=message,
        data=data
    )
    
    # Get user's notification settings
    settings = UserNotificationSettings.objects.get_or_create(user=user)[0]
    
    # Send real-time notification via Pusher
    pusher_client.trigger(
        f'notifications-{user.id}',
        'new-notification',
        {
            'id': notification.id,
            'type': notification.type,
            'title': notification.title,
            'message': notification.message,
            'data': notification.data,
            'created_at': notification.created_at.isoformat(),
            'unread_count': user.notifications.filter(is_read=False).count()
        }
    )
    
    # Send email notification if enabled
    if settings.email_notifications:
        from django.core.mail import send_mail
        
        send_mail(
            subject=title,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            fail_silently=True
        )
    
    # Send SMS notification if enabled and phone number is set
    if settings.sms_notifications and settings.phone_number:
        # Implement SMS sending here using your preferred SMS gateway
        pass
    
    # Send push notification if enabled
    if settings.push_notifications:
        try:
            from push_notifications.models import GCMDevice, APNSDevice
            
            # Send to Android devices
            gcm_devices = GCMDevice.objects.filter(user=user)
            if gcm_devices.exists():
                gcm_devices.send_message(
                    message,
                    extra={
                        'title': title,
                        'type': type,
                        'data': data
                    }
                )
            
            # Send to iOS devices
            apns_devices = APNSDevice.objects.filter(user=user)
            if apns_devices.exists():
                apns_devices.send_message(
                    message,
                    extra={
                        'title': title,
                        'type': type,
                        'data': data
                    }
                )
        except:
            # Log push notification failure
            pass
    
    return notification