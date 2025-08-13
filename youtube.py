import os
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.formatters import TextFormatter
from pytube import YouTube, Channel, extract
import time

def get_all_channel_video_urls(channel_url):
    """Get all video URLs from a YouTube channel"""
    try:
        # Handle both channel URL formats
        if '@' in channel_url:
            channel_id = channel_url.split('@')[1].split('/')[0]
            channel = Channel(f'https://www.youtube.com/channel/{channel_id}')
        else:
            channel = Channel(channel_url)
        
        print(f"Fetching videos from channel: {channel.channel_name}")
        
        video_urls = []
        for video in channel.videos:
            video_urls.append(f"https://www.youtube.com/watch?v={video.video_id}")
            print(f"Found video: {video.title}")
        
        return video_urls
    
    except Exception as e:
        print(f"Error getting channel videos: {str(e)}")
        return []

def get_video_transcript(video_url, output_folder="transcripts"):
    """Get transcript for a single video and save it to a file"""
    try:
        # Extract video ID from URL
        video_id = video_url.split("v=")[1].split("&")[0]
        yt = YouTube(video_url)
        
        print(f"\nProcessing video: {yt.title}")
        print(f"Video URL: {video_url}")
        
        # Fetch transcript
        transcript = YouTubeTranscriptApi.get_transcript(video_id)
        
        # Format the transcript
        formatter = TextFormatter()
        formatted_transcript = formatter.format_transcript(transcript)
        
        # Create output folder if it doesn't exist
        os.makedirs(output_folder, exist_ok=True)
        
        # Save to file
        filename = f"{output_folder}/{yt.title.replace('/', '_')[:100]}.txt"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(f"Title: {yt.title}\n")
            f.write(f"URL: {video_url}\n\n")
            f.write(formatted_transcript)
        
        print(f"Successfully saved transcript to: {filename}")
        return True
        
    except Exception as e:
        print(f"Error processing {video_url}: {str(e)}")
        return False

def main():
    # Try both URL formats
    channel_urls = [
        "https://www.youtube.com/@chemothermiaoncologycenter667/videos",
        "https://www.youtube.com/channel/UC-chemothermiaoncologycenter667"  # Example, replace with actual
    ]
    
    output_folder = "chemothermia_transcripts"
    
    print("Starting YouTube Transcript Fetcher")
    print("=" * 50)
    
    # Get all video URLs from the channel
    video_urls = []
    for url in channel_urls:
        video_urls = get_all_channel_video_urls(url)
        if video_urls:
            break
    
    if not video_urls:
        print("Error: Could not fetch videos from any provided channel URL")
        return
    
    print(f"\nFound {len(video_urls)} videos. Starting transcript extraction...")
    
    # Process each video
    success_count = 0
    for i, video_url in enumerate(video_urls, 1):
        print(f"\nProcessing video {i} of {len(video_urls)}")
        if get_video_transcript(video_url, output_folder):
            success_count += 1
        # Add a small delay to avoid hitting rate limits
        time.sleep(1)
    
    print("\n" + "=" * 50)
    print(f"Finished processing. Successfully downloaded {success_count} out of {len(video_urls)} transcripts.")
    print(f"Transcripts saved in folder: {output_folder}")

if __name__ == "__main__":
    main()
