from openai import OpenAI
import json
import os
import subprocess
from sqlalchemy.orm import Session
from backend.models.database import Episode
from tqdm import tqdm

class TranscriptionService:
    def __init__(self, config_path: str = "config.json"):
        with open(config_path, 'r') as f:
            self.config = json.load(f)

        # Get API key from environment variable
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")

        self.client = OpenAI(api_key=api_key)
        self.model = self.config["transcription_model"]
        self.max_file_size = 25 * 1024 * 1024  # 25MB in bytes
        self.chunk_dir = "data/temp_chunks"
        self.transcript_dir = "data/transcripts"
        os.makedirs(self.chunk_dir, exist_ok=True)
        os.makedirs(self.transcript_dir, exist_ok=True)

    def split_audio_file(self, audio_path: str, chunk_duration: int = 600) -> list:
        """Split audio file into chunks using ffmpeg"""
        file_size = os.path.getsize(audio_path)
        base_name = os.path.splitext(os.path.basename(audio_path))[0]

        # Calculate number of chunks needed
        chunks_needed = (file_size // self.max_file_size) + 1

        chunk_paths = []
        output_pattern = os.path.join(self.chunk_dir, f"{base_name}_chunk_%03d.mp3")

        try:
            # Use ffmpeg to split the file
            cmd = [
                'ffmpeg', '-i', audio_path,
                '-f', 'segment',
                '-segment_time', str(chunk_duration),
                '-c', 'copy',
                '-y',  # Overwrite existing files
                output_pattern
            ]

            subprocess.run(cmd, check=True, capture_output=True)

            # Find all created chunks
            chunk_index = 0
            while True:
                chunk_path = os.path.join(self.chunk_dir, f"{base_name}_chunk_{chunk_index:03d}.mp3")
                if os.path.exists(chunk_path):
                    chunk_paths.append(chunk_path)
                    chunk_index += 1
                else:
                    break

            return chunk_paths

        except subprocess.CalledProcessError as e:
            print(f"Error splitting audio: {e}")
            return []

    def transcribe_episode(self, episode: Episode, db: Session):
        """Transcribe an episode using OpenAI Whisper"""
        if not episode.local_audio_path:
            print(f"No audio file for episode: {episode.title}")
            return

        # Check if already transcribed with verification
        if episode.transcribed and episode.transcript:
            # Verify transcript content exists
            if len(episode.transcript.strip()) > 0:
                print(f"Episode already transcribed: {episode.title}")
                return
            else:
                print(f"Transcript empty, re-transcribing: {episode.title}")
                episode.transcribed = False
                db.commit()

        try:
            print(f"Transcribing: {episode.title}")

            # Check file size
            file_size = os.path.getsize(episode.local_audio_path)

            if file_size > self.max_file_size:
                print(f"File too large ({file_size / 1024 / 1024:.1f}MB), splitting into chunks...")
                chunk_paths = self.split_audio_file(episode.local_audio_path)

                if not chunk_paths:
                    print(f"Failed to split audio file for {episode.title}")
                    return None

                # Transcribe each chunk
                full_transcript = []
                for i, chunk_path in enumerate(chunk_paths):
                    print(f"Transcribing chunk {i+1}/{len(chunk_paths)}")
                    with open(chunk_path, "rb") as audio_file:
                        transcript = self.client.audio.transcriptions.create(
                            model=self.model,
                            file=audio_file,
                            response_format="text"
                        )
                        full_transcript.append(transcript)

                    # Clean up chunk
                    os.remove(chunk_path)

                # Combine transcripts
                episode.transcript = " ".join(full_transcript)
            else:
                # File is small enough, transcribe directly
                with open(episode.local_audio_path, "rb") as audio_file:
                    transcript = self.client.audio.transcriptions.create(
                        model=self.model,
                        file=audio_file,
                        response_format="text"
                    )
                    episode.transcript = transcript

            episode.transcribed = True
            db.commit()

            # Save transcript to file
            safe_title = "".join(c for c in episode.title if c.isalnum() or c in (' ', '-', '_')).rstrip()
            transcript_filename = f"{episode.id}_{safe_title[:50]}.txt"
            transcript_path = os.path.join(self.transcript_dir, transcript_filename)

            with open(transcript_path, 'w', encoding='utf-8') as f:
                f.write(f"Episode: {episode.title}\n")
                f.write(f"Podcast: {episode.podcast.title}\n")
                f.write(f"Published: {episode.published_date}\n")
                f.write(f"Duration: {episode.duration}s\n")
                f.write("="*80 + "\n\n")
                f.write(episode.transcript)

            print(f"Transcription complete for: {episode.title}")
            print(f"Saved to: {transcript_path}")
            return episode.transcript

        except Exception as e:
            print(f"Error transcribing {episode.title}: {e}")
            return None

    def transcribe_all_pending(self, db: Session):
        """Transcribe all episodes that haven't been transcribed yet"""
        pending_episodes = db.query(Episode).filter(
            Episode.transcribed == False,
            Episode.local_audio_path.isnot(None)
        ).all()

        print(f"Found {len(pending_episodes)} episodes to transcribe")

        for episode in tqdm(pending_episodes, desc="Transcribing episodes", unit="episode"):
            self.transcribe_episode(episode, db)
