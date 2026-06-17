import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from pystyle import Center, Colorate, Colors, Write

os.system('title 1955 I Guild Tag Tool I developed by quarz')

BASE_DIR = Path(__file__).resolve().parent
API_BASE = "https://discord.com/api/v9"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

SUPER_PROPERTIES = base64.b64encode(
    json.dumps(
        {
            "os": "Windows",
            "browser": "Chrome",
            "device": "",
            "system_locale": "tr-TR",
            "browser_user_agent": USER_AGENT,
            "browser_version": "131.0.0.0",
            "os_version": "10",
            "referrer": "",
            "referring_domain": "",
            "referrer_current": "",
            "referring_domain_current": "",
            "release_channel": "stable",
            "client_build_number": 300000,
            "client_event_source": None,
        },
        separators=(",", ":"),
    ).encode()
).decode()


class DiscordClient:
    def __init__(self, token: str):
        self.token = token.strip()

    def _headers(self, extra: dict | None = None) -> dict[str, str]:
        headers = {
            "Authorization": self.token,
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
            "X-Super-Properties": SUPER_PROPERTIES,
            "X-Discord-Locale": "tr",
            "X-Discord-Timezone": "Europe/Istanbul",
            "Origin": "https://discord.com",
            "Referer": "https://discord.com/channels/@me",
        }
        if extra:
            headers.update(extra)
        return headers

    def request(self, method: str, path: str, body: dict | None = None) -> tuple[int, dict | list | str | None]:
        url = f"{API_BASE}{path}"
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")

        req = urllib.request.Request(url, data=data, method=method, headers=self._headers())
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read().decode("utf-8")
                if not raw:
                    return resp.status, None
                return resp.status, json.loads(raw)
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            try:
                payload = json.loads(raw) if raw else None
            except json.JSONDecodeError:
                payload = raw
            return exc.code, payload


def load_config() -> dict:
    config_path = BASE_DIR / "config.json"
    if not config_path.exists():
        raise FileNotFoundError("config.json bulunamadi")
    with config_path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_tokens() -> list[str]:
    tokens_path = BASE_DIR / "tokens.txt"
    if not tokens_path.exists():
        raise FileNotFoundError("tokens.txt bulunamadi")

    tokens: list[str] = []
    with tokens_path.open("r", encoding="utf-8") as f:
        for line in f:
            token = line.strip()
            if token and not token.startswith("#"):
                tokens.append(token)
    return tokens


def short_token(token: str) -> str:
    if len(token) <= 12:
        return token
    return f"{token[:6]}...{token[-6:]}"


