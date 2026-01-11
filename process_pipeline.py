"""
Helper script to run the full content processing pipeline
"""
from backend.models.database import init_db, SessionLocal, Podcast, Episode, AudioShort
from backend.services.podcast_downloader import PodcastDownloader
from backend.services.transcription import TranscriptionService
from backend.services.segmentation import SegmentationService
from backend.services.embeddings import EmbeddingService

def print_pipeline_status(db):
    """Print current status of all pipeline stages"""
    print("\n" + "=" * 80)
    print("PIPELINE STATUS")
    print("=" * 80)

    total_episodes = db.query(Episode).count()

    # Download status
    downloaded = db.query(Episode).filter(Episode.download_status == "completed").count()
    download_failed = db.query(Episode).filter(Episode.download_status == "failed").count()
    download_pending = total_episodes - downloaded - download_failed

    # Transcription status
    transcribed = db.query(Episode).filter(Episode.transcribed == True).count()
    transcribe_pending = downloaded - transcribed

    # Segmentation status
    segmented = db.query(Episode).filter(Episode.segmented == True).count()
    total_shorts = db.query(AudioShort).count()
    segment_pending = transcribed - segmented

    # Embedding status
    shorts_with_embeddings = db.query(AudioShort).filter(AudioShort.embedding.isnot(None)).count()
    embedding_pending = total_shorts - shorts_with_embeddings

    print(f"\n1. DOWNLOAD:")
    print(f"   ✓ Completed: {downloaded}/{total_episodes}")
    print(f"   ✗ Failed: {download_failed}")
    print(f"   ○ Pending: {download_pending}")

    print(f"\n2. TRANSCRIPTION:")
    print(f"   ✓ Completed: {transcribed}/{downloaded}")
    print(f"   ○ Pending: {transcribe_pending}")

    print(f"\n3. SEGMENTATION:")
    print(f"   ✓ Completed: {segmented}/{transcribed} episodes")
    print(f"   → Created: {total_shorts} shorts")
    print(f"   ○ Pending: {segment_pending}")

    print(f"\n4. EMBEDDINGS:")
    print(f"   ✓ Completed: {shorts_with_embeddings}/{total_shorts}")
    print(f"   ○ Pending: {embedding_pending}")

    print("\n" + "=" * 80)

    return {
        'downloaded': downloaded,
        'transcribed': transcribed,
        'segmented': segmented,
        'total_shorts': total_shorts,
        'embedded': shorts_with_embeddings
    }

def run_pipeline():
    """Run the complete content processing pipeline"""

    print("=" * 80)
    print("PODCAST SHORTS - CONTENT PROCESSING PIPELINE")
    print("=" * 80)

    # Initialize database
    print("\n[1/5] Initializing database...")
    init_db()
    db = SessionLocal()

    try:
        # Show initial status
        status = print_pipeline_status(db)

        # Step 1: Download podcasts
        print("\n[2/5] Downloading podcasts from RSS feeds...")
        print("(Already downloaded episodes will be skipped)")
        downloader = PodcastDownloader()
        downloader.fetch_and_store_podcasts(db)

        # Update status
        status = print_pipeline_status(db)

        # Step 2: Transcribe episodes
        pending_transcriptions = status['downloaded'] - status['transcribed']
        if pending_transcriptions > 0:
            print(f"\n[3/5] Transcribing {pending_transcriptions} episodes...")
            print("⚠️  This will incur OpenAI API costs")
            print("(Already transcribed episodes will be skipped)")
            response = input("Continue with transcription? (y/n): ")
            if response.lower() != 'y':
                print("Skipping transcription. Run pipeline again to continue.")
                return

            transcription_service = TranscriptionService()
            transcription_service.transcribe_all_pending(db)
            status = print_pipeline_status(db)
        else:
            print(f"\n[3/5] All episodes already transcribed, skipping...")

        # Step 3: Segment into shorts
        pending_segments = status['transcribed'] - status['segmented']
        if pending_segments > 0:
            print(f"\n[4/5] Segmenting {pending_segments} episodes into shorts using GPT-4...")
            print("⚠️  This will incur OpenAI API costs")
            print("(Already segmented episodes will be skipped)")
            segmentation_service = SegmentationService()
            segmentation_service.segment_all_pending(db)
            status = print_pipeline_status(db)
        else:
            print(f"\n[4/5] All episodes already segmented, skipping...")

        # Step 4: Generate embeddings
        pending_embeddings = status['total_shorts'] - status['embedded']
        if pending_embeddings > 0:
            print(f"\n[5/5] Generating embeddings for {pending_embeddings} shorts...")
            print("⚠️  This will incur OpenAI API costs")
            print("(Shorts with embeddings will be skipped)")
            embedding_service = EmbeddingService()
            embedding_service.embed_all_shorts(db)
            status = print_pipeline_status(db)
        else:
            print(f"\n[5/5] All shorts already have embeddings, skipping...")

        # Final status
        print("\n" + "=" * 80)
        print("✅ PROCESSING COMPLETE!")
        print("=" * 80)
        print(f"Podcasts: {db.query(Podcast).count()}")
        print(f"Episodes: {db.query(Episode).count()}")
        print(f"Shorts: {db.query(AudioShort).count()}")
        print("\n📝 Next steps:")
        print("  1. Start backend: python -m uvicorn backend.main:app --reload")
        print("  2. Open: frontend/index.html in your browser")
        print("=" * 80)

    finally:
        db.close()

if __name__ == "__main__":
    run_pipeline()
