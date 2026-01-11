import feedparser
import httpx
import os
from datetime import datetime
from sqlalchemy.orm import Session
from backend.models.database import Podcast, Episode
import json
from tqdm import tqdm

class PodcastDownloader:
    def __init__(self, config_path: str = "config.json"):
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        self.download_dir = "data/podcasts"
        os.makedirs(self.download_dir, exist_ok=True)

    def fetch_and_store_podcasts(self, db: Session):
        """Fetch all podcasts from whitelist and store in database"""
        print("=" * 80)
        print("PODCAST DOWNLOAD PIPELINE")
        print("=" * 80)

        for rss_url in self.config["podcast_whitelist"]:
            print(f"\nFetching podcast from: {rss_url}")
            self._process_feed(rss_url, db)

        # Print summary
        self._print_download_summary(db)
        self._save_download_manifest(db)

    def _print_download_summary(self, db: Session):
        """Print download statistics"""
        from backend.models.database import Podcast, Episode

        total_episodes = db.query(Episode).count()
        completed = db.query(Episode).filter(Episode.download_status == "completed").count()
        failed = db.query(Episode).filter(Episode.download_status == "failed").count()
        pending = db.query(Episode).filter(Episode.download_status == "pending").count()
        in_progress = db.query(Episode).filter(Episode.download_status == "in_progress").count()

        total_size = db.query(Episode).filter(Episode.file_size.isnot(None)).with_entities(
            Episode.file_size
        ).all()
        total_mb = sum(size[0] for size in total_size if size[0]) / 1024 / 1024

        print("\n" + "=" * 80)
        print("DOWNLOAD SUMMARY")
        print("=" * 80)
        print(f"Total episodes: {total_episodes}")
        print(f"  ✓ Completed: {completed}")
        print(f"  ✗ Failed: {failed}")
        print(f"  ○ Pending: {pending}")
        print(f"  ⋯ In Progress: {in_progress}")
        print(f"Total downloaded: {total_mb:.1f} MB")
        print("=" * 80)

    def _save_download_manifest(self, db: Session):
        """Save download manifest to file for tracking"""
        from backend.models.database import Podcast, Episode
        import json

        manifest = {
            "generated_at": datetime.now().isoformat(),
            "podcasts": []
        }

        podcasts = db.query(Podcast).all()
        for podcast in podcasts:
            episodes = db.query(Episode).filter(Episode.podcast_id == podcast.id).all()

            podcast_data = {
                "title": podcast.title,
                "rss_url": podcast.rss_url,
                "total_episodes": len(episodes),
                "episodes": []
            }

            for ep in episodes:
                episode_data = {
                    "id": ep.id,
                    "title": ep.title,
                    "guid": ep.guid,
                    "audio_url": ep.audio_url,
                    "local_path": ep.local_audio_path,
                    "download_status": ep.download_status,
                    "file_size_mb": round(ep.file_size / 1024 / 1024, 2) if ep.file_size else None,
                    "downloaded_at": ep.downloaded_at.isoformat() if ep.downloaded_at else None,
                    "download_error": ep.download_error,
                    "published_date": ep.published_date.isoformat() if ep.published_date else None,
                    "transcribed": ep.transcribed,
                    "segmented": ep.segmented
                }
                podcast_data["episodes"].append(episode_data)

            manifest["podcasts"].append(podcast_data)

        # Save manifest
        manifest_path = os.path.join(self.download_dir, "download_manifest.json")
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)

        print(f"\nDownload manifest saved to: {manifest_path}")

    def _process_feed(self, rss_url: str, db: Session):
        """Process a single RSS feed"""
        feed = feedparser.parse(rss_url)

        if not feed.entries:
            print(f"No entries found for {rss_url}")
            return

        # Get or create podcast
        podcast = db.query(Podcast).filter(Podcast.rss_url == rss_url).first()
        if not podcast:
            podcast = Podcast(
                title=feed.feed.get('title', 'Unknown'),
                rss_url=rss_url,
                description=feed.feed.get('description', '')
            )
            db.add(podcast)
            db.commit()
            db.refresh(podcast)
            print(f"Created podcast: {podcast.title}")

        # Process episodes
        episodes = feed.entries[:5]  # Limit to 5 most recent episodes for testing
        for entry in tqdm(episodes, desc=f"Processing {podcast.title}", unit="episode", leave=False):
            self._process_episode(entry, podcast, db)

    def _process_episode(self, entry, podcast: Podcast, db: Session):
        """Process a single episode"""
        # Extract GUID for deduplication
        guid = entry.get('id') or entry.get('guid', {}).get('value') if isinstance(entry.get('guid'), dict) else entry.get('guid')

        # Check if episode already exists by GUID
        existing = None
        if guid:
            existing = db.query(Episode).filter(Episode.guid == guid).first()

        # Fallback to audio URL check if no GUID
        audio_url = self._get_audio_url(entry)
        if not audio_url:
            return

        if not existing:
            existing = db.query(Episode).filter(
                Episode.podcast_id == podcast.id,
                Episode.audio_url == audio_url
            ).first()

        if existing:
            # Check if download completed successfully
            if existing.download_status == "completed" and existing.local_audio_path and os.path.exists(existing.local_audio_path):
                print(f"Episode already downloaded: {entry.get('title', 'Unknown')}")
                return
            elif existing.download_status == "failed":
                print(f"Retrying failed download: {entry.get('title', 'Unknown')}")
                episode = existing
            else:
                print(f"Episode already exists: {entry.get('title', 'Unknown')}")
                return
        else:
            # Parse published date
            published_date = None
            if hasattr(entry, 'published_parsed') and entry.published_parsed:
                published_date = datetime(*entry.published_parsed[:6])

            # Create episode
            episode = Episode(
                podcast_id=podcast.id,
                title=entry.get('title', 'Unknown'),
                guid=guid,
                audio_url=audio_url,
                description=entry.get('description', ''),
                published_date=published_date,
                duration=self._get_duration(entry),
                download_status="pending"
            )
            db.add(episode)
            db.commit()
            db.refresh(episode)
            print(f"Created episode: {episode.title}")

        # Download audio
        self._download_audio(episode, db)

    def _get_audio_url(self, entry) -> str:
        """Extract audio URL from feed entry"""
        if hasattr(entry, 'enclosures') and entry.enclosures:
            for enclosure in entry.enclosures:
                if 'audio' in enclosure.get('type', ''):
                    return enclosure.get('href', '')

        # Try links
        if hasattr(entry, 'links'):
            for link in entry.links:
                if 'audio' in link.get('type', ''):
                    return link.get('href', '')

        return ''

    def _get_duration(self, entry) -> int:
        """Extract duration in seconds from feed entry"""
        if hasattr(entry, 'itunes_duration'):
            duration_str = entry.itunes_duration
            try:
                # Handle HH:MM:SS or MM:SS or just seconds
                parts = duration_str.split(':')
                if len(parts) == 3:
                    return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
                elif len(parts) == 2:
                    return int(parts[0]) * 60 + int(parts[1])
                else:
                    return int(duration_str)
            except:
                pass
        return 0

    def _download_audio(self, episode: Episode, db: Session):
        """Download audio file for episode"""
        if not episode.audio_url:
            episode.download_status = "failed"
            episode.download_error = "No audio URL available"
            db.commit()
            return

        # Create filename
        safe_title = "".join(c for c in episode.title if c.isalnum() or c in (' ', '-', '_')).rstrip()
        filename = f"{episode.id}_{safe_title[:50]}.mp3"
        filepath = os.path.join(self.download_dir, filename)

        # Skip if already downloaded and file exists
        if os.path.exists(filepath) and episode.download_status == "completed":
            # Verify file integrity
            actual_size = os.path.getsize(filepath)
            if episode.file_size and actual_size == episode.file_size:
                print(f"Already downloaded (verified): {episode.title}")
                return
            else:
                print(f"File integrity mismatch, re-downloading: {episode.title}")

        try:
            # Mark as in progress
            episode.download_status = "in_progress"
            db.commit()

            print(f"Downloading audio: {episode.title}")
            with httpx.stream("GET", episode.audio_url, follow_redirects=True, timeout=300.0) as response:
                response.raise_for_status()
                total_size = int(response.headers.get('content-length', 0))

                with open(filepath, 'wb') as f:
                    with tqdm(total=total_size, unit='B', unit_scale=True, desc=episode.title[:30], leave=False) as pbar:
                        downloaded = 0
                        for chunk in response.iter_bytes(chunk_size=8192):
                            f.write(chunk)
                            downloaded += len(chunk)
                            pbar.update(len(chunk))

            # Verify file was written
            actual_size = os.path.getsize(filepath)

            # Mark as completed
            episode.local_audio_path = filepath
            episode.file_size = actual_size
            episode.download_status = "completed"
            episode.downloaded_at = datetime.now()
            episode.download_error = None
            db.commit()

            print(f"Downloaded: {filepath} ({actual_size / 1024 / 1024:.1f}MB)")

        except Exception as e:
            # Mark as failed
            episode.download_status = "failed"
            episode.download_error = str(e)
            db.commit()
            print(f"Error downloading {episode.title}: {e}")

            # Clean up partial download
            if os.path.exists(filepath):
                os.remove(filepath)