def extract_tag(payload: dict | None) -> str | None:
    if not isinstance(payload, dict):
        return None

    for key in ("tag", "guild_tag", "server_tag"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()

    primary = payload.get("primary_guild")
    if isinstance(primary, dict):
        tag = primary.get("tag")
        if isinstance(tag, str) and tag.strip():
            return tag.strip()

    clan = payload.get("clan")
    if isinstance(clan, dict):
        tag = clan.get("tag")
        if isinstance(tag, str) and tag.strip():
            return tag.strip()

    guild = payload.get("guild")
    if isinstance(guild, dict):
        tag = extract_tag(guild)
        if tag:
            return tag

    return None


def get_guild_tag(client: DiscordClient, guild_id: str) -> tuple[str | None, str]:
    attempts = [
        ("GET", f"/guilds/{guild_id}/profile"),
        ("GET", f"/guilds/{guild_id}?with_counts=false"),
        ("GET", f"/users/@me/guilds/{guild_id}/profile"),
    ]

    for method, path in attempts:
        status, data = client.request(method, path)
        if status == 200 and isinstance(data, dict):
            tag = extract_tag(data)
            if tag:
                return tag, path

    status, me = client.request("GET", "/users/@me")
    if status == 200 and isinstance(me, dict):
        primary = me.get("primary_guild") or {}
        if str(primary.get("identity_guild_id")) == guild_id:
            tag = primary.get("tag")
            if isinstance(tag, str) and tag.strip():
                return tag.strip(), "/users/@me"

    return None, "tag bulunamadi"


def get_me(client: DiscordClient) -> tuple[int, dict | None]:
    status, data = client.request("GET", "/users/@me")
    if status == 200 and isinstance(data, dict):
        return status, data
    return status, None


def set_guild_tag(client: DiscordClient, guild_id: str) -> tuple[int, dict | list | str | None]:
    payload = {
        "identity_guild_id": guild_id,
        "identity_enabled": True,
    }
    return client.request("PUT", "/users/@me/clan", payload)


def print_result(token: str, status: int, username: str = "Bilinmiyor") -> None:
    label = short_token(token)
    if status in (200, 201, 204):
        log_line = f"[+]  {username} - {label}"
        centered_line = Center.XCenter(log_line)
        
        parts = centered_line.split("[+]", 1)
        if len(parts) == 2:
            print(parts[0], end="")
            Write.Print("[+]", Colors.white, interval=0)
            print(Colorate.Horizontal(Colors.red_to_white, parts[1]))
        else:
            print(Colorate.Horizontal(Colors.red_to_white, centered_line))
        return

    log_line = f"[-]  {username} - {label} | Hata Kodu: {status}"
    centered_line = Center.XCenter(log_line)
    parts = centered_line.split("[-]", 1)
    if len(parts) == 2:
        print(parts[0], end="")
        Write.Print("[-]", Colors.red, interval=0)
        print(Colorate.Horizontal(Colors.red_to_white, parts[1]))
    else:
        print(Colorate.Horizontal(Colors.red_to_white, centered_line))


def print_banner() -> None:
    ascii_text = r"""
  ______  ____ ____
 <  / _ \/ __// __/
 / /\_, /__ \/__ \ 
/_//___/____/____/ 
"""
    print(Colorate.Horizontal(Colors.red_to_white, Center.XCenter(ascii_text)))


def main() -> int:
    print_banner()

    try:
        config = load_config()
        tokens = load_tokens()
    except FileNotFoundError as exc:
        print(Colorate.Horizontal(Colors.red_to_white, Center.XCenter(f"[-] Sistem Hatası: {exc}")))
        return 1

    guild_id = str(config.get("guild_id", "")).strip()
    if not guild_id or guild_id == "GUILD_ID_BURAYA":
        print(Colorate.Horizontal(Colors.red_to_white, Center.XCenter("[-] Hata: config.json icinde gecerli bir guild_id yaz.")))
        return 1

    if not tokens:
        print(Colorate.Horizontal(Colors.red_to_white, Center.XCenter("[-] Hata: tokens.txt bos.")))
        return 1

    delay = float(config.get("delay_seconds", 2))

    print(Colorate.Horizontal(Colors.red_to_white, Center.XCenter(f"Server ID  :    {guild_id}")))
    print(Colorate.Horizontal(Colors.red_to_white, Center.XCenter(f"Tokens : {len(tokens)}")))

    probe_client = DiscordClient(tokens[0])
    guild_tag, source = get_guild_tag(probe_client, guild_id)
    if guild_tag:
        print(Colorate.Horizontal(Colors.red_to_white, Center.XCenter(f"Server Tag  : {guild_tag}")))
    else:
        print(Colorate.Horizontal(Colors.red_to_white, Center.XCenter("[!] Sunucu tagı API'den okunamadı, yine de denenecek.")))

    print()
    
    prompt_text = "[?] Start (y/n) "
    centered_prompt = Center.XCenter(prompt_text)
    
    print(Colorate.Horizontal(Colors.red_to_white, centered_prompt), end="")
    choice = input().strip().lower()
    
    if choice != 'y':
        print(Colorate.Horizontal(Colors.red_to_white, Center.XCenter("[-] İşlem kullanıcı tarafından iptal edildi.")))
        return 0

    os.system('cls' if os.name == 'nt' else 'clear')
    print_banner()
    print()

    success = 0
    failed = 0

    for index, token in enumerate(tokens, start=1):
        client = DiscordClient(token)
        
        me_status, me_data = get_me(client)
        current_username = "Bilinmiyor"
        if me_status == 200 and isinstance(me_data, dict):
            current_username = me_data.get("username", "Bilinmiyor")

        status, data = set_guild_tag(client, guild_id)
        print_result(token, status, username=current_username)

        if status in (200, 201, 204):
            success += 1
        else:
            failed += 1

        if index < len(tokens):
            time.sleep(delay)

    print()
    
    summary_template = f"[+] {success}  |  [-] {failed}"
    centered_summary = Center.XCenter(summary_template)
    
    parts = centered_summary.split("[+]", 1)
    if len(parts) == 2:
        print(parts[0], end="")
        Write.Print("[+] ", Colors.white, interval=0)
        
        sub_parts = parts[1].split("|", 1)
        if len(sub_parts) == 2:
            print(Colorate.Horizontal(Colors.red_to_white, sub_parts[0]), end="")
            Write.Print("|  ", Colors.white, interval=0)
            
            hata_parts = sub_parts[1].split("[-]", 1)
            if len(hata_parts) == 2:
                print(hata_parts[0], end="")
                Write.Print("[-] ", Colors.white, interval=0)
                print(Colorate.Horizontal(Colors.red_to_white, hata_parts[1]))
            else:
                print(Colorate.Horizontal(Colors.red_to_white, sub_parts[1]))
        else:
            print(Colorate.Horizontal(Colors.red_to_white, parts[1]))
    else:
        print(Colorate.Horizontal(Colors.red_to_white, centered_summary))
        
    return 0 if failed == 0 else 2


if __name__ == "__main__":
    sys.exit(main())