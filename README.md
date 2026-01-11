# Podcast Shorts

An AI-powered platform that creates TikTok-style "shorts" from podcasts, with personalized recommendations based on user preferences.

## Features

- 🎙️ **Automatic Podcast Ingestion**: Downloads podcasts from RSS feeds
- 🗣️ **AI Transcription**: Uses OpenAI Whisper for accurate transcriptions with automatic file chunking for large episodes
- ✂️ **Smart Segmentation**: GPT-4o analyzes transcripts and creates topic-based shorts (30s-3min) with audio extraction
- 🧠 **Personalized Recommendations**: Uses embeddings to match shorts to user preferences with real-time match percentage
- 👍 **Interactive Voting**: Thumbs up/down buttons to refine recommendations
- 🎯 **AI Interest Themes**: GPT-4o-mini generates personalized interest summaries based on upvoted content
- 📱 **Modern Web Interface**: TikTok-style UI with playlist history, audio playback, and themes sidebar
- 👤 **Multi-User Support**: Simple user switching with persistent preferences and history
- 🔁 **Replay Controls**: Restart audio clips on demand

## Architecture

### Backend (Python/FastAPI)
- **Database**: SQLite with SQLAlchemy ORM
- **Tables**: Podcast, Episode, AudioShort, User, Vote
- **AI Services**:
  - OpenAI Whisper for transcription (with automatic chunking for large files)
  - GPT-4o for intelligent topic segmentation
  - GPT-4o-mini for interest theme generation
  - OpenAI text-embedding-3-small for content matching
- **Audio Processing**: FFmpeg for audio extraction and splitting
- **Recommendation Engine**: Cosine similarity matching with cold start handling and match percentage

### Frontend
- **Layout**: Three-column design (playlist | main content | themes)
- **Playlist History**: Chronological listening history with vote indicators
- **Audio Player**: HTML5 audio with autoplay and replay controls
- **User Management**: Dropdown user selector with per-user history persistence
- **Themes Sidebar**: AI-generated interest summaries
- **Match Display**: Real-time match percentage for each short
- **Vote Counts**: Live upvote/downvote counters
- **Keyboard shortcuts**: ← for upvote, → for downvote, R for replay

## Setup

### Prerequisites
- Python 3.8+
- OpenAI API key
- FFmpeg (for audio processing)

### Installation

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Set your OpenAI API key as an environment variable**:

**IMPORTANT**: Never commit API keys to git or share them publicly!

```bash
export OPENAI_API_KEY="your-actual-api-key-here"
```

To make it permanent, add this line to your `~/.bashrc`, `~/.zshrc`, or `~/.bash_profile`:
```bash
echo 'export OPENAI_API_KEY="your-actual-api-key-here"' >> ~/.zshrc
source ~/.zshrc
```

3. **Choose your podcast configuration**:

Option A - Use the curated list of 50 popular podcasts:
```bash
cp config_50_podcasts.json config.json
```

Option B - Start with the minimal default:
The default `config.json` already has 2 podcasts configured.

4. **Add/remove podcast RSS feeds** (optional):
Edit `config.json` and add/remove podcast RSS URLs in the `podcast_whitelist` array. See `PODCAST_LIST.md` for the full list of 50 curated podcasts across different categories.

### Running the Application

#### Step 1: Start the Backend

```bash
python -m backend.main
```

Or using uvicorn with auto-reload:
```bash
python -m uvicorn backend.main:app --reload
```

The API will be available at `http://localhost:8000`

#### Step 2: Process Content (First Time Setup)

**Option A - Use the automated pipeline** (Recommended):
```bash
python process_pipeline.py
```

This will run all steps automatically: download → transcribe → segment → embed

**Option B - Manual step-by-step via API**:

In a separate terminal:

```bash
# Download podcasts
curl -X POST http://localhost:8000/admin/download-podcasts

# Transcribe episodes (this will take a while and cost money via OpenAI API)
curl -X POST http://localhost:8000/admin/transcribe

# Segment into shorts (creates audio clips with FFmpeg)
curl -X POST http://localhost:8000/admin/segment

# Generate embeddings for recommendations
curl -X POST http://localhost:8000/admin/embed
```

**Note**: Transcription can be expensive depending on podcast length. Start with the default whitelist which has only 2 podcasts limited to 5 episodes each.

#### Step 3: Open the Frontend

Open `frontend/index.html` directly in your web browser. The frontend will connect to `http://localhost:8000` for the API.

**Alternative**: Serve it with Python:
```bash
python -m http.server 8080 --directory frontend
```

Then navigate to `http://localhost:8080`

#### Step 4: Create Users

On first load, the frontend will automatically create 5 example users:
- Alex
- Jordan
- Taylor
- Morgan
- Casey

Switch between users using the dropdown in the header to experience personalized recommendations.

## Usage

### Web Interface

The interface is divided into three sections:

**Left Sidebar - Playlist History**:
- Shows all previously listened shorts (newest at top)
- Click any item to replay it
- Vote icons (👍/👎) show your previous choices

**Center - Main Content**:
- Audio player with autoplay
- Podcast and episode information
- Topic summary
- Vote counts (total upvotes/downvotes)
- Match percentage (how well this short matches your preferences)
- Control buttons:
  - 👍 **Thumbs Up**: Upvote and load next short
  - 🔁 **Replay**: Restart current audio
  - 👎 **Thumbs Down**: Downvote and load next short

**Right Sidebar - Your Interests**:
- AI-generated summary of your interests based on upvoted content
- Updates automatically after each upvote
- Requires at least one upvote to generate

**Keyboard Shortcuts**:
- **← (Left Arrow)**: Upvote current short
- **→ (Right Arrow)**: Downvote current short
- **R**: Replay current audio

**User Switching**:
- Use the dropdown in the header to switch between users
- Each user has their own:
  - Preference profile and embeddings
  - Listening history
  - Vote history
  - AI-generated interest themes

**How Recommendations Work**:
The system starts with random shorts (cold start). After 5 upvotes, it builds a preference embedding by averaging your upvoted shorts, then uses cosine similarity to recommend content that matches your interests. The match percentage shows how well each short aligns with your profile.

### API Endpoints

#### User Endpoints
- `GET /shorts/next/{user_id}` - Get next recommended short with match percentage
- `POST /vote` - Record a vote (upvote/downvote)
- `GET /shorts/{short_id}` - Get specific short by ID
- `GET /users` - Get all users
- `POST /users/seed` - Create example users (Alex, Jordan, Taylor, Morgan, Casey)
- `GET /users/{user_id}/themes` - Get AI-generated interest themes for a user

#### Admin Endpoints
- `POST /admin/download-podcasts` - Download podcasts from whitelist
- `POST /admin/transcribe` - Transcribe all pending episodes (with auto-chunking)
- `POST /admin/segment` - Segment transcribed episodes and extract audio clips
- `POST /admin/embed` - Generate embeddings for all shorts
- `GET /stats` - Get system statistics (podcasts, episodes, shorts, users, votes)

#### Static Files
- `/audio/shorts/short_{id}.mp3` - Served audio clips for playback

## Configuration

Edit `config.json`:

```json
{
  "podcast_whitelist": ["RSS_URL_1", "RSS_URL_2"],
  "short_min_duration": 30,
  "short_max_duration": 180,
  "embedding_model": "text-embedding-3-small",
  "transcription_model": "whisper-1",
  "segmentation_model": "gpt-4o"
}
```

**Note**: The OpenAI API key is now set via environment variable (`OPENAI_API_KEY`), not in the config file. See Installation instructions above.

## Project Structure

```
podcast_shorts/
├── backend/
│   ├── models/
│   │   └── database.py             # SQLAlchemy models (Podcast, Episode, AudioShort, User, Vote)
│   ├── services/
│   │   ├── podcast_downloader.py   # RSS feed handling
│   │   ├── transcription.py        # Whisper transcription with chunking
│   │   ├── segmentation.py         # GPT-4o segmentation with FFmpeg extraction
│   │   ├── embeddings.py           # OpenAI embeddings and similarity
│   │   └── recommendation.py       # User matching and cold start
│   └── main.py                     # FastAPI app with all endpoints
├── frontend/
│   └── index.html                  # Complete UI (playlist, player, themes)
├── data/
│   ├── podcasts/                   # Downloaded audio files
│   ├── audio_shorts/               # Extracted short clips (MP3)
│   ├── transcripts/                # Saved transcriptions
│   └── podcast_shorts.db           # SQLite database
├── config.json                     # Main configuration (2 podcasts)
├── config_50_podcasts.json         # 50 popular podcasts
├── config_200_podcasts.json        # 200+ top podcasts
├── process_pipeline.py             # Automated content processing
├── requirements.txt                # Python dependencies
├── README.md                       # Full documentation
├── QUICKSTART.md                   # Quick start guide
├── PODCAST_LIST.md                 # 50 podcast list
└── TOP_200_PODCASTS.md             # 200 podcast list
```

## How It Works

### Content Pipeline

1. **Ingestion**: Downloads podcast episodes from RSS feeds (5 episodes per podcast)
2. **Transcription**: Uses OpenAI Whisper to transcribe audio
   - Automatically splits large files (>25MB) into 10-minute chunks
   - Processes chunks in parallel for efficiency
   - Saves transcripts to `data/transcripts/`
3. **Segmentation**: GPT-4o analyzes transcript and identifies topic boundaries
   - Creates 30s-3min segments based on natural topic changes
   - Generates topic summaries for each segment
   - Extracts audio clips using FFmpeg
   - Saves clips to `data/audio_shorts/`
4. **Embedding**: Each short gets an embedding vector representing its content
   - Uses OpenAI text-embedding-3-small
   - Stored in database for fast retrieval

### Recommendation System

5. **Cold Start** (< 5 upvotes):
   - Serves random shorts to build initial profile
   - No match percentage shown (defaults to 50%)

6. **Personalized** (5+ upvotes):
   - Calculates user preference embedding (weighted average of upvoted shorts)
   - Matches user preferences to shorts using cosine similarity
   - Displays match percentage (0-100%)
   - Excludes already-seen shorts

7. **Learning**:
   - Each vote updates the user's preference profile
   - More upvotes = more accurate recommendations
   - GPT-4o-mini generates theme summaries from upvoted content

### Multi-User Features

8. **User Management**:
   - Each user has independent preference embeddings
   - Vote history tracked per user
   - Listening history saved to browser localStorage
   - Theme generation based on individual upvotes

## Future Enhancements

- [x] Audio extraction for shorts (✅ Implemented with FFmpeg)
- [x] Audio playback in frontend (✅ HTML5 audio player)
- [x] Multi-user support (✅ User dropdown with persistent profiles)
- [x] Listening history (✅ Playlist sidebar)
- [x] Match percentage display (✅ Cosine similarity-based)
- [x] AI interest themes (✅ GPT-4o-mini summaries)
- [ ] User authentication (currently simple dropdown)
- [ ] Mobile apps (iOS/Android)
- [ ] Vector database for faster similarity search (Pinecone, Weaviate)
- [ ] Cloud storage for audio files (S3)
- [ ] Social features (sharing, comments)
- [ ] Analytics dashboard
- [ ] Advanced filtering (by podcast, duration, topic)
- [ ] Export/import user preferences
- [ ] Playlist creation and sharing

## Cost Considerations

OpenAI API costs:
- **Whisper**: ~$0.006 per minute of audio
- **GPT-4o**: ~$0.01-0.02 per 1K tokens (for segmentation)
- **GPT-4o-mini**: ~$0.0002 per 1K tokens (for themes)
- **Embeddings** (text-embedding-3-small): ~$0.00002 per 1K tokens

**Per 1-hour podcast episode**:
- Transcription: ~$0.36
- Segmentation: ~$0.10-0.20
- Embeddings: ~$0.001
- **Total: ~$0.50-$0.60 per episode**

**For default config** (2 podcasts × 5 episodes):
- **~$5-6 total**

**For 50 podcasts config** (50 × 5 episodes):
- **~$125-150 total**

**Theme generation**: ~$0.001 per request (triggered on upvotes)

## Documentation

- **README.md** (this file) - Complete feature overview and setup guide
- **QUICKSTART.md** - Get started in 5 minutes
- **API.md** - Full API endpoint documentation with examples
- **OPERATIONS.md** - Troubleshooting, maintenance, and operations guide
- **CHANGELOG.md** - Version history and feature changelog
- **PODCAST_LIST.md** - Curated list of 50 popular podcasts
- **TOP_200_PODCASTS.md** - Extended list of 200+ top podcasts

## Troubleshooting

For detailed troubleshooting steps, see **OPERATIONS.md**.

**Quick fixes**:

**No shorts appearing**: Make sure you've run all admin endpoints in order (download → transcribe → segment → embed) or run `python process_pipeline.py`

**CORS errors**: Make sure the backend is running on port 8000

**OpenAI API errors**: Check your `OPENAI_API_KEY` environment variable is set and you have API credits

**Audio not playing**: Verify FFmpeg is installed (`ffmpeg -version`) and re-run segmentation

**Themes not loading**: Make sure you've upvoted at least one short first

See **OPERATIONS.md** for complete troubleshooting guide.

## License

MIT
