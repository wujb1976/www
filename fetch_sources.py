import os
import re
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SOURCES_FILE = os.path.join(BASE_DIR, "sources.txt")
OUTPUT_FILE = os.path.join(BASE_DIR, "tvlist.txt")

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; IPTVSourceFetcher/1.0)"
}


def fetch(url):
    resp = requests.get(url, headers=HEADERS, timeout=20)
    resp.raise_for_status()
    resp.encoding = resp.apparent_encoding or "utf-8"
    return resp.text


def parse_m3u(text):
    channels = []
    pending_name = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#EXTINF:"):
            pending_name = line.split(",", 1)[1].strip() if "," in line else line[8:].strip()
            continue
        if line.startswith("#"):
            continue
        if pending_name and line.lower().startswith(("http://", "https://")):
            channels.append((pending_name, line.strip()))
        pending_name = None
    return channels


def parse_txt_line(line):
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    # 兼容“频道名,URL”以及频道名里带逗号的情况
    m = re.search(r",\s*(https?://)", line)
    if m:
        name = line[:m.start()].strip()
        url = line[m.start(1):].strip()
    elif "," in line:
        name, url = line.split(",", 1)
        name, url = name.strip(), url.strip()
    else:
        return None
    if not name or not url.lower().startswith(("http://", "https://")):
        return None
    return name, url


def parse_txt(text):
    channels = []
    for line in text.splitlines():
        item = parse_txt_line(line)
        if item:
            channels.append(item)
    return channels


def main():
    seen = set()
    channels = []

    with open(SOURCES_FILE, "r", encoding="utf-8-sig") as f:
        for line in f:
            url = line.strip()
            if not url or url.startswith("#"):
                continue
            print(f"拉取 {url} ...")
            try:
                text = fetch(url)
            except Exception as exc:
                print(f"  失败：{exc}")
                continue
            if "#EXTM3U" in text[:500]:
                items = parse_m3u(text)
            else:
                items = parse_txt(text)
            added = 0
            for name, stream_url in items:
                key = (name, stream_url)
                if key in seen:
                    continue
                seen.add(key)
                channels.append(key)
                added += 1
            print(f"  有效 {len(items)} 条，新增 {added} 条，累计 {len(channels)} 条")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for name, stream_url in channels:
            f.write(f"{name},{stream_url}\n")
    print(f"已写入 {OUTPUT_FILE}，共 {len(channels)} 条")


if __name__ == "__main__":
    main()
