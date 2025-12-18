from channels.generic.websocket import AsyncJsonWebsocketConsumer
from channels.db import database_sync_to_async
from .models import Notification, UserNotificationSettings
from asgiref.sync import sync_to_async
import json

class NotificationConsumer(AsyncJsonWebsocketConsumer):
    async def connect(self):
        """
        Called when the websocket is handshaking as part of initial connection.
        """
        # Get the user
        if self.scope["user"].is_anonymous:
            await self.close()
        else:
            # Add the user to their personal notification group
            await self.channel_layer.group_add(
                f"user-notifications-{self.scope['user'].id}",
                self.channel_name
            )
            await self.accept()

    async def disconnect(self, close_code):
        """
        Called when the WebSocket closes for any reason.
        """
        if not self.scope["user"].is_anonymous:
            # Remove from notification group on disconnect
            await self.channel_layer.group_discard(
                f"user-notifications-{self.scope['user'].id}",
                self.channel_name
            )

    async def receive_json(self, content):
        """
        Called when we get a text frame from the client.
        """
        command = content.get("command", None)
        if command == "mark_read":
            notification_id = content.get("notification_id", None)
            if notification_id:
                success = await self.mark_notification_read(notification_id)
                if success:
                    await self.send_json({
                        "type": "notification.read",
                        "notification_id": notification_id
                    })

    async def notification_message(self, event):
        """
        Called when a notification needs to be sent to the client.
        """
        # Send the notification data to the client
        await self.send_json(event["data"])

    @database_sync_to_async
    def mark_notification_read(self, notification_id):
        """
        Mark a notification as read.
        """
        try:
            notification = Notification.objects.get(
                id=notification_id,
                user=self.scope["user"]
            )
            notification.mark_as_read()
            return True
        except Notification.DoesNotExist:
            return False

    @classmethod
    async def notify_user(cls, user_id, notification_data):
        """
        Class method to send a notification to a specific user.
        """
        from channels.layers import get_channel_layer
        channel_layer = get_channel_layer()
        
        await channel_layer.group_send(
            f"user-notifications-{user_id}",
            {
                "type": "notification.message",
                "data": notification_data
            }
        )