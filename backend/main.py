from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.models.database import init_db, get_db, AudioShort
from backend.services.podcast_downloader import PodcastDownloader
from backend.services.transcription import TranscriptionService
from backend.services.segmentation import SegmentationService
from backend.services.embeddings import EmbeddingService
from backend.services.recommendation import RecommendationService

app = FastAPI(title="Podcast Shorts API")

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for audio
app.mount("/audio/shorts", StaticFiles(directory="data/audio_shorts"), name="audio_shorts")

# Initialize database on startup
@app.on_event("startup")
def startup_event():
    init_db()

# Pydantic models for requests
class VoteRequest(BaseModel):
    user_id: int
    short_id: int
    vote_type: str  # "upvote" or "downvote"

class ShortResponse(BaseModel):
    id: int
    episode_title: str
    podcast_title: str
    transcript_text: str
    topic_summary: str
    duration: float
    audio_url: str
    upvote_count: int
    downvote_count: int
    match_percent: int

    class Config:
        from_attributes = True

# API Endpoints
@app.get("/")
def read_root():
    return {"message": "Podcast Shorts API is running"}

@app.get("/shorts/next/{user_id}", response_model=ShortResponse)
def get_next_short(user_id: int, db: Session = Depends(get_db)):
    """Get the next recommended short for a user"""
    from backend.models.database import Vote, User
    from backend.services.embeddings import EmbeddingService

    rec_service = RecommendationService()
    short = rec_service.get_next_short(user_id, db)

    if not short:
        raise HTTPException(status_code=404, detail="No shorts available")

    # Count votes
    upvote_count = db.query(Vote).filter(Vote.short_id == short.id, Vote.vote_type == "upvote").count()
    downvote_count = db.query(Vote).filter(Vote.short_id == short.id, Vote.vote_type == "downvote").count()

    # Calculate match percentage
    match_percent = 50  # Default
    user = db.query(User).filter(User.id == user_id).first()
    if user and user.get_preference_embedding() and short.get_embedding():
        embedding_service = EmbeddingService()
        similarity = embedding_service.cosine_similarity(
            user.get_preference_embedding(),
            short.get_embedding()
        )
        # Convert similarity (-1 to 1) to percentage (0 to 100)
        match_percent = int((similarity + 1) * 50)

    return ShortResponse(
        id=short.id,
        episode_title=short.episode.title,
        podcast_title=short.episode.podcast.title,
        transcript_text=short.transcript_text,
        topic_summary=short.topic_summary or "",
        duration=short.duration,
        audio_url=f"/audio/shorts/short_{short.id}.mp3",
        upvote_count=upvote_count,
        downvote_count=downvote_count,
        match_percent=match_percent
    )

@app.post("/vote")
def record_vote(vote: VoteRequest, db: Session = Depends(get_db)):
    """Record a user's vote for a short"""
    if vote.vote_type not in ["upvote", "downvote"]:
        raise HTTPException(status_code=400, detail="Invalid vote type")

    rec_service = RecommendationService()
    rec_service.record_vote(vote.user_id, vote.short_id, vote.vote_type, db)

    return {"message": "Vote recorded successfully"}

@app.get("/shorts/{short_id}")
def get_short(short_id: int, db: Session = Depends(get_db)):
    """Get a specific short by ID"""
    from backend.models.database import Vote

    short = db.query(AudioShort).filter(AudioShort.id == short_id).first()

    if not short:
        raise HTTPException(status_code=404, detail="Short not found")

    # Count votes
    upvote_count = db.query(Vote).filter(Vote.short_id == short.id, Vote.vote_type == "upvote").count()
    downvote_count = db.query(Vote).filter(Vote.short_id == short.id, Vote.vote_type == "downvote").count()

    return ShortResponse(
        id=short.id,
        episode_title=short.episode.title,
        podcast_title=short.episode.podcast.title,
        transcript_text=short.transcript_text,
        topic_summary=short.topic_summary or "",
        duration=short.duration,
        audio_url=f"/audio/shorts/short_{short.id}.mp3",
        upvote_count=upvote_count,
        downvote_count=downvote_count
    )

# Admin endpoints for content processing
@app.post("/admin/download-podcasts")
def download_podcasts(db: Session = Depends(get_db)):
    """Download podcasts from whitelist"""
    downloader = PodcastDownloader()
    downloader.fetch_and_store_podcasts(db)
    return {"message": "Podcast download started"}

@app.post("/admin/transcribe")
def transcribe_episodes(db: Session = Depends(get_db)):
    """Transcribe all pending episodes"""
    transcription_service = TranscriptionService()
    transcription_service.transcribe_all_pending(db)
    return {"message": "Transcription started"}

@app.post("/admin/segment")
def segment_episodes(db: Session = Depends(get_db)):
    """Segment all transcribed episodes"""
    segmentation_service = SegmentationService()
    segmentation_service.segment_all_pending(db)
    return {"message": "Segmentation started"}

@app.post("/admin/embed")
def generate_embeddings(db: Session = Depends(get_db)):
    """Generate embeddings for all shorts"""
    embedding_service = EmbeddingService()
    embedding_service.embed_all_shorts(db)
    return {"message": "Embedding generation started"}

@app.get("/stats")
def get_stats(db: Session = Depends(get_db)):
    """Get system statistics"""
    from backend.models.database import Podcast, Episode, AudioShort, User, Vote

    return {
        "podcasts": db.query(Podcast).count(),
        "episodes": db.query(Episode).count(),
        "shorts": db.query(AudioShort).count(),
        "users": db.query(User).count(),
        "votes": db.query(Vote).count(),
    }

@app.get("/users")
def get_users(db: Session = Depends(get_db)):
    """Get all users"""
    from backend.models.database import User

    users = db.query(User).all()
    return [{"id": user.id, "username": user.username} for user in users]

@app.post("/users/seed")
def seed_users(db: Session = Depends(get_db)):
    """Create example users if they don't exist"""
    from backend.models.database import User

    example_users = [
        "Alex",
        "Jordan",
        "Taylor",
        "Morgan",
        "Casey"
    ]

    created = []
    for username in example_users:
        existing = db.query(User).filter(User.username == username).first()
        if not existing:
            user = User(username=username)
            db.add(user)
            created.append(username)

    db.commit()

    return {
        "message": f"Created {len(created)} users",
        "created": created,
        "total_users": db.query(User).count()
    }

@app.get("/users/{user_id}/themes")
def get_user_themes(user_id: int, db: Session = Depends(get_db)):
    """Get AI-generated themes summary for a user based on their upvoted shorts"""
    from backend.models.database import User, Vote
    from openai import OpenAI
    import os

    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Get user's upvoted shorts
    upvoted_votes = db.query(Vote).filter(
        Vote.user_id == user_id,
        Vote.vote_type == "upvote"
    ).all()

    if len(upvoted_votes) == 0:
        return {"themes": "No preferences yet. Start voting to build your profile!"}

    # Get the topics from upvoted shorts
    topics = []
    for vote in upvoted_votes[:20]:  # Limit to 20 most recent
        if vote.short and vote.short.topic_summary:
            topics.append(vote.short.topic_summary)

    if not topics:
        return {"themes": "Building your profile..."}

    # Use GPT to summarize themes
    try:
        client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        prompt = f"""Based on these podcast topics that a user has upvoted, summarize their interests in 3-5 bullet points. Be concise and specific:

{chr(10).join('- ' + topic for topic in topics)}

Format as bullet points starting with emoji."""

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are an AI that analyzes user preferences and creates concise, insightful summaries."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=200
        )

        themes = response.choices[0].message.content

        return {"themes": themes}

    except Exception as e:
        print(f"Error generating themes: {e}")
        return {"themes": "Building your profile based on your votes..."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
