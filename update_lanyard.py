from datetime import datetime, timezone
from html import escape
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
import json

USER_ID = "1440719086114967683"
README = Path("README.md")
START = "<!-- LANYARD:START -->"
END = "<!-- LANYARD:END -->"
API_URL = f"https://api.lanyard.rest/v1/users/{USER_ID}"


def fetch_presence():
    request = Request(API_URL, headers={"User-Agent": "zool-github-profile/1.0"})
    try:
        with urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError) as exc:
        raise SystemExit(f"Could not reach Lanyard: {exc}") from exc

    if not payload.get("success") or not payload.get("data"):
        raise SystemExit(
            "no presence"
            "join Lanyard server"
        )
    return payload["data"]


def status_label(status):
    return {
        "online": "● online",
        "idle": "◐ idle",
        "dnd": "⛔ do not disturb",
        "offline": "○ offline",
    }.get(status, "○ offline")


def render(data):
    user = data.get("discord_user") or {}
    username = escape(user.get("global_name") or user.get("username") or "Discord user")
    status = status_label(data.get("discord_status"))
    avatar = f"https://api.lanyard.rest/{USER_ID}.png"

    lines = [
        f'<p align="center"><img src="{avatar}" width="96" alt="Discord avatar" /></p>',
        f'<p align="center"><strong>{username}</strong> · {status}</p>',
        "",
    ]

    spotify = data.get("spotify")
    if data.get("listening_to_spotify") and spotify:
        song = escape(spotify.get("song") or "Unknown track")
        artist = escape(spotify.get("artist") or "Unknown artist")
        album = escape(spotify.get("album") or "")
        art = spotify.get("album_art_url")
        track_id = spotify.get("track_id")
        if art:
            lines.append(
                f'<p align="center"><img src="{escape(art, quote=True)}" '
                f'width="120" alt="Album artwork" /></p>'
            )
        track_line = f"**{song}**  \n{artist}"
        if album:
            track_line += f"  \n<sub>{album}</sub>"
        if track_id:
            track_line = f"[{track_line}](https://open.spotify.com/track/{track_id})"
        lines += ["<p align=\"center\">♫ **LISTENING TO SPOTIFY**</p>", "", 
                  f"<p align=\"center\">{track_line}</p>", ""]
    else:
        lines += ["<p align=\"center\">♫ not listening to Spotify right now</p>", ""]

    activities = data.get("activities") or []
    visible = [
        activity for activity in activities
        if activity.get("name") not in ("Spotify", "Custom Status")
        and activity.get("type") != 4
    ]

    lines += ["**ACTIVITY**", ""]
    if visible:
        for activity in visible:
            name = escape(activity.get("name") or "Activity")
            details = escape(activity.get("details") or "")
            state = escape(activity.get("state") or "")
            description = " · ".join(part for part in (details, state) if part)
            lines.append(f"- **{name}**" + (f" — {description}" if description else ""))
    else:
        lines.append("- no active game or app detected")

    custom_statuses = [
        activity for activity in activities
        if activity.get("type") == 4 or activity.get("name") == "Custom Status"
    ]
    if custom_statuses:
        custom = custom_statuses[0]
        state = escape(custom.get("state") or custom.get("name") or "")
        if state:
            lines += ["", f"> {state}"]

    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines += ["", f"<sub>Last updated: {updated}</sub>"]
    return "\n".join(lines)


def main():
    if not README.exists():
        raise SystemExit("README.md was not found. Run this script from the repository root.")
    content = README.read_text(encoding="utf-8")
    if START not in content or END not in content:
        raise SystemExit("README.md is missing the LANYARD:START / LANYARD:END markers.")

    data = fetch_presence()
    section = render(data)
    before, remainder = content.split(START, 1)
    _, after = remainder.split(END, 1)
    updated = before + START + "\n" + section + "\n" + END + after
    README.write_text(updated, encoding="utf-8")
    print("Updated Discord presence in README.md")


if __name__ == "__main__":
    main()
