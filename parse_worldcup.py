"""
Script tùy chọn: chuyển file worldcup.txt sang data/matches.json và data/matches.csv.
Nếu bạn thay worldcup.txt mới, chạy lại file này.
"""

import csv
import json
import re
from datetime import datetime
from pathlib import Path


SOURCE = Path("worldcup.txt")
OUT_DIR = Path("data")
OUT_DIR.mkdir(exist_ok=True)

date_re = re.compile(r"^(?P<dow>Th\s*\d|CN),\s*(?P<date>\d{2}/\d{2}/\d{4})$")
time_re = re.compile(r"^\d{2}:\d{2}$")
group_re = re.compile(r"^Bảng\s+([A-L])")


def parse_worldcup_text(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    matches = []
    i = 0

    while i < len(lines):
        m = date_re.match(lines[i])
        if not m:
            i += 1
            continue

        dow = m.group("dow")
        date = m.group("date")
        i += 1

        block = []
        while i < len(lines) and not date_re.match(lines[i]):
            block.append(lines[i])
            i += 1

        if not block:
            continue

        group = None
        home_code = away_code = home = away = None
        time = None
        status = "scheduled"
        scores = None

        if any("Kết thúc" in b for b in block):
            status = "finished"
            s = " ".join([b for b in block if b != "Kết thúc"])
            gm = group_re.match(s)
            if gm:
                group = "Bảng " + gm.group(1)

            rest = re.sub(r"^Bảng\s+[A-L]_?", "_", s)
            mt = re.match(r"^_([A-Z0-9]{3})\s+(.+?)\s+(\d+)_([A-Z0-9]{3})\s+(.+?)\s+(\d+)$", rest)
            if mt:
                home_code, home, hs, away_code, away, aw = mt.groups()
                scores = (int(hs), int(aw))
        else:
            first = block[0]
            gm = group_re.match(first)
            remainder = ""
            if gm:
                group = "Bảng " + gm.group(1)
                remainder = first[gm.end():].strip()

            data = []
            if remainder:
                data.append(remainder)
            data += block[1:]

            teams = []
            idx = 0
            while idx < len(data):
                item = data[idx]
                if item.startswith("_"):
                    parts = item.split(maxsplit=1)
                    code = parts[0][1:]
                    if len(parts) > 1:
                        name = parts[1].strip()
                        idx += 1
                    else:
                        name = data[idx + 1] if idx + 1 < len(data) else ""
                        idx += 2
                    teams.append((code, name))
                else:
                    idx += 1

            for item in reversed(data):
                if time_re.match(item):
                    time = item
                    break

            if len(teams) >= 2:
                home_code, home = teams[0]
                away_code, away = teams[1]

        dt = datetime.strptime(date, "%d/%m/%Y").date()
        matches.append({
            "id": len(matches) + 1,
            "date": date,
            "day_of_week": dow,
            "time_vn": time,
            "group": group,
            "home_code": home_code,
            "home_team": home,
            "away_code": away_code,
            "away_team": away,
            "status": status,
            "home_score": scores[0] if scores else None,
            "away_score": scores[1] if scores else None,
            "date_iso": dt.isoformat(),
            "datetime_vn": f"{dt.isoformat()} {time}:00" if time else None,
        })

    return matches


def main():
    text = SOURCE.read_text(encoding="utf-8")
    matches = parse_worldcup_text(text)

    (OUT_DIR / "matches.json").write_text(
        json.dumps(matches, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    with open(OUT_DIR / "matches.csv", "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(matches[0].keys()))
        writer.writeheader()
        writer.writerows(matches)

    print(f"Đã tạo {len(matches)} trận.")


if __name__ == "__main__":
    main()
