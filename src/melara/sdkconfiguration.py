from melara.locales import en as messages
from ._version import (
    __gen_version__,
    __openapi_doc_version__,
    __user_agent__,
    __version__,
)
from .httpclient import AsyncHttpClient, DEFAULT_TIMEOUT, HttpClient
from .utils import Logger, RetryConfig, remove_suffix
from dataclasses import dataclass, field
from importlib.resources import files
import httpx
import json
from melara import components
from melara.models import internal
from melara.types import OptionalNullable, UNSET
from pydantic import Field
from typing import Callable, Dict, Optional, Tuple, Union


DEFAULT_BASE_URL: str = json.loads(files("melara").joinpath("endpoints.json").read_text(encoding="utf-8"))["baseUrl"]

SERVER_PRODUCTION = "production"
r"""Production server"""
SERVERS = {
    SERVER_PRODUCTION: DEFAULT_BASE_URL,
}
"""Contains the list of servers available to the SDK"""


@dataclass
class SDKConfiguration:
    _client: Union[HttpClient, None]
    client_supplied: bool
    _async_client: Union[AsyncHttpClient, None]
    async_client_supplied: bool
    debug_logger: Logger
    globals: internal.Globals
    security: Optional[
        Union[components.Security, Callable[[], components.Security]]
    ] = None
    server_url: Optional[str] = ""
    server: Optional[str] = ""
    language: str = "python"
    openapi_doc_version: str = __openapi_doc_version__
    sdk_version: str = __version__
    gen_version: str = __gen_version__
    user_agent: str = __user_agent__
    retry_config: OptionalNullable[RetryConfig] = Field(default_factory=lambda: UNSET)
    timeout_ms: Optional[int] = None
    _client_closed: bool = field(default=False, repr=False)
    _async_client_closed: bool = field(default=False, repr=False)

    def __init__(
        self,
        client: Union[HttpClient, None],
        client_supplied: bool,
        async_client: Union[AsyncHttpClient, None],
        async_client_supplied: bool,
        debug_logger: Logger,
        globals: internal.Globals,
        security: Optional[
            Union[components.Security, Callable[[], components.Security]]
        ] = None,
        server_url: Optional[str] = "",
        server: Optional[str] = "",
        language: str = "python",
        openapi_doc_version: str = __openapi_doc_version__,
        sdk_version: str = __version__,
        gen_version: str = __gen_version__,
        user_agent: str = __user_agent__,
        retry_config: OptionalNullable[RetryConfig] = UNSET,
        timeout_ms: Optional[int] = None,
    ) -> None:
        self._client = client
        self.client_supplied = client_supplied
        self._async_client = async_client
        self.async_client_supplied = async_client_supplied
        self.debug_logger = debug_logger
        self.globals = globals
        self.security = security
        self.server_url = server_url
        self.server = server
        self.language = language
        self.openapi_doc_version = openapi_doc_version
        self.sdk_version = sdk_version
        self.gen_version = gen_version
        self.user_agent = user_agent
        self.retry_config = retry_config
        self.timeout_ms = timeout_ms
        self._client_closed = False
        self._async_client_closed = False

    @property
    def client(self) -> Union[HttpClient, None]:
        if self._client is None and not self.client_supplied and not self._client_closed:
            self._client = httpx.Client(follow_redirects=True, timeout=DEFAULT_TIMEOUT)
        return self._client

    @client.setter
    def client(self, value: Union[HttpClient, None]) -> None:
        self._client = value
        self._client_closed = value is None

    @property
    def async_client(self) -> Union[AsyncHttpClient, None]:
        if self._async_client is None and not self.async_client_supplied and not self._async_client_closed:
            self._async_client = httpx.AsyncClient(follow_redirects=True, timeout=DEFAULT_TIMEOUT)
        return self._async_client

    @async_client.setter
    def async_client(self, value: Union[AsyncHttpClient, None]) -> None:
        self._async_client = value
        self._async_client_closed = value is None

    def get_server_details(self) -> Tuple[str, Dict[str, str]]:
        if self.server_url is not None and self.server_url:
            return remove_suffix(self.server_url, "/"), {}
        if not self.server:
            self.server = SERVER_PRODUCTION

        if self.server not in SERVERS:
            raise ValueError(messages.INVALID_SERVER.format(value0=self.server))

        return SERVERS[self.server], {}
