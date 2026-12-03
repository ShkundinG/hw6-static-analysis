import os
import socket
import subprocess
import time
from pathlib import Path
from shutil import copy2, which
from uuid import uuid4

import pytest

from ru.hse.client.Client import Client


def _wait_port(
    process: subprocess.Popen, host: str, port: int, timeout_s: float = 12.0
) -> None:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Java server exited with code {process.returncode}")
        try:
            with socket.create_connection((host, port), timeout=0.3):
                return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"Server did not start on {host}:{port} within {timeout_s}s")


class TestServerClientSystem:
    @pytest.fixture(scope="module", autouse=True)
    def server_for_tests(self, tmp_path_factory):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield "external-server"
            return

        project_root = Path(__file__).resolve().parents[4]
        server_dir = tmp_path_factory.mktemp("java-server")
        for jar in (project_root / "server").glob("*.jar"):
            copy2(jar, server_dir)
        java = which("java")
        if java is None:
            raise RuntimeError("The system tests require Java 17 or newer")

        log_path = server_dir / "server.log"
        with log_path.open("w", encoding="utf-8") as log:
            process = subprocess.Popen(
                [str(Path(java).resolve()), "-jar", "HomeTask04Java.jar"],
                cwd=server_dir,
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
            )
            try:
                _wait_port(process, "127.0.0.1", 7000)
                yield "local-server"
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

    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://localhost:7000"), None)

    def test_client_register_success(self):
        # arrange
        login = f"register_{uuid4().hex}"

        # act
        account = self.client.register(login, "somePassword")

        # assert
        assert account is not None
        assert isinstance(account.active_session, int)

        assert self.client.logout(account)

    def test_client_login_success(self):
        # arrange
        login = f"relogin_{uuid4().hex}"
        account = self.client.register(login, "somePassword")
        assert account is not None
        assert self.client.logout(account)

        # act
        account = self.client.login(login, "somePassword")

        # assert
        assert account is not None
        assert isinstance(account.active_session, int)

        assert self.client.logout(account)
