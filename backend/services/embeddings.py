from openai import OpenAI
import json
import os
import numpy as np
from sqlalchemy.orm import Session
from backend.models.database import AudioShort
from tqdm import tqdm

class EmbeddingService:
    def __init__(self, config_path: str = "config.json"):
        with open(config_path, 'r') as f:
            self.config = json.load(f)

        # Get API key from environment variable
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY environment variable not set")

        self.client = OpenAI(api_key=api_key)
        self.model = self.config["embedding_model"]

    def generate_embedding(self, text: str) -> list:
        """Generate embedding for a text string"""
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text
            )
            return response.data[0].embedding
        except Exception as e:
            print(f"Error generating embedding: {e}")
            return None

    def embed_short(self, short: AudioShort, db: Session):
        """Generate and store embedding for an audio short"""
        if short.get_embedding():
            print(f"Short {short.id} already has embedding")
            return

        # Combine transcript and topic summary for richer embedding
        text_to_embed = f"{short.topic_summary}\n\n{short.transcript_text}"

        embedding = self.generate_embedding(text_to_embed)
        if embedding:
            short.set_embedding(embedding)
            db.commit()
            print(f"Generated embedding for short {short.id}")

    def embed_all_shorts(self, db: Session):
        """Generate embeddings for all shorts that don't have them"""
        shorts = db.query(AudioShort).all()
        pending_shorts = [s for s in shorts if not s.get_embedding()]

        print(f"Found {len(pending_shorts)} shorts without embeddings")

        for short in tqdm(pending_shorts, desc="Generating embeddings", unit="short"):
            self.embed_short(short, db)

    def cosine_similarity(self, vec1: list, vec2: list) -> float:
        """Calculate cosine similarity between two vectors"""
        vec1 = np.array(vec1)
        vec2 = np.array(vec2)
        return np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))
