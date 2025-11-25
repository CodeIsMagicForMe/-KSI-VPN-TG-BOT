# src/services/provisioner_client.py
import os
from typing import Optional

import aiohttp

from bot_init import VPN_PROVISIONER_URL, VPN_PROVISIONER_TOKEN


class ProvisionerError(Exception):
    pass


async def create_wireguard_config(
    client_id: int,
    telegram_id: int,
    plan_title: str,
    expires_at_iso: Optional[str] = None,
) -> str:
    """
    Запрос на VPN-ноду: создать/получить WireGuard-конфиг для клиента.
    Возвращает текст .conf файла.
    """
    if not VPN_PROVISIONER_URL:
        raise ProvisionerError("VPN_PROVISIONER_URL is not configured")

    url = VPN_PROVISIONER_URL.rstrip("/") + "/api/v1/wireguard/peers"
    headers = {}
    if VPN_PROVISIONER_TOKEN:
        headers["Authorization"] = f"Bearer {VPN_PROVISIONER_TOKEN}"

    payload = {
        "client_id": client_id,
        "telegram_id": telegram_id,
        "plan": plan_title,
        "expires_at": expires_at_iso,
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=payload, headers=headers) as resp:
            if resp.status != 200:
                text = await resp.text()
                raise ProvisionerError(f"Provisioner error {resp.status}: {text}")
            data = await resp.json()

    config = data.get("config")
    if not isinstance(config, str):
        raise ProvisionerError("No config in provisioner response")

    return config
