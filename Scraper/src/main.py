import asyncio
from src.config import Config
from src.clients.UserClient import UserClient
from src.cache.MessagesCache import MessagesCache

config = Config()
tg_config = config.telegram
cache = MessagesCache(config.redis)

async def main(args = None):
    if not args:
        auth = tg_config.default_login_method
    else:
        auth = args.login_method

    await start_client(auth)

async def start_client(auth_method: str):
    client = UserClient(tg_config)

    await client.connect()
    if not await client.is_user_authorized():
        if auth_method == "QR":
            await client.qr_code_login()
        elif auth_method == "Code":
            await client.start(client.user_phone.get_secret_value())

    print('Client started')

    cache.define_producer(config.kafka)
    await cache.start()
    print('Producer started!')

    try:
        for channel in tg_config.channel_links:
            channel_data = await client.get_entity(channel)
            print(f'Reading messages of: "{channel_data.title}" {channel}')
            async for message in client.iter_messages(channel_data, limit=int(tg_config.max_messages)):
                if await cache.add_message(message):
                    print(f'{message.id} sent to Kafka!')

    except Exception as e:
        print(f'Error during scraping: {e}')
    finally:
        print('Ending scraping...')
        await cache.stop()
        await client.disconnect()
        print('Scrapping done.')

if __name__ == '__main__':
    asyncio.run(main())