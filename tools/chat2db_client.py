"""Chat2DB database HTTP adapter; AI planning belongs to OpenCode."""
from config import load_chat2db_config
from tools.http_client import HttpClient


class Chat2DBClient:
    def __init__(self, config=None):
        self.config = config if config is not None else load_chat2db_config()
        headers = {}
        if self.config.token:
            headers["Authorization"] = "Bearer " + self.config.token
        if self.config.cookie:
            headers["Cookie"] = self.config.cookie
        self.http = HttpClient("Chat2DB", self.config.base_url, headers, self.config.timeout)
