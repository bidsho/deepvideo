import json
from channels.generic.websocket import AsyncWebsocketConsumer

class VideoCallConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.meeting_id = self.scope['url_route']['kwargs']['meeting_id']
        self.room_group_name = f'call_{self.meeting_id}'

        # Join room group
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        await self.accept()

    async def disconnect(self, close_code):
        # Leave room group
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    # Receive message from WebSocket (client)
    async def receive(self, text_data):
        data = json.loads(text_data)

        # Broadcast the data payload to everyone else in the group
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_signal',
                'payload': data,
                'sender_channel_name': self.channel_name
            }
        )

    # Receive message from room group
    async def broadcast_signal(self, event):
        # Do NOT echo the message back to the sender
        if self.channel_name != event['sender_channel_name']:
            await self.send(text_data=json.dumps(event['payload']))