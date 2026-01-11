# API Documentation

Base URL: `http://localhost:8000`

## Data Models

### ShortResponse
```json
{
  "id": 1,
  "episode_title": "Episode Title",
  "podcast_title": "Podcast Name",
  "transcript_text": "The full transcript text for this short...",
  "topic_summary": "Brief description of the topic",
  "duration": 45.5,
  "audio_url": "/audio/shorts/short_1.mp3",
  "upvote_count": 12,
  "downvote_count": 3,
  "match_percent": 78
}
```

### VoteRequest
```json
{
  "user_id": 1,
  "short_id": 5,
  "vote_type": "upvote"  // or "downvote"
}
```

## User Endpoints

### Get Next Short
```http
GET /shorts/next/{user_id}
```

**Description**: Get the next recommended short for a user. Uses personalized recommendations if the user has 5+ upvotes, otherwise returns random shorts.

**Parameters**:
- `user_id` (path): Integer user ID

**Response**: `ShortResponse` object

**Example**:
```bash
curl http://localhost:8000/shorts/next/1
```

**Match Percentage**:
- 50% (default): Cold start or no user preference embedding
- 0-100%: Cosine similarity between user preferences and short content
  - Formula: `(cosine_similarity + 1) * 50`
  - cosine_similarity ranges from -1 to 1

---

### Get Specific Short
```http
GET /shorts/{short_id}
```

**Description**: Get a specific short by ID.

**Parameters**:
- `short_id` (path): Integer short ID

**Response**: `ShortResponse` object (without match_percent)

**Example**:
```bash
curl http://localhost:8000/shorts/5
```

---

### Record Vote
```http
POST /vote
```

**Description**: Record a user's vote for a short. Updates the user's preference embedding.

**Body**: `VoteRequest` object

**Example**:
```bash
curl -X POST http://localhost:8000/vote \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": 1,
    "short_id": 5,
    "vote_type": "upvote"
  }'
```

**Response**:
```json
{
  "message": "Vote recorded successfully"
}
```

---

### Get All Users
```http
GET /users
```

**Description**: Get all users in the system.

**Response**:
```json
[
  {"id": 1, "username": "Alex"},
  {"id": 2, "username": "Jordan"},
  {"id": 3, "username": "Taylor"}
]
```

**Example**:
```bash
curl http://localhost:8000/users
```

---

### Seed Example Users
```http
POST /users/seed
```

**Description**: Create 5 example users if they don't exist (Alex, Jordan, Taylor, Morgan, Casey).

**Response**:
```json
{
  "message": "Created 2 users",
  "created": ["Morgan", "Casey"],
  "total_users": 5
}
```

**Example**:
```bash
curl -X POST http://localhost:8000/users/seed
```

---

### Get User Themes
```http
GET /users/{user_id}/themes
```

**Description**: Get AI-generated interest themes based on a user's upvoted shorts. Uses GPT-4o-mini to analyze the topics of upvoted content and generate a summary.

**Parameters**:
- `user_id` (path): Integer user ID

**Response**:
```json
{
  "themes": "🧠 Neuroscience and brain health\n🏋️ Exercise and physical fitness\n😴 Sleep optimization\n🧘 Mindfulness and meditation"
}
```

**Example**:
```bash
curl http://localhost:8000/users/1/themes
```

**Notes**:
- Requires at least 1 upvote to generate themes
- Analyzes up to 20 most recent upvoted shorts
- Returns placeholder message if user has no upvotes

---

## Admin Endpoints

### Download Podcasts
```http
POST /admin/download-podcasts
```

**Description**: Download podcast episodes from the whitelist in `config.json`. Downloads 5 episodes per podcast.

**Example**:
```bash
curl -X POST http://localhost:8000/admin/download-podcasts
```

**Response**:
```json
{
  "message": "Podcast download started"
}
```

**Notes**:
- Downloads audio files to `data/podcasts/`
- Uses idempotent `download_status` tracking
- Respects existing downloads

---

### Transcribe Episodes
```http
POST /admin/transcribe
```

**Description**: Transcribe all pending episodes using OpenAI Whisper. Automatically splits large files (>25MB) into 10-minute chunks.

**Example**:
```bash
curl -X POST http://localhost:8000/admin/transcribe
```

**Response**:
```json
{
  "message": "Transcription started"
}
```

**Notes**:
- Saves transcripts to `data/transcripts/`
- Cost: ~$0.006 per minute of audio
- Can take significant time for multiple episodes

---

### Segment Episodes
```http
POST /admin/segment
```

**Description**: Segment all transcribed episodes into shorts using GPT-4o. Extracts audio clips using FFmpeg.

**Example**:
```bash
curl -X POST http://localhost:8000/admin/segment
```

**Response**:
```json
{
  "message": "Segmentation started"
}
```

**Notes**:
- Creates topic-based segments (30s-3min)
- Extracts audio clips to `data/audio_shorts/`
- Generates topic summaries for each short
- Cost: ~$0.01-0.02 per 1K tokens

---

### Generate Embeddings
```http
POST /admin/embed
```

**Description**: Generate embeddings for all shorts without embeddings using OpenAI text-embedding-3-small.

**Example**:
```bash
curl -X POST http://localhost:8000/admin/embed
```

**Response**:
```json
{
  "message": "Embedding generation started"
}
```

**Notes**:
- Required for personalized recommendations
- Cost: ~$0.00002 per 1K tokens
- Fast: processes ~2-3 shorts/second

---

### Get Statistics
```http
GET /stats
```

**Description**: Get system-wide statistics.

**Response**:
```json
{
  "podcasts": 2,
  "episodes": 10,
  "shorts": 45,
  "users": 5,
  "votes": 127
}
```

**Example**:
```bash
curl http://localhost:8000/stats
```

---

## Static Files

### Audio Shorts
```http
GET /audio/shorts/short_{id}.mp3
```

**Description**: Serve audio file for a short.

**Parameters**:
- `id`: Short ID

**Example**:
```html
<audio src="http://localhost:8000/audio/shorts/short_1.mp3" controls></audio>
```

**Notes**:
- Audio files are MP3 format
- Extracted from full episodes using FFmpeg
- Duration matches the `duration` field in ShortResponse

---

## Error Responses

### 404 Not Found
```json
{
  "detail": "No shorts available"
}
```

### 400 Bad Request
```json
{
  "detail": "Invalid vote type"
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error message"
}
```

---

## Processing Pipeline

The typical flow for setting up the system:

1. **Download Podcasts**: `POST /admin/download-podcasts`
2. **Transcribe**: `POST /admin/transcribe` (expensive, takes time)
3. **Segment**: `POST /admin/segment` (creates shorts with audio)
4. **Embed**: `POST /admin/embed` (enables recommendations)
5. **Ready**: Users can now get recommendations via `GET /shorts/next/{user_id}`

Or use the automated script:
```bash
python process_pipeline.py
```

---

## Recommendation Algorithm

### Cold Start (< 5 upvotes)
- Returns random shorts from database
- Excludes shorts user has already seen
- Match percentage: 50% (default)

### Personalized (5+ upvotes)
1. Calculate user preference embedding:
   - Get all upvoted shorts for user
   - Average their embedding vectors
   - Store in `User.preference_embedding_json`

2. Calculate similarity scores:
   - For each unseen short, compute cosine similarity
   - Formula: `dot(user_pref, short_emb) / (norm(user_pref) * norm(short_emb))`

3. Rank and select:
   - Sort by similarity (descending)
   - Return highest-scoring unseen short
   - Convert similarity to percentage: `(similarity + 1) * 50`

---

## CORS Configuration

The API has CORS enabled for all origins:
```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

**Production**: Restrict `allow_origins` to your frontend domain.

---

## Rate Limiting

Currently no rate limiting is implemented. Consider adding rate limiting for production use:
- Limit votes per user per minute
- Limit theme generation requests
- Limit admin endpoint access
