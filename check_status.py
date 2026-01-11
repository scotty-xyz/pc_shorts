#!/usr/bin/env python3
"""
Quick status check for the podcast shorts pipeline
"""
from backend.models.database import init_db, SessionLocal, Podcast, Episode, AudioShort

def check_status():
    """Check and display current pipeline status"""
    init_db()
    db = SessionLocal()

    try:
        print("\n" + "=" * 80)
        print("PODCAST SHORTS - PIPELINE STATUS")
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

        # Podcasts
        total_podcasts = db.query(Podcast).count()

        print(f"\n📁 CONTENT:")
        print(f"   Podcasts: {total_podcasts}")
        print(f"   Episodes: {total_episodes}")
        print(f"   Shorts: {total_shorts}")

        print(f"\n1️⃣  DOWNLOAD:")
        print(f"   ✓ Completed: {downloaded}/{total_episodes}")
        if download_failed > 0:
            print(f"   ✗ Failed: {download_failed}")
        if download_pending > 0:
            print(f"   ○ Pending: {download_pending}")

        print(f"\n2️⃣  TRANSCRIPTION:")
        print(f"   ✓ Completed: {transcribed}/{downloaded}")
        if transcribe_pending > 0:
            print(f"   ○ Pending: {transcribe_pending}")

        print(f"\n3️⃣  SEGMENTATION:")
        print(f"   ✓ Completed: {segmented}/{transcribed} episodes")
        if total_shorts > 0:
            print(f"   → Created: {total_shorts} shorts")
        if segment_pending > 0:
            print(f"   ○ Pending: {segment_pending} episodes")

        print(f"\n4️⃣  EMBEDDINGS:")
        print(f"   ✓ Completed: {shorts_with_embeddings}/{total_shorts}")
        if embedding_pending > 0:
            print(f"   ○ Pending: {embedding_pending}")

        # Overall completion
        print(f"\n📊 OVERALL PROGRESS:")
        if total_episodes == 0:
            print("   No episodes found. Run pipeline to download podcasts.")
        elif total_shorts == 0:
            print(f"   {transcribed}/{total_episodes} episodes transcribed")
            print("   No shorts created yet. Continue pipeline to segment episodes.")
        elif shorts_with_embeddings == 0:
            print(f"   {total_shorts} shorts created")
            print("   No embeddings yet. Continue pipeline to generate embeddings.")
        elif shorts_with_embeddings == total_shorts:
            print("   ✅ All processing complete!")
            print("\n📝 Ready to use:")
            print("      1. Start backend: python -m uvicorn backend.main:app --reload")
            print("      2. Open: frontend/index.html in browser")
        else:
            print(f"   {shorts_with_embeddings}/{total_shorts} shorts have embeddings")
            print("   Continue pipeline to complete embeddings.")

        print("\n" + "=" * 80 + "\n")

    finally:
        db.close()

if __name__ == "__main__":
    check_status()
