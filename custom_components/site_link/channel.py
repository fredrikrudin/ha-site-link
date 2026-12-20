"""Encrypted, mutually authenticated messages over a WebSocket.

Uses the Noise Protocol Framework, inside the normal TLS connection:
  XX  while pairing, when the sites do not know each other's keys yet
  IK  on every later connection, where both keys are pinned
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from aiohttp import ClientWebSocketResponse, WSMsgType, web
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey
from noise.connection import Keypair, NoiseConnection
from noise.exceptions import (
    NoiseHandshakeError,
    NoiseInvalidMessage,
    NoiseMaxNonceError,
    NoiseValueError,
)

from .const import HANDSHAKE_TIMEOUT, MAX_MESSAGE

type WebSocket = ClientWebSocketResponse | web.WebSocketResponse

_SUITE = b"Noise_%s_25519_ChaChaPoly_SHA256"
_NOISE_ERRORS = (
    InvalidTag,
    NoiseHandshakeError,
    NoiseInvalidMessage,
    NoiseMaxNonceError,
    NoiseValueError,
    ValueError,
)


class ChannelError(Exception):
    """The connection closed or the other side could not be authenticated."""


def new_private_key() -> bytes:
    """Create a private identity key."""
    return X25519PrivateKey.generate().private_bytes_raw()


def public_key(private: bytes) -> str:
    """Return the hex public key for a private key."""
    key = X25519PrivateKey.from_private_bytes(private)
    return key.public_key().public_bytes_raw().hex()


class SecureChannel:
    """JSON messages in both directions after a completed handshake."""

    def __init__(self, ws: WebSocket, noise: NoiseConnection, peer_key: str) -> None:
        """Wrap a WebSocket whose handshake has finished."""
        self._ws = ws
        self._noise = noise
        self._send_lock = asyncio.Lock()
        self.peer_key = peer_key

    async def send(self, kind: str, **data: Any) -> None:
        """Encrypt and send one message."""
        raw = json.dumps({"type": kind, **data}).encode()
        # Nonces are counters, so messages must leave in the order they are encrypted.
        async with self._send_lock:
            try:
                await self._ws.send_bytes(self._noise.encrypt(raw))
            except (*_NOISE_ERRORS, ConnectionError, RuntimeError) as err:
                raise ChannelError("send failed") from err

    async def receive(self) -> dict[str, Any]:
        """Receive one message."""
        raw = await _receive_bytes(self._ws)
        try:
            message = json.loads(self._noise.decrypt(raw))
        except _NOISE_ERRORS as err:
            raise ChannelError("invalid message") from err
        if not isinstance(message, dict) or not isinstance(message.get("type"), str):
            raise ChannelError("invalid message")
        return message

    async def close(self) -> None:
        """Close the connection."""
        await self._ws.close()


async def _receive_bytes(ws: WebSocket) -> bytes:
    msg = await ws.receive()
    if msg.type is not WSMsgType.BINARY or len(msg.data) > MAX_MESSAGE:
        raise ChannelError("connection closed")
    return msg.data


async def handshake(
    ws: WebSocket,
    *,
    private: bytes,
    initiator: bool,
    pairing: bool,
    peer_key: str | None = None,
) -> SecureChannel:
    """Run the handshake. With peer_key, only that peer is accepted."""
    noise = NoiseConnection.from_name(_SUITE % (b"XX" if pairing else b"IK"))
    noise.set_prologue(b"site_link/1/pair" if pairing else b"site_link/1/connect")
    noise.set_keypair_from_private_bytes(Keypair.STATIC, private)
    if peer_key is not None:
        noise.set_keypair_from_public_bytes(
            Keypair.REMOTE_STATIC, bytes.fromhex(peer_key)
        )
    if initiator:
        noise.set_as_initiator()
    else:
        noise.set_as_responder()

    try:
        noise.start_handshake()
        # The library drops this object when it finishes, but the peer key is on it.
        state = noise.noise_protocol.handshake_state
        sending = initiator
        async with asyncio.timeout(HANDSHAKE_TIMEOUT):
            while not noise.handshake_finished:
                if sending:
                    await ws.send_bytes(bytes(noise.write_message()))
                elif noise.read_message(await _receive_bytes(ws)):
                    raise ChannelError("unexpected handshake data")
                sending = not sending
    except (*_NOISE_ERRORS, ConnectionError, RuntimeError, TimeoutError) as err:
        raise ChannelError("handshake failed") from err

    peer = state.rs.public_bytes.hex()
    if peer_key is not None and peer != peer_key:
        raise ChannelError("unexpected peer")
    return SecureChannel(ws, noise, peer)
