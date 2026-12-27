"""Builds the connectors from settings + stored credentials, and the connection flows."""

from __future__ import annotations

import asyncio
import logging
import ssl
from typing import Any
from urllib.parse import urlsplit

import httpx

from app.core.config import Settings
from app.core.errors import AppError
from app.models.smarthome import Vendor
from app.services.smarthome import google, smartthings
from app.services.smarthome.base import Connector, CredentialStore, OAuthClient, Placeholder, TokenSet
from app.services.smarthome.demo import DemoConnector
from app.services.smarthome.hue import HueConnector

logger = logging.getLogger(__name__)

CALLBACK_PATH = "/api/v1/smarthome/oauth/callback"


def _saver(store: CredentialStore, vendor: str) -> Any:
    async def save(tokens: TokenSet) -> None:
        await asyncio.to_thread(store.merge, vendor, tokens.to_dict(), "system")

    return save


def oauth_config(settings: Settings, vendor: str) -> OAuthClient | None:
    if vendor == "smartthings":
        secret = settings.smartthings_client_secret.get_secret_value()
        if settings.smartthings_client_id and secret:
            return smartthings.oauth_client(settings.smartthings_client_id, secret)
    elif vendor == "google":
        secret = settings.google_client_secret.get_secret_value()
        if settings.google_client_id and secret and settings.google_sdm_project_id:
            return google.oauth_client(settings.google_client_id, secret)
    return None


def build_connectors(settings: Settings, store: CredentialStore) -> list[Connector]:
    """One connector per vendor; vendors without setup get a placeholder with the reason."""
    poll = settings.smarthome_poll_seconds
    result: list[Connector] = []

    hue = store.get("hue")
    if hue and hue.get("app_key") and hue.get("host") and hue.get("certificate"):
        try:
            result.append(HueConnector(hue["host"], hue["app_key"], hue["certificate"], hue.get("bridge_id"), poll))
        except (ssl.SSLError, ValueError):
            logger.warning("Stored Hue certificate is invalid")
            result.append(Placeholder("hue", "error", "Stored bridge certificate invalid, pair the bridge again"))
    else:
        result.append(Placeholder("hue", "unconfigured", "Bridge not paired"))

    st_oauth = oauth_config(settings, "smartthings")
    st_tokens = TokenSet.from_dict(store.get("smartthings") or {}) if st_oauth else None
    token = settings.smartthings_token.get_secret_value()
    if st_oauth and st_tokens:
        result.append(
            smartthings.SmartThingsConnector(
                poll, oauth=st_oauth, tokens=st_tokens, save_tokens=_saver(store, "smartthings")
            )
        )
    elif token:
        result.append(smartthings.SmartThingsConnector(poll, token=token))
    elif st_oauth:
        result.append(Placeholder("smartthings", "auth_required", "OAuth app configured, account not connected"))
    else:
        result.append(Placeholder("smartthings", "unconfigured", "No token or OAuth app configured"))

    g_oauth = oauth_config(settings, "google")
    g_tokens = TokenSet.from_dict(store.get("google") or {}) if g_oauth else None
    if g_oauth and g_tokens:
        result.append(
            google.GoogleNestConnector(
                settings.google_sdm_project_id, g_oauth, g_tokens, _saver(store, "google"), max(poll, 60)
            )
        )
    elif g_oauth:
        result.append(Placeholder("google", "auth_required", "Device Access project configured, account not connected"))
    else:
        result.append(Placeholder("google", "unconfigured", "No Device Access project configured"))

    if settings.smarthome_demo_enabled:
        result.append(DemoConnector(poll))
    return result


def check_redirect_uri(redirect_uri: str, origin: str | None, manual: bool) -> str:
    """Automatic flow: our own callback on the origin of the page. Manual flow: any https URI
    (or http://localhost) registered at the vendor; the code is pasted by the user."""
    parts = urlsplit(redirect_uri)
    if parts.username or parts.password or parts.fragment:
        raise AppError(400, "REDIRECT_URI", "Invalid redirect URI")
    if manual:
        local = parts.scheme == "http" and parts.hostname in ("localhost", "127.0.0.1")
        if not (parts.scheme == "https" or local) or not parts.hostname:
            raise AppError(400, "REDIRECT_URI", "The redirect URI must use https (or http://localhost)")
        return redirect_uri
    if origin is None or f"{parts.scheme}://{parts.netloc}" != origin.rstrip("/") or parts.path != CALLBACK_PATH:
        raise AppError(400, "REDIRECT_URI", f"The redirect URI must be <this page>{CALLBACK_PATH}")
    if parts.query:
        raise AppError(400, "REDIRECT_URI", "The redirect URI must not contain a query")
    return redirect_uri


def authorize_url(settings: Settings, vendor: Vendor, redirect_uri: str, state: str) -> str:
    if oauth_config(settings, vendor) is None:
        raise AppError(409, "OAUTH_NOT_CONFIGURED", f"Enter the OAuth client of {vendor} in the settings first")
    if vendor == "smartthings":
        return smartthings.authorize_url(settings.smartthings_client_id, redirect_uri, state)
    if vendor == "google":
        return google.authorize_url(settings.google_sdm_project_id, settings.google_client_id, redirect_uri, state)
    raise AppError(400, "NOT_SUPPORTED", f"{vendor} does not use OAuth")


async def exchange_code(
    settings: Settings,
    vendor: str,
    code: str,
    redirect_uri: str,
    transport: httpx.AsyncBaseTransport | None = None,
) -> TokenSet:
    client = oauth_config(settings, vendor)
    if client is None:
        raise AppError(409, "OAUTH_NOT_CONFIGURED", f"OAuth client of {vendor} missing")
    async with httpx.AsyncClient(timeout=15, transport=transport) as http:
        return await client.exchange(http, code, redirect_uri)
