import os
import socket
import subprocess
import time
from contextlib import closing
from http.client import HTTPConnection, HTTPException
from pathlib import Path
from shutil import copy2, which
from uuid import uuid4

import pytest

from ru.hse.client.Client import Client


def _wait_for_server(
    process: subprocess.Popen, host: str, port: int, timeout_s: float = 12.0
) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Java server exited with code {process.returncode}")
        try:
            with closing(HTTPConnection(host, port, timeout=0.5)) as connection:
                connection.request("GET", "/")
                response = connection.getresponse()
                ready = (
                    response.status == 200 and b"Server is online." in response.read()
                )
        except (OSError, HTTPException):
            ready = False
        if ready:
            return
        time.sleep(0.1)
    raise RuntimeError(f"Server did not start on {host}:{port} within {timeout_s}s")


class TestServerClientSystem:
    @pytest.fixture(scope="module")
    def server_for_tests(self, tmp_path_factory):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield server_url
            return

        project_root = Path(__file__).resolve().parents[4]
        server_dir = tmp_path_factory.mktemp("java-server")
        for jar in (project_root / "server").glob("*.jar"):
            copy2(jar, server_dir)
        java = which("java")
        if java is None:
            raise RuntimeError("The system tests require Java 17 or newer")

        host = "127.0.0.1"
        with socket.socket() as reservation:
            reservation.bind((host, 0))
            port = reservation.getsockname()[1]

        log_path = server_dir / "server.log"
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(
                [str(Path(java).resolve()), "-jar", "HomeTask04Java.jar", str(port)],
                cwd=server_dir,
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
            )
            try:
                _wait_for_server(process, host, port)
                yield f"http://{host}:{port}"
            except RuntimeError as error:
                raise RuntimeError(
                    f"{error}\n{log_path.read_text(errors='replace')}"
                ) from error
            finally:
                if process.stdin and process.poll() is None:
                    try:
                        process.stdin.write("stop\n")
                        process.stdin.flush()
                    except BrokenPipeError:
                        process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
                if process.stdin:
                    process.stdin.close()

    def test_client_register_success(self, server_for_tests):
        # arrange
        login = f"register_{uuid4().hex}"
        client = Client(server_for_tests, None)

        # act
        account = client.register(login, "somePassword")

        # assert
        assert account is not None
        assert isinstance(account.active_session, int)

        assert client.logout(account)

    def test_client_login_success(self, server_for_tests):
        # arrange
        login = f"relogin_{uuid4().hex}"
        client = Client(server_for_tests, None)
        account = client.register(login, "somePassword")
        assert account is not None
        assert client.logout(account)

        # act
        account = client.login(login, "somePassword")

        # assert
        assert account is not None
        assert isinstance(account.active_session, int)

        assert client.logout(account)
