from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import json

Base = declarative_base()

class Podcast(Base):
    __tablename__ = "podcasts"

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    rss_url = Column(String, unique=True, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    episodes = relationship("Episode", back_populates="podcast")

class Episode(Base):
    __tablename__ = "episodes"

    id = Column(Integer, primary_key=True)
    podcast_id = Column(Integer, ForeignKey("podcasts.id"))
    title = Column(String, nullable=False)
    guid = Column(String, unique=True)  # RSS feed GUID for deduplication
    audio_url = Column(String)
    local_audio_path = Column(String)
    description = Column(Text)
    published_date = Column(DateTime)
    duration = Column(Integer)  # seconds

    # Download tracking
    download_status = Column(String, default="pending")  # pending, in_progress, completed, failed
    download_error = Column(Text)  # Error message if download failed
    file_size = Column(Integer)  # Size in bytes for integrity checking
    downloaded_at = Column(DateTime)  # When download completed

    # Processing tracking
    transcribed = Column(Boolean, default=False)
    transcript = Column(Text)
    segmented = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    podcast = relationship("Podcast", back_populates="episodes")
    shorts = relationship("AudioShort", back_populates="episode")

class AudioShort(Base):
    __tablename__ = "audio_shorts"

    id = Column(Integer, primary_key=True)
    episode_id = Column(Integer, ForeignKey("episodes.id"))
    start_time = Column(Float, nullable=False)  # seconds
    end_time = Column(Float, nullable=False)  # seconds
    duration = Column(Float, nullable=False)  # seconds
    transcript_text = Column(Text, nullable=False)
    topic_summary = Column(Text)  # GPT-4 generated summary
    local_audio_path = Column(String)
    embedding = Column(Text)  # JSON serialized embedding vector
    created_at = Column(DateTime, default=datetime.utcnow)

    episode = relationship("Episode", back_populates="shorts")
    votes = relationship("Vote", back_populates="short")

    def set_embedding(self, embedding_vector):
        """Store embedding as JSON"""
        self.embedding = json.dumps(embedding_vector)

    def get_embedding(self):
        """Retrieve embedding as list"""
        return json.loads(self.embedding) if self.embedding else None

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String, unique=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    preference_embedding = Column(Text)  # Aggregated preference vector

    votes = relationship("Vote", back_populates="user")

    def set_preference_embedding(self, embedding_vector):
        """Store preference embedding as JSON"""
        self.preference_embedding = json.dumps(embedding_vector)

    def get_preference_embedding(self):
        """Retrieve preference embedding as list"""
        return json.loads(self.preference_embedding) if self.preference_embedding else None

class Vote(Base):
    __tablename__ = "votes"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    short_id = Column(Integer, ForeignKey("audio_shorts.id"))
    vote_type = Column(String, nullable=False)  # 'upvote' or 'downvote'
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="votes")
    short = relationship("AudioShort", back_populates="votes")

# Database setup
DATABASE_URL = "sqlite:///./podcast_shorts.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """Initialize database tables"""
    Base.metadata.create_all(bind=engine)

def get_db():
    """Dependency for FastAPI"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
