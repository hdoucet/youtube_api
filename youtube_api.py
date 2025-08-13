import os
import json
from time import sleep

from googleapiclient.discovery import build
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import NoTranscriptFound, TranscriptsDisabled

# Configuration
CHANNEL_ID = "UCa5xQRbbb8gUddRRc-ItjBw"  # ChemoThermia Oncology Center
OUTPUT_FOLDER = "transcripts"
API_KEY = "AIzaSyD4U13RH44FncV4lTJa2ZiNguFWBYRixUo"  # Replace with your API key

def fetch_all_videos(api_key, channel_id):
    """Fetches all video IDs from a YouTube channel using the YouTube Data API."""
    youtube = build("youtube", "v3", developerKey=api_key)
    videos = []
    next_page_token = None

    try:
        while True:
            # Get uploads playlist ID (required to list channel videos)
            channel_response = youtube.channels().list(
                part="contentDetails",
                id=channel_id
            ).execute()

            if not channel_response.get("items"):
                raise ValueError("Channel not found or no videos uploaded.")

            uploads_playlist_id = channel_response["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]

            # Fetch videos from the uploads playlist
            playlist_response = youtube.playlistItems().list(
                part="snippet",
                playlistId=uploads_playlist_id,
                maxResults=50,
                pageToken=next_page_token
            ).execute()

            for item in playlist_response.get("items", []):
                video_id = item["snippet"]["resourceId"]["videoId"]
                video_title = item["snippet"]["title"]
                videos.append({
                    "id": video_id,
                    "title": video_title,
                    "url": f"https://youtube.com/watch?v={video_id}"
                })

            next_page_token = playlist_response.get("nextPageToken")
            if not next_page_token:
                break

        return videos

    except Exception as e:
        print(f"Error fetching videos: {e}")
        return []

def fetch_transcript(video_id, video_title):
    """Fetches available transcripts for a video (prioritizes manual transcripts)."""
    try:
        # List all available transcripts
        transcript_list = YouTubeTranscriptApi.list_transcripts(video_id)

        # Try to fetch the first available transcript (manual preferred)
        for transcript in transcript_list:
            transcript_data = transcript.fetch()
            return {
                "success": True,
                "language": transcript.language_code,
                "transcript": transcript_data,
                "is_generated": transcript.is_generated
            }

        # If no transcripts found
        return {"success": False, "error": "No transcripts available"}

    except NoTranscriptFound:
        return {"success": False, "error": "No transcripts found"}
    except TranscriptsDisabled:
        return {"success": False, "error": "Transcripts disabled for this video"}
    except Exception as e:
        return {"success": False, "error": str(e)}

def save_transcript(video_data, transcript_result):
    """Saves transcript data to a JSON file."""
    # Convert transcript objects to a serializable format
    serializable_transcript = [
        {
            "text": segment.text,
            "start": segment.start,
            "duration": segment.duration
        }
        for segment in transcript_result["transcript"]
    ]

    output = {
        "video_id": video_data["id"],
        "title": video_data["title"],
        "url": video_data["url"],
        "transcript": {
            "success": transcript_result["success"],
            "language": transcript_result["language"],
            "is_generated": transcript_result["is_generated"],
            "data": serializable_transcript
        }
    }

    filename = f"{OUTPUT_FOLDER}/{video_data['id']}.json"
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

def main():
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    print(f"Fetching videos from channel: {CHANNEL_ID}")

    # Step 1: Fetch all videos using YouTube Data API
    videos = fetch_all_videos(API_KEY, CHANNEL_ID)
    print(f"Found {len(videos)} videos. Checking for existing transcripts...")

    # Step 2: Check for existing transcripts and filter videos
    videos_to_process = []
    for video in videos:
        transcript_file = f"{OUTPUT_FOLDER}/{video['id']}.json"
        if not os.path.exists(transcript_file):
            videos_to_process.append(video)
        else:
            print(f"  ✓ Transcript already exists for: {video['title']}")

    print(f"\nFound {len(videos_to_process)} videos needing transcript extraction.")

    # Step 3: Fetch transcripts for videos without existing transcripts
    download_all = False
    for i, video in enumerate(videos_to_process, 1):
        sleep(10)
        print(f"\nProcessing video {i}/{len(videos_to_process)}: {video['title']}")

        # Check if transcript exists
        transcript_result = fetch_transcript(video["id"], video["title"])
        if not transcript_result["success"]:
            print(f"  × Skipped: {transcript_result['error']}")
            continue

        print(f"  ✓ Found transcript (Language: {transcript_result['language']})")

        # Prompt user unless download_all is True
        if not download_all:
            while True:
                user_input = input("Download transcript? (yes/no/remaining): ").strip().lower()
                if user_input in ["yes", "no", "remaining"]:
                    break
                print("Invalid input. Please enter 'yes', 'no', or 'remaining'.")

            if user_input == "no":
                print("  × Skipped: User chose not to download")
                continue
            elif user_input == "remaining":
                download_all = True

        # Download and save the transcript
        save_transcript(video, transcript_result)
        print("  ✓ Transcript saved")

if __name__ == "__main__":
    main()