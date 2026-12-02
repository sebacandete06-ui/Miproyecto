from .models import Notification


def navigation_data(request):
    unread_notifications = 0
    if request.user.is_authenticated:
        unread_notifications = Notification.objects.filter(
            recipient=request.user,
            read=False,
        ).count()
    return {'unread_notifications': unread_notifications}
