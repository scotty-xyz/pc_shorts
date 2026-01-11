import numpy as np
from sqlalchemy.orm import Session
from sqlalchemy import and_, not_
from backend.models.database import User, AudioShort, Vote
from backend.services.embeddings import EmbeddingService
import random

class RecommendationService:
    def __init__(self, config_path: str = "config.json"):
        self.embedding_service = EmbeddingService(config_path)

    def get_next_short(self, user_id: int, db: Session) -> AudioShort:
        """Get the next recommended short for a user"""
        user = db.query(User).filter(User.id == user_id).first()

        if not user:
            # Create user if doesn't exist
            user = User(id=user_id, username=f"user_{user_id}")
            db.add(user)
            db.commit()
            db.refresh(user)

        # Get shorts the user hasn't voted on
        voted_short_ids = [v.short_id for v in user.votes]

        available_shorts = db.query(AudioShort).filter(
            and_(
                AudioShort.embedding.isnot(None),
                not_(AudioShort.id.in_(voted_short_ids)) if voted_short_ids else True
            )
        ).all()

        if not available_shorts:
            return None

        # Cold start: return random shorts until we have enough votes
        user_upvotes = db.query(Vote).filter(
            and_(Vote.user_id == user_id, Vote.vote_type == "upvote")
        ).count()

        if user_upvotes < 5:
            # Random selection during cold start
            return random.choice(available_shorts)

        # Personalized recommendation based on user preferences
        user_pref_embedding = user.get_preference_embedding()

        if not user_pref_embedding:
            # Update user preferences
            self.update_user_preferences(user, db)
            user_pref_embedding = user.get_preference_embedding()

        if not user_pref_embedding:
            # Fallback to random if still no preferences
            return random.choice(available_shorts)

        # Calculate similarity scores for all available shorts
        scored_shorts = []
        for short in available_shorts:
            short_embedding = short.get_embedding()
            if short_embedding:
                similarity = self.embedding_service.cosine_similarity(
                    user_pref_embedding,
                    short_embedding
                )
                scored_shorts.append((short, similarity))

        if not scored_shorts:
            return random.choice(available_shorts)

        # Sort by similarity and add some randomness
        scored_shorts.sort(key=lambda x: x[1], reverse=True)

        # Take top 10 and randomly select one (exploration vs exploitation)
        top_candidates = scored_shorts[:min(10, len(scored_shorts))]
        selected = random.choice(top_candidates)

        return selected[0]

    def record_vote(self, user_id: int, short_id: int, vote_type: str, db: Session):
        """Record a user's vote (upvote or downvote) for a short"""
        # Check if vote already exists
        existing_vote = db.query(Vote).filter(
            and_(Vote.user_id == user_id, Vote.short_id == short_id)
        ).first()

        if existing_vote:
            existing_vote.vote_type = vote_type
        else:
            vote = Vote(
                user_id=user_id,
                short_id=short_id,
                vote_type=vote_type
            )
            db.add(vote)

        db.commit()

        # Update user preferences after every few votes
        user = db.query(User).filter(User.id == user_id).first()
        vote_count = len(user.votes)

        if vote_count % 3 == 0:  # Update every 3 votes
            self.update_user_preferences(user, db)

    def update_user_preferences(self, user: User, db: Session):
        """Update user's preference embedding based on their upvoted shorts"""
        upvoted_shorts = db.query(AudioShort).join(Vote).filter(
            and_(Vote.user_id == user.id, Vote.vote_type == "upvote")
        ).all()

        if not upvoted_shorts:
            return

        # Collect embeddings from upvoted shorts
        embeddings = []
        for short in upvoted_shorts:
            emb = short.get_embedding()
            if emb:
                embeddings.append(emb)

        if not embeddings:
            return

        # Calculate average embedding as user preference
        avg_embedding = np.mean(embeddings, axis=0).tolist()
        user.set_preference_embedding(avg_embedding)
        db.commit()

        print(f"Updated preferences for user {user.id} based on {len(embeddings)} upvoted shorts")
