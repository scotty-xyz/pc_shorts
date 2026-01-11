from openai import OpenAI
import json
import os
from sqlalchemy.orm import Session
from backend.models.database import Episode, AudioShort
from tqdm import tqdm

class SegmentationService:
    def __init__(self, config_path: str = "config.json"):
        with open(config_path, 'r') as f:
            self.config = json.load(f)

        # Get API key from environment variable
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")

        self.client = OpenAI(api_key=api_key)
        self.model = self.config["segmentation_model"]
        self.min_duration = self.config["short_min_duration"]
        self.max_duration = self.config["short_max_duration"]
        self.shorts_dir = "data/audio_shorts"
        os.makedirs(self.shorts_dir, exist_ok=True)

    def segment_episode(self, episode: Episode, db: Session):
        """Segment an episode into topic-based shorts using GPT-4"""
        if not episode.transcribed or not episode.transcript:
            print(f"Episode not transcribed: {episode.title}")
            return

        # Check if already segmented with verification
        if episode.segmented:
            # Verify shorts actually exist
            existing_shorts = db.query(AudioShort).filter(AudioShort.episode_id == episode.id).count()
            if existing_shorts > 0:
                print(f"Episode already segmented ({existing_shorts} shorts): {episode.title}")
                return
            else:
                print(f"Segmented flag set but no shorts found, re-segmenting: {episode.title}")
                episode.segmented = False
                db.commit()

        try:
            print(f"Segmenting: {episode.title}")

            # Use GPT-4 to identify topic segments
            segments = self._identify_segments(episode.transcript)

            if not segments:
                print(f"No segments identified for {episode.title}")
                return

            # Create AudioShort entries for each segment
            for i, segment in enumerate(segments):
                self._create_short(episode, segment, i, db)

            episode.segmented = True
            db.commit()
            print(f"Created {len(segments)} shorts for: {episode.title}")

        except Exception as e:
            print(f"Error segmenting {episode.title}: {e}")

    def _identify_segments(self, transcript: str) -> list:
        """Use GPT-4 to identify topic-based segments in the transcript"""
        prompt = f"""You are analyzing a podcast transcript to create engaging audio "shorts" similar to video shorts.

Your task:
1. Identify natural topic boundaries in the transcript
2. Create segments that are self-contained and interesting
3. Each segment should be between {self.min_duration} and {self.max_duration} seconds when spoken
4. Segments should capture complete thoughts or mini-stories
5. Prioritize segments that are engaging, surprising, educational, or entertaining

Transcript:
{transcript[:8000]}

Return a JSON array of segments with this structure:
[
  {{
    "start_char": 0,
    "end_char": 500,
    "estimated_duration": 45,
    "topic_summary": "Brief description of the topic",
    "transcript_text": "The actual transcript text for this segment"
  }}
]

Only include segments that meet the duration criteria and are interesting enough to be standalone shorts."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are a podcast content analyzer expert at creating engaging short-form content."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0.7
            )

            result = json.loads(response.choices[0].message.content)

            # Handle both direct array and object with segments key
            if isinstance(result, list):
                segments = result
            elif "segments" in result:
                segments = result["segments"]
            else:
                segments = []

            return segments

        except Exception as e:
            print(f"Error in GPT-4 segmentation: {e}")
            return []

    def _create_short(self, episode: Episode, segment: dict, index: int, db: Session):
        """Create an AudioShort database entry and extract audio"""
        # Estimate start/end times based on character positions
        # Approximate: average speaking rate is ~150 words/minute or ~2.5 words/second
        words_per_second = 2.5

        start_words = len(segment["transcript_text"][:segment.get("start_char", 0)].split())
        end_words = start_words + len(segment["transcript_text"].split())

        start_time = start_words / words_per_second
        end_time = end_words / words_per_second
        duration = segment.get("estimated_duration", end_time - start_time)

        # Create short entry
        short = AudioShort(
            episode_id=episode.id,
            start_time=start_time,
            end_time=end_time,
            duration=duration,
            transcript_text=segment["transcript_text"],
            topic_summary=segment.get("topic_summary", "")
        )
        db.add(short)
        db.commit()
        db.refresh(short)

        # Extract audio clip using ffmpeg
        if episode.local_audio_path and os.path.exists(episode.local_audio_path):
            short_path = os.path.join(self.shorts_dir, f"short_{short.id}.mp3")
            try:
                import subprocess
                # Use ffmpeg to extract the audio segment
                cmd = [
                    'ffmpeg',
                    '-i', episode.local_audio_path,
                    '-ss', str(start_time),
                    '-t', str(duration),
                    '-c', 'copy',
                    '-y',  # Overwrite
                    short_path
                ]
                subprocess.run(cmd, check=True, capture_output=True)
                short.local_audio_path = short_path
                db.commit()
                print(f"Created short {index + 1}: {segment.get('topic_summary', '')[:50]} (audio extracted)")
            except Exception as e:
                print(f"Warning: Could not extract audio for short {short.id}: {e}")
                short.local_audio_path = None
                db.commit()
                print(f"Created short {index + 1}: {segment.get('topic_summary', '')[:50]} (no audio)")
        else:
            print(f"Created short {index + 1}: {segment.get('topic_summary', '')[:50]} (no source audio)")

    def segment_all_pending(self, db: Session):
        """Segment all transcribed episodes that haven't been segmented yet"""
        pending_episodes = db.query(Episode).filter(
            Episode.transcribed == True,
            Episode.segmented == False
        ).all()

        print(f"Found {len(pending_episodes)} episodes to segment")

        for episode in tqdm(pending_episodes, desc="Segmenting episodes", unit="episode"):
            self.segment_episode(episode, db)
