# Quick Start Guide

## 🔐 Security First!

**IMPORTANT**: The codebase now uses environment variables for API keys. Never commit API keys to git or share them publicly.

## 🚀 Setup (5 minutes)

### 1. Set Your OpenAI API Key

```bash
export OPENAI_API_KEY="sk-proj-your-actual-key-here"
```

**Get your API key**: https://platform.openai.com/api-keys

**Make it permanent** (add to `~/.zshrc` or `~/.bashrc`):
```bash
echo 'export OPENAI_API_KEY="sk-proj-your-key"' >> ~/.zshrc
source ~/.zshrc
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

Or use the automated setup script:
```bash
./setup_env.sh
```

### 3. Choose Your Podcasts

**Option A - Start Small** (Recommended for testing):
Use the default `config.json` with 2 podcasts

**Option B - Full Experience**:
```bash
cp config_50_podcasts.json config.json
```
⚠️ Warning: 50 podcasts will cost $125-250 in OpenAI API fees!

### 4. Process Content

```bash
python process_pipeline.py
```

This will:
- Download podcast episodes from RSS feeds (5 episodes per podcast)
- Transcribe audio using OpenAI Whisper (~$0.36 per hour of audio)
- Segment into topic-based shorts using GPT-4
- Generate embeddings for recommendations

### 5. Start the Backend

```bash
python -m backend.main
```

Server runs at: http://localhost:8000

### 6. Open the Frontend

Open `frontend/index.html` in your browser, or:

```bash
python -m http.server 8080 --directory frontend
```

Then navigate to: http://localhost:8080

## 🎮 Using the App

### Interface Layout

**Left Sidebar - Playlist History**:
- View your listening history (newest at top)
- Click to replay any previous short
- See your vote choices (👍/👎)

**Center - Main Player**:
- Audio player with autoplay
- Topic summary and podcast info
- Vote counts and match percentage
- Control buttons: 👍 Upvote | 🔁 Replay | 👎 Downvote

**Right Sidebar - Your Interests**:
- AI-generated themes based on your upvotes
- Updates automatically as you vote

### Controls

**Mouse/Touch**:
- Click 👍 to upvote and load next
- Click 👎 to downvote and load next
- Click 🔁 to replay current audio
- Click playlist items to revisit

**Keyboard Shortcuts**:
- **← (Left Arrow)**: Upvote the current short
- **→ (Right Arrow)**: Downvote the current short
- **R**: Replay audio

### User Switching

Use the dropdown in the header to switch between users (Alex, Jordan, Taylor, Morgan, Casey). Each user has their own preferences, history, and AI-generated interest themes.

### How It Works

The system starts with random shorts. After 5 upvotes, it builds your preference profile and shows a match percentage (0-100%) for each short based on how well it aligns with your interests!

## 📊 Check Stats

```bash
curl http://localhost:8000/stats
```

## 🔧 Troubleshooting

### "OPENAI_API_KEY environment variable not set"
```bash
# Check if it's set
echo $OPENAI_API_KEY

# If empty, set it
export OPENAI_API_KEY="your-key-here"
```

### "No shorts available"
You need to process content first:
```bash
python process_pipeline.py
```

### CORS errors in frontend
Make sure the backend is running on port 8000:
```bash
python -m backend.main
```

## 💰 Cost Estimates

Per podcast episode (1 hour average):
- Transcription (Whisper): ~$0.36
- Segmentation (GPT-4): ~$0.10-0.20
- Embeddings: ~$0.001
- **Total: ~$0.50-$0.60 per hour**

For the default config (2 podcasts × 5 episodes × 1 hour):
- **~$5-6 total**

For 50 podcasts config (50 × 5 × 1 hour):
- **~$125-150 total**

## 📚 Next Steps

- See `README.md` for full documentation
- See `PODCAST_LIST.md` for all 50 curated podcasts
- Customize `config.json` to add/remove podcasts

## 🔒 Security Reminder

✅ **DO**:
- Use environment variables for API keys
- Keep `.env` files in `.gitignore`
- Revoke compromised keys immediately

❌ **DON'T**:
- Commit API keys to git
- Share API keys in chat/screenshots
- Store keys in config files that get committed

## 🆘 Need Help?

Check the issues at: https://github.com/anthropics/claude-code/issues
