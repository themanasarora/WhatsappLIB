from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./data/library.db"

    whatsapp_access_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_verify_token: str = ""

    google_sheets_credentials_path: str = ""
    google_sheets_spreadsheet_id: str = ""

    log_level: str = "INFO"
    admin_phone_numbers: str = ""

    @property
    def admin_phone_number_list(self) -> list[str]:
        return [p.strip() for p in self.admin_phone_numbers.split(",") if p.strip()]

    @property
    def whatsapp_configured(self) -> bool:
        return bool(self.whatsapp_access_token and self.whatsapp_phone_number_id)

    @property
    def sheets_configured(self) -> bool:
        return bool(self.google_sheets_credentials_path and self.google_sheets_spreadsheet_id)


settings = Settings()
