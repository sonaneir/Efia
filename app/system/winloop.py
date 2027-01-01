"""Windows: keeps the local server answering after a broken connection.

When a client drops a connection before asyncio has accepted it, Python closes the listening socket for good
("Accept failed on a socket", WinError 64): Efia stays open but no longer answers. Here such a connection is skipped."""
import asyncio

DROPPED = (64, 1236, 10054)  # the other side went away; anything else still ends the server as before


def install():
    from asyncio.windows_events import IocpProactor
    if getattr(IocpProactor.accept, "efia", False):
        return
    real = IocpProactor.accept

    def accept(self, listener):
        async def until_one_lives():
            while True:
                try:
                    return await real(self, listener)
                except OSError as e:
                    if getattr(e, "winerror", 0) not in DROPPED or listener.fileno() == -1:
                        raise
        return asyncio.ensure_future(until_one_lives(), loop=self._loop)
    accept.efia = True
    IocpProactor.accept = accept
