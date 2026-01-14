from openai import OpenAI
import json
import os
import time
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
        self.chunk_size = 12000  # Characters per chunk for processing
        self.min_quality_score = 7  # Minimum score to keep a segment
        self.max_shorts_per_episode = 10  # Cap on shorts per episode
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

    def _chunk_transcript(self, transcript: str) -> list:
        """Split transcript into overlapping chunks for processing"""
        chunks = []
        overlap = 500  # Character overlap between chunks

        for i in range(0, len(transcript), self.chunk_size - overlap):
            chunk = transcript[i:i + self.chunk_size]
            chunks.append({
                "text": chunk,
                "start_offset": i
            })

        return chunks

    def _identify_segments(self, transcript: str) -> list:
        """Use GPT-4 to identify high-value segments across the full transcript"""
        chunks = self._chunk_transcript(transcript)
        all_candidates = []

        print(f"  Processing {len(chunks)} transcript chunks...")

        # Pass 1: Identify candidates from each chunk
        for i, chunk in enumerate(chunks):
            candidates = self._analyze_chunk(chunk["text"], chunk["start_offset"], i + 1, len(chunks))
            all_candidates.extend(candidates)

        if not all_candidates:
            return []

        print(f"  Found {len(all_candidates)} candidate segments, filtering...")

        # Pass 2: Filter and rank the best segments
        filtered_segments = self._filter_and_rank_segments(all_candidates)

        print(f"  Selected {len(filtered_segments)} high-quality segments")
        return filtered_segments

    def _analyze_chunk(self, chunk_text: str, start_offset: int, chunk_num: int, total_chunks: int) -> list:
        """Analyze a single chunk of transcript for high-value segments"""
        prompt = f"""You are an expert content curator finding the most valuable moments in podcast transcripts.

TASK: Identify segments that deliver maximum value to listeners as standalone "shorts" (30-180 seconds).

HIGH-VALUE SEGMENT CRITERIA (look for these specifically):

1. COUNTERINTUITIVE INSIGHTS - Ideas that challenge common assumptions
   Example: "Most people think X, but actually Y because..."

2. SURPRISING FACTS/STATISTICS - Memorable data points that make people think
   Example: "Only 3% of people actually do this, which means..."

3. ACTIONABLE ADVICE - Clear, specific takeaways listeners can apply
   Example: "The one thing you should do every morning is..."

4. COMPELLING STORIES - Mini-narratives with emotional resonance
   Example: Personal anecdotes, case studies, transformative moments

5. EXPERT EXPLANATIONS - Complex topics made simple and clear
   Example: "Think of it like this..." followed by a great analogy

6. PROVOCATIVE IDEAS - Debate-worthy statements that spark thinking
   Example: Controversial takes, bold predictions, paradigm shifts

REQUIREMENTS:
- Segment MUST be self-contained (understandable without prior context)
- Duration: {self.min_duration}-{self.max_duration} seconds when spoken (~2.5 words/second)
- Must have a clear beginning and satisfying conclusion
- Avoid segments that are just introductions, ads, or small talk

TRANSCRIPT CHUNK ({chunk_num}/{total_chunks}):
{chunk_text}

Return a JSON object with this structure:
{{
  "segments": [
    {{
      "transcript_text": "The exact text from the transcript",
      "topic_summary": "One-line description of the key insight",
      "value_type": "One of: counterintuitive, surprising_fact, actionable, story, explanation, provocative",
      "quality_score": 8,
      "estimated_duration": 60,
      "self_contained": true,
      "why_valuable": "Brief explanation of why this segment is worth sharing"
    }}
  ]
}}

SCORING GUIDE (quality_score 1-10):
- 9-10: Exceptional - would go viral, highly shareable
- 7-8: Strong - clearly valuable, worth creating a short
- 5-6: Decent - interesting but not standout
- 1-4: Weak - skip these

Only include segments scoring 6 or higher. Return empty segments array if nothing qualifies."""

        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": "You are a podcast content curator with expertise in identifying viral-worthy moments. You have high standards and only select truly valuable content."},
                        {"role": "user", "content": prompt}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.5
                )

                result = json.loads(response.choices[0].message.content)
                segments = result.get("segments", [])

                # Add chunk offset to track position
                for seg in segments:
                    seg["chunk_offset"] = start_offset

                return segments

            except Exception as e:
                error_str = str(e)
                if "rate_limit" in error_str.lower() or "429" in error_str:
                    wait_time = (attempt + 1) * 5  # 5s, 10s, 15s backoff
                    print(f"  Rate limited, waiting {wait_time}s before retry...")
                    time.sleep(wait_time)
                    continue
                print(f"  Error analyzing chunk {chunk_num}: {e}")
                return []

        print(f"  Failed after {max_retries} retries for chunk {chunk_num}")
        return []

    def _filter_and_rank_segments(self, candidates: list) -> list:
        """Filter candidates by quality and select the best ones"""
        # Filter by minimum quality score and self-contained requirement
        qualified = [
            seg for seg in candidates
            if seg.get("quality_score", 0) >= self.min_quality_score
            and seg.get("self_contained", True)
        ]

        # Sort by quality score descending
        qualified.sort(key=lambda x: x.get("quality_score", 0), reverse=True)

        # Take top segments up to max limit
        top_segments = qualified[:self.max_shorts_per_episode]

        # Deduplicate similar segments (by checking text overlap)
        deduped = self._deduplicate_segments(top_segments)

        return deduped

    def _deduplicate_segments(self, segments: list) -> list:
        """Remove segments with significant text overlap"""
        if not segments:
            return []

        unique = [segments[0]]

        for seg in segments[1:]:
            seg_text = seg.get("transcript_text", "").lower()
            is_duplicate = False

            for existing in unique:
                existing_text = existing.get("transcript_text", "").lower()
                # Check for significant overlap (more than 50% of shorter text)
                shorter_len = min(len(seg_text), len(existing_text))
                if shorter_len > 0:
                    # Simple overlap check using common substrings
                    overlap = sum(1 for a, b in zip(seg_text[:shorter_len], existing_text[:shorter_len]) if a == b)
                    if overlap / shorter_len > 0.5:
                        is_duplicate = True
                        break

            if not is_duplicate:
                unique.append(seg)

        return unique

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
