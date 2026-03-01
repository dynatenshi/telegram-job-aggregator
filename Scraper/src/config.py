from pydantic import SecretStr, Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class ConfigBase(BaseSettings):
    """
    Base for configs. Sets default .env settings.

    Attributes:
        model_config (SettingsConfigDict): .env settings.
    """
    model_config = SettingsConfigDict(
        env_file='../.env', env_file_encoding='utf-8', extra='ignore'
    )

class TelegramConfig(ConfigBase):
    """
    Config for telegram integration.

    Attributes:
        model_config (SettingsConfigDict): 'TG_' prefix.
        api_id (SecretStr)
        api_hash (SecretStr)
        user_name (SecretStr | None): Username required for phone login.
        user_phone (SecretStr | None): Phone number for phone login.
        default_login_method (str): Defaults to QR code.
        channel_links (list[str]): Channels to parse.
        max_messages (int): Amount of messages to parse from each channel. Defaults to 100.
    """
    model_config = SettingsConfigDict(env_prefix='TG_')

    api_id: SecretStr
    api_hash: SecretStr
    user_name: SecretStr = Field(default=None)
    user_phone: SecretStr = Field(default=None)
    default_login_method: str = Field(default="QR")
    channel_links: list[str]
    max_messages: int = Field(default=100)

    @model_validator(mode='after')
    def check_user_credentials(self):
        """
        Checks user_name and user_phone if login_method is not QR.
        """
        if self.default_login_method.upper() != "QR":
            if not self.user_phone.get_secret_value() or not self.user_name.get_secret_value():
                raise ValueError('User phone and username must be provided for non QR-code login')

        return self

class KafkaConfig(ConfigBase):
    """
    Config for Kafka integration.

    Attributes:
        model_config (SettingsConfigDict): 'KF_' prefix.
        kafka_url (SecretStr)
    """
    model_config = SettingsConfigDict(env_prefix='KF_')

    kafka_url: SecretStr

class RedisConfig(ConfigBase):
    """
    Config for Redis integration.

    Attributes:
        redis_host (SecretStr)
        redis_port (SecretStr)
        redis_db (SecretStr)
        redis_password (SecretStr)
        redis_user (SecretStr)
        redis_user_password (SecretStr)
        redis_ttl (SecretStr): Time in seconds before data deletion.
    """

    model_config = SettingsConfigDict(env_prefix='RD_')

    redis_host: SecretStr = Field(default='localhost')
    redis_port: SecretStr = Field(default='6079')
    redis_db: SecretStr = Field(default=0)
    redis_password: SecretStr
    redis_user: SecretStr
    redis_user_password: SecretStr
    redis_ttl: SecretStr

class Config(BaseSettings):
    """
    Index config from which every necessary config can be granted.

    Attributes:
        telegram (TelegramConfig): Telegram config.
        kafka (KafkaConfig): Kafka config.
        redis (RedisConfig): Redis config.
    """
    telegram: TelegramConfig = Field(default_factory=TelegramConfig)
    kafka: KafkaConfig = Field(default_factory=KafkaConfig)
    redis: RedisConfig = Field(default_factory=RedisConfig)

    @classmethod
    def load(cls) -> "Config":
        return cls()