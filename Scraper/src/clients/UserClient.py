from telethon import TelegramClient
from src.config import TelegramConfig
from qrcode import QRCode
from PIL import Image
import os

class UserClient(TelegramClient):
    """
    Implementation of TelegramClient that contains all settings
    for user client and necessary user data.

    Attributes:
        username (SecretStr | None): Username for phone login.
        user_phone (SecretStr | None): Phone for phone login.

    """
    def __init__(self, config: TelegramConfig):
        super().__init__(
            session='user',
            api_id=int(config.api_id.get_secret_value()),
            api_hash=config.api_hash.get_secret_value(),
            auto_reconnect=True
        )

        self.username = config.user_name
        self.user_phone = config.user_phone

        self.is_custom_client = True

    async def qr_code_login(self):
        """
        Method for QR code login. Generates image that can be scanned for login.
        """

        QR_IMAGE_NAME = "my_qr.png"

        qr_login = await self.qr_login()
        qr = QRCode()
        qr.add_data(qr_login.url)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")
        img.save(QR_IMAGE_NAME)

        qr_image = Image.open(QR_IMAGE_NAME)
        qr_image.show()

        print('Waiting for qr code...')

        try:
            await qr_login.wait(timeout=300)
        except TimeoutError:
            print('Timeout for QR code!')
        except Exception as e:
            print(f'Error: {e}')
        finally:
            os.remove(QR_IMAGE_NAME)