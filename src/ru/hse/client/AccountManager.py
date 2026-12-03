from collections import deque
from threading import Lock

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationException import OperationException
from ru.hse.OperationResponse import OperationResponse


class AccountManager:
    def __init__(
        self,
        serv: IAuthorizationSource | None,
        server_accounts_data: IAccountDataSource | None,
    ):
        self.server_auth_data: IAuthorizationSource | None = None
        self.server_accounts_data: IAccountDataSource | None = None
        self.exceptions_list: deque[OperationException] = deque()
        self.accounts_lock = Lock()
        self.exceptions_lock = Lock()
        self.active_accounts: dict[str, Account] = {}
        self.init(serv, server_accounts_data)

    @staticmethod
    def get_encoded_password(password: str | None = None) -> str | None:
        return f"encoded_{password}" if password else None

    def init(
        self,
        auth_source: IAuthorizationSource | None,
        data_source: IAccountDataSource | None,
    ) -> None:
        if self.server_auth_data or self.server_accounts_data:
            raise OperationException(
                OperationResponse(OperationResponse.ALREADY_INITIATED)
            )
        if not auth_source or not data_source:
            raise OperationException(OperationResponse(OperationResponse.NULL_ARGUMENT))
        self.server_auth_data = auth_source
        self.server_accounts_data = data_source

    def register(self, login: str | None, password: str | None) -> Account | None:
        hashed = self.get_encoded_password(password)
        if not login or hashed is None:
            self._record_error(OperationResponse(OperationResponse.NULL_ARGUMENT))
            return None

        with self.accounts_lock:
            if self.active_accounts.get(login):
                self._record_error(
                    OperationResponse(OperationResponse.ALREADY_INITIATED)
                )
                return None
            response = self.call_register(login, hashed)
            return self._remember_account(
                login,
                response,
                (
                    OperationResponse.CONNECTION_ERROR,
                    OperationResponse.UNDEFINED_ERROR,
                    OperationResponse.INCORRECT_RESPONSE,
                    OperationResponse.ALREADY_LOGGED,
                ),
            )

    def login(self, login: str | None, password: str | None) -> Account | None:
        hashed = self.get_encoded_password(password)
        if not login or hashed is None:
            self._record_error(OperationResponse(OperationResponse.NULL_ARGUMENT))
            return None

        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account:
                self._record_error(
                    OperationResponse(
                        OperationResponse.ALREADY_LOGGED, active_account.active_session
                    )
                )
                return None
            response = self.call_login(login, hashed)
            return self._remember_account(
                login,
                response,
                (
                    OperationResponse.CONNECTION_ERROR,
                    OperationResponse.UNDEFINED_ERROR,
                    OperationResponse.NO_USER_INCORRECT_PASSWORD,
                    OperationResponse.INCORRECT_RESPONSE,
                    OperationResponse.ALREADY_LOGGED,
                ),
            )

    def logout(self, account: Account | None) -> bool:
        if not account or not account.get_login():
            self._record_error(OperationResponse(OperationResponse.NULL_ARGUMENT))
            return False

        login = account.get_login()
        with self.accounts_lock:
            active_account = self.active_accounts.get(login)
            if active_account is None:
                self._record_error(OperationResponse(OperationResponse.NOT_LOGGED))
                return False
            response = self.call_logout(active_account)
            if response.code == OperationResponse.SUCCEED:
                del self.active_accounts[login]
                return True
            if response.code not in (
                OperationResponse.CONNECTION_ERROR,
                OperationResponse.UNDEFINED_ERROR,
                OperationResponse.NOT_LOGGED,
                OperationResponse.INCORRECT_SESSION,
                OperationResponse.INCORRECT_RESPONSE,
            ):
                response = OperationResponse(
                    OperationResponse.INCORRECT_RESPONSE, response
                )
            self._record_error(response)
            return False

    def call_register(self, login: str, password: str) -> OperationResponse:
        response = self._authorization_source().register(login, password)
        if response.code == OperationResponse.SUCCEED:
            session = response.body
            if isinstance(session, int):
                return self._account_response(login, session)
        if response.code in (
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.ALREADY_INITIATED,
        ):
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def call_login(self, login: str, password: str) -> OperationResponse:
        response = self._authorization_source().login(login, password)
        if response.code == OperationResponse.SUCCEED and isinstance(
            response.body, int
        ):
            return self._account_response(login, response.body)
        if response.code in (
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NO_USER_INCORRECT_PASSWORD,
            OperationResponse.ALREADY_LOGGED,
        ):
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def call_logout(self, account: Account) -> OperationResponse:
        source = self._authorization_source()
        session = account.get_active_session()
        if session is None:
            return OperationResponse(OperationResponse.NOT_LOGGED)
        response = source.logout(account.get_login(), session)
        if response.code in (
            OperationResponse.SUCCEED,
            OperationResponse.CONNECTION_ERROR,
            OperationResponse.UNDEFINED_ERROR,
            OperationResponse.NOT_LOGGED,
            OperationResponse.INCORRECT_SESSION,
        ):
            return response
        return OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)

    def _authorization_source(self) -> IAuthorizationSource:
        source = self.server_auth_data
        if source is None:
            raise OperationException(
                OperationResponse(OperationResponse.CONNECTION_ERROR)
            )
        return source

    def _account_response(self, login: str, session: int) -> OperationResponse:
        account = Account(login)
        account.active_session = session
        account.init_data_storage(self.server_accounts_data)
        return OperationResponse(OperationResponse.SUCCEED, account)

    def _remember_account(
        self, login: str, response: OperationResponse, error_codes: tuple[int, ...]
    ) -> Account | None:
        if response.code == OperationResponse.SUCCEED and isinstance(
            response.body, Account
        ):
            self.active_accounts[login] = response.body
            return response.body
        if response.code not in error_codes:
            response = OperationResponse(OperationResponse.INCORRECT_RESPONSE, response)
        self._record_error(response)
        return None

    def _record_error(self, response: OperationResponse) -> None:
        self.register_exception(OperationException(response))

    def register_exception(self, exception: OperationException) -> None:
        with self.exceptions_lock:
            self.exceptions_list.append(exception)

    def get_exceptions(self) -> list[OperationException]:
        with self.exceptions_lock:
            return list(self.exceptions_list)
