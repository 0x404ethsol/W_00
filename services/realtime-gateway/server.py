#!/usr/bin/env python3
from __future__ import annotations

import asyncio
import json
import os
import re
from collections import defaultdict
from urllib.parse import parse_qs, urlparse

from rts_pmf.realtime_gateway import GatewayEnvelope, RealtimeGateway


MATCH_PATH = re.compile(r"^/v2/match/([^/]+)/lockstep$")


class WebsocketLockstepServer:
    def __init__(self) -> None:
        self.gateway = RealtimeGateway()
        self.connections = defaultdict(set)

    async def handler(self, websocket) -> None:
        parsed = urlparse(websocket.path)
        hit = MATCH_PATH.match(parsed.path)
        if not hit:
            await websocket.close(code=1008, reason="invalid_path")
            return

        match_id = str(hit.group(1))
        query = parse_qs(parsed.query)
        player_id = str((query.get("playerId") or [""])[0]).strip()
        if not player_id:
            await websocket.close(code=1008, reason="playerId_required")
            return

        self.connections[match_id].add(websocket)
        try:
            async for raw in websocket:
                try:
                    message = json.loads(raw)
                    envelopes = self.gateway.handle(match_id, player_id, message)
                    await self._dispatch(match_id, websocket, envelopes)
                except Exception as exc:  # noqa: BLE001
                    await websocket.send(
                        json.dumps(
                            {
                                "type": "error",
                                "payload": {"reason": str(exc)},
                            }
                        )
                    )
        finally:
            self.connections[match_id].discard(websocket)
            if not self.connections[match_id]:
                del self.connections[match_id]

    async def _dispatch(self, match_id: str, sender, envelopes: list[GatewayEnvelope]) -> None:
        if not envelopes:
            return
        for envelope in envelopes:
            packet = json.dumps({"type": envelope.type, "payload": envelope.payload})
            if envelope.broadcast:
                peers = list(self.connections.get(match_id, []))
                if peers:
                    await asyncio.gather(*(peer.send(packet) for peer in peers), return_exceptions=True)
            else:
                await sender.send(packet)


async def serve() -> None:
    try:
        import websockets
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError(
            "websockets package is required for realtime-gateway service. "
            "Install with: pip install websockets"
        ) from exc

    host = os.environ.get("RTS_REALTIME_HOST", "0.0.0.0")
    port = int(os.environ.get("RTS_REALTIME_PORT", "8090"))

    server = WebsocketLockstepServer()
    async with websockets.serve(server.handler, host, port, ping_interval=20, ping_timeout=20):
        print(f"Realtime gateway listening on ws://{host}:{port}/v2/match/<matchId>/lockstep?playerId=<id>")
        await asyncio.Future()


def main() -> None:
    asyncio.run(serve())


if __name__ == "__main__":
    main()

