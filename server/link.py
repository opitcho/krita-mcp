# SPDX-License-Identifier: MIT
"""The connection to the plugin inside Krita. Opens Krita if it is not there. See docs/formats.md, part 1."""
import asyncio
import json
import os
import shlex
import uuid

LONGEST_LINE = 64 * 1024 * 1024
START_WITHIN = 120           # seconds that Krita may take to open


class KritaError(ValueError):
    """A sentence from Krita for the agent, with the closest names that would have worked."""

    def __init__(self, text, closest=()):
        super().__init__(text)
        self.closest = list(closest)


class Lost(Exception):
    """The connection broke before the answer came."""


def socket_path():
    default = os.path.join(os.path.expanduser("~"), "Library", "Application Support", "krita-core", "krita.sock")
    return os.environ.get("KRITA_CORE_SOCKET", default)


def open_command(drawings):
    """How to open Krita. With another socket, such as that of a test Krita, only when KRITA_CORE_OPEN says how."""
    if "KRITA_CORE_OPEN" in os.environ or "KRITA_CORE_SOCKET" in os.environ:
        return shlex.split(os.environ.get("KRITA_CORE_OPEN", ""))
    return ["open", "-g", "-b", "org.krita", "--env", f"KRITA_CORE_DRAWINGS={drawings}"]


class Link:
    """One connection for the whole session. Several calls can be on their way at once."""

    def __init__(self, drawings):
        self.path, self.command = socket_path(), open_command(drawings)
        self.writer, self.reader_task = None, None
        self.waiting = {}                       # id -> future with the reply
        self.lock = asyncio.Lock()

    async def call(self, tool, args, may_open=True, on_state=lambda state: None):
        """Send one request and wait for its result, however long it takes. Raises KritaError if it is refused.

        If the connection breaks, the same id is sent again, so nothing is painted twice.
        """
        first = {"id": str(uuid.uuid4()), "tool": tool, "args": {k: v for k, v in args.items() if v is not None}}
        message, breaks = first, 0
        while True:
            try:
                await self._connect(may_open and not breaks)
                reply = await self._ask(message)
            except Lost:
                breaks += 1
                if breaks > 3:
                    raise KritaError(f"The connection to Krita broke during `{tool}`. Krita may have closed. "
                                     "Check with open and view what is there before you repeat the call.") from None
                await asyncio.sleep(0.2 * breaks)
                message = first
                continue
            if "ok" in reply:
                return reply["ok"]
            if "state" in reply:                # 45 seconds have passed: ask again for the same result
                on_state(reply["state"])
                message = {"id": str(uuid.uuid4()), "tool": "result", "args": {"of": first["id"]}}
                continue
            if breaks and str(reply.get("error")).startswith("Cancelled"):
                first = message = {**first, "id": str(uuid.uuid4())}    # it had not started when the connection broke
                breaks += 1
                continue
            raise KritaError(reply.get("error") or "Krita gave no reason", reply.get("closest") or ())

    async def _ask(self, message):
        future = asyncio.get_running_loop().create_future()
        self.waiting[message["id"]] = future
        try:
            self.writer.write((json.dumps(message, allow_nan=False) + "\n").encode())
            await self.writer.drain()
            return await future
        except (OSError, AttributeError):
            raise Lost from None
        finally:
            self.waiting.pop(message["id"], None)

    async def _connect(self, may_open):
        async with self.lock:
            if self.writer:
                return
            if await self._try():
                return
            if not may_open:
                raise Lost
            if not self.command:
                raise KritaError(f"Krita is not running: nothing answers at {os.path.basename(self.path)}.")
            await self._open_krita()

    async def _open_krita(self):
        try:
            process = await asyncio.create_subprocess_exec(*self.command, stdin=asyncio.subprocess.DEVNULL,
                                                           stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.PIPE)
        except OSError as err:
            raise KritaError(f"Krita could not be opened: {err.strerror}.") from None
        _, problem = await process.communicate()
        if process.returncode:
            raise KritaError(f"Krita could not be opened: {problem.decode(errors='replace').strip() or 'no reason given'}")
        end = asyncio.get_running_loop().time() + START_WITHIN
        while asyncio.get_running_loop().time() < end:
            if await self._try():
                return
            await asyncio.sleep(0.3)
        raise KritaError("Krita is open, but its krita-mcp plugin does not answer. Ask the user to turn it on in Krita: "
                         "Settings, Configure Krita, Python Plugin Manager. Then Krita must be started again.")

    async def _try(self):
        try:
            reader, writer = await asyncio.open_unix_connection(self.path, limit=LONGEST_LINE)
        except (FileNotFoundError, ConnectionError):
            return False
        except OSError as err:
            raise KritaError(f"The socket of Krita cannot be used: {err}") from None
        self.writer = writer
        self.reader_task = asyncio.create_task(self._read(reader, writer))
        return True

    async def _read(self, reader, writer):
        try:
            while line := await reader.readline():
                if not line.endswith(b"\n"):
                    break
                reply = json.loads(line)
                future = self.waiting.get(reply.get("id"))
                if future and not future.done():
                    future.set_result(reply)
        except (OSError, ValueError):           # broken, or no longer JSON: start again with a new connection
            pass
        finally:
            if self.writer is writer:
                self.writer = None
            writer.close()
            for future in self.waiting.values():
                if not future.done():
                    future.set_exception(Lost())
