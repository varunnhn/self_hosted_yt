import json
import re
import subprocess
import sys
from pathlib import Path

OUT_DIR = Path("yt_semantic_test_set")

TOPICS = {
    "01_power_pressure_meanings": [
        ("Power is not energy: why the difference matters", "Technology Connections"),
        ("The Hidden Engineering of Pressure Regulators", "Practical Engineering"),
        ("Why Are There So Many Different Transmission Towers?", "Practical Engineering"),
        ("Alkaline batteries are obsolete — but not for the reason you'd think", "Technology Connections"),
    ],
    "02_counterintuitive_traps": [
        ("The medical test paradox, and redesigning Bayes' rule", "3Blue1Brown"),
        ("This mechanism shrinks when pulled", "Veritasium"),
        ("The quick proof of Bayes' theorem", "3Blue1Brown"),
        ("The Biggest Misconception in Physics", "Veritasium"),
    ],
    "03_psychology_social_friction": [
        ("Loneliness", "Kurzgesagt"),
        ("Tired of Doomscrolling?", "Kurzgesagt"),
        ("An Antidote to Dissatisfaction", "Kurzgesagt"),
        ("What Is Intelligence? Where Does it Begin?", "Kurzgesagt"),
    ],
    "04_legacy_media_quirks": [
        ("Dot matrix printers could print in full color. Sort of.", "Technology Connections"),
        ("This cassette player is built into an 8-track cartridge", "Technology Connections"),
        ("VHS-C: a lazy idea that's also perfect", "Technology Connections"),
        ("Video projectors used to be ridiculously cool", "Technology Connections"),
    ],
}


def normalize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def find_best_match(title: str, channel: str, search_limit: int = 5) :
    query = f"ytsearch{search_limit}:{title} {channel}"
    cmd = ["yt-dlp", "--dump-json", "--no-playlist", "--quiet", query]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not proc.stdout.strip():
        return None

    candidates = []
    for line in proc.stdout.strip().splitlines():
        try:
            candidates.append(json.loads(line))
        except json.JSONDecodeError:
            continue

    if not candidates:
        return None

    target_title_words = normalize(title)
    target_channel_words = normalize(channel)

    def score(item: dict) -> tuple[int, int]:
        cand_title = normalize(item.get("title", ""))
        cand_channel = normalize(item.get("channel", "") or item.get("uploader", ""))
        title_overlap = len(target_title_words & cand_title)
        channel_overlap = len(target_channel_words & cand_channel)
        return (channel_overlap * 2 + title_overlap, title_overlap)

    return max(candidates, key=score)


def download_video(url: str, dest_dir: Path) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    out_template = str(dest_dir / "%(id)s - %(title).80s.%(ext)s")

    cmd = [
        "yt-dlp",
        "--no-playlist",
        # Keep local test storage light: up to 720p mp4/mkv with audio
        "-f", "bv*[height<=720][ext=mp4]+ba[ext=m4a]/b[height<=720]/b",
        "--merge-output-format", "mp4",
        # Grab manual or auto-generated English subtitles for search indexing
        "--write-subs",
        "--write-auto-subs",
        "--sub-langs", "en.*,en",
        "--sub-format", "vtt/srt/best",
        # Save full metadata JSON alongside each video
        "--write-info-json",
        "--no-write-comments",
        "-o", out_template,
        url,
    ]
    subprocess.run(cmd, check=False)


def main() -> None:
    manifest = []

    for topic, videos in TOPICS.items():
        topic_dir = OUT_DIR / topic
        print(f"\n=== Topic: {topic} ===")
        for title, channel in videos:
            print(f"Searching: {title} ({channel})")
            match = find_best_match(title, channel)
            if not match or not match.get("webpage_url"):
                print(f"  [!] Could not find match for: {title}")
                continue

            found_title = match.get("title", "")
            found_channel = match.get("channel") or match.get("uploader") or ""
            url = match["webpage_url"]
            print(f"  -> Matched: {found_title} [{found_channel}] ({url})")

            download_video(url, topic_dir)
            manifest.append({
                "topic": topic,
                "expected_title": title,
                "expected_channel": channel,
                "matched_title": found_title,
                "matched_channel": found_channel,
                "video_id": match.get("id"),
                "duration": match.get("duration"),
                "url": url,
            })

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nDone. Saved manifest with {len(manifest)} entries to {manifest_path}")


if __name__ == "__main__":
    if subprocess.run(["yt-dlp", "--version"], capture_output=True).returncode != 0:
        print("yt-dlp is not installed or not on PATH. Install it with: pip install yt-dlp", file=sys.stderr)
        sys.exit(1)
    main()
    