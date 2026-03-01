from redis import asyncio
import time
from src.config import RedisConfig, KafkaConfig
from telethon.tl.custom.message import Message
from aiokafka import AIOKafkaProducer
import json

class MessagesCache:
    """
    Redis based cache for channel's messages.
    """

    def __init__(self, config: RedisConfig):
        self._r = asyncio.Redis(
            host=config.redis_host.get_secret_value(),
            port=int(config.redis_port.get_secret_value()),
            username=config.redis_user.get_secret_value(),
            password=config.redis_user_password.get_secret_value(),
            db=int(config.redis_db.get_secret_value()),
            encoding='utf-8',
            decode_responses=True
        )

        self._ttl = int(config.redis_ttl.get_secret_value())
        self._producer: AIOKafkaProducer | None = None

    def define_producer(self, config: KafkaConfig):
        self._producer = AIOKafkaProducer(bootstrap_servers=config.kafka_url.get_secret_value())

    async def start(self):
        if not self._producer:
            raise ValueError('You must define producer before start!')

        await self._producer.start()
        await self.check_redis_connection()

    async def stop(self):
        if self._producer:
            await self._producer.stop()

        await self._r.aclose()

    async def add_message(self, message: Message) -> bool:
        """
        Caches unique messages to Redis and sends them to Kafka.

        Args:
            message (Message): Telethon message

        Returns:
            True if success, False if not.
        """

        if not self._producer:
            raise ValueError('You must define producer before start!')

        if not await self.check_redis_connection():
            print("Can't connect to Redis!")
            return False

        channel_id = str(message.peer_id.channel_id)
        msg_id = str(message.id)
        now = int(time.time())
        expiration_time = now + self._ttl

        async with self._r.pipeline(transaction=True) as pipe:
            pipe.zadd(channel_id, {msg_id : expiration_time}, nx=True)
            pipe.zremrangebyscore(channel_id, 0, now)
            results = await pipe.execute()

        if results[0] == 0:
            print(f'{msg_id} already in {channel_id}!')
            return False

        msg_data = json.dumps(message.to_dict(), default=str).encode('utf-8')
        await self._producer.send_and_wait('messages', msg_data)

        print(f'Added {msg_id} to {channel_id}')
        return True

    async def check_redis_connection(self) -> bool:
        return await self._r.ping()