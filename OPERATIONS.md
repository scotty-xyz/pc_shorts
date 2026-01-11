# Operations & Troubleshooting Guide

This guide covers common operational tasks, troubleshooting, and maintenance for the Podcast Shorts application.

## Table of Contents
- [Checking System Status](#checking-system-status)
- [Common Issues](#common-issues)
- [Database Operations](#database-operations)
- [Content Management](#content-management)
- [Performance Optimization](#performance-optimization)
- [Monitoring](#monitoring)
- [Backup & Recovery](#backup--recovery)

---

## Checking System Status

### Backend Server Status
```bash
# Check if backend is running
curl http://localhost:8000/

# Expected response:
# {"message":"Podcast Shorts API is running"}
```

### System Statistics
```bash
curl http://localhost:8000/stats

# Shows counts of podcasts, episodes, shorts, users, votes
```

### Check Processing Status
```python
# Run this to check what needs processing
python -c "
from backend.models.database import init_db, SessionLocal, Podcast, Episode, AudioShort

init_db()
db = SessionLocal()

podcasts = db.query(Podcast).count()
episodes = db.query(Episode).count()
episodes_transcribed = db.query(Episode).filter(Episode.transcribed == True).count()
episodes_segmented = db.query(Episode).filter(Episode.segmented == True).count()
shorts = db.query(AudioShort).count()
shorts_with_embeddings = db.query(AudioShort).filter(AudioShort.embedding_json != None).count()

print(f'Podcasts: {podcasts}')
print(f'Episodes: {episodes}')
print(f'Episodes transcribed: {episodes_transcribed}/{episodes}')
print(f'Episodes segmented: {episodes_segmented}/{episodes}')
print(f'Shorts: {shorts}')
print(f'Shorts with embeddings: {shorts_with_embeddings}/{shorts}')
db.close()
"
```

---

## Common Issues

### Issue: "No shorts available"

**Symptoms**: Frontend shows "No shorts available" error

**Causes**:
1. No content has been processed yet
2. Processing pipeline incomplete
3. All shorts have been seen by the user

**Solutions**:
```bash
# Check if you have any shorts
curl http://localhost:8000/stats

# If shorts count is 0, run the pipeline
python process_pipeline.py

# Or run steps manually:
curl -X POST http://localhost:8000/admin/download-podcasts
curl -X POST http://localhost:8000/admin/transcribe
curl -X POST http://localhost:8000/admin/segment
curl -X POST http://localhost:8000/admin/embed
```

---

### Issue: "OPENAI_API_KEY environment variable not set"

**Symptoms**: Backend crashes on startup or during processing

**Solution**:
```bash
# Set the environment variable
export OPENAI_API_KEY="sk-proj-your-key-here"

# Verify it's set
echo $OPENAI_API_KEY

# Make it permanent (add to ~/.zshrc or ~/.bashrc)
echo 'export OPENAI_API_KEY="sk-proj-your-key"' >> ~/.zshrc
source ~/.zshrc
```

---

### Issue: CORS errors in frontend

**Symptoms**: Browser console shows CORS errors, API calls fail

**Causes**:
- Backend not running
- Backend running on wrong port
- Browser security restrictions

**Solutions**:
```bash
# 1. Make sure backend is running on port 8000
python -m uvicorn backend.main:app --reload

# 2. Check the API_BASE in frontend/index.html
# Should be: const API_BASE = 'http://localhost:8000';

# 3. If still issues, serve frontend through Python:
python -m http.server 8080 --directory frontend
# Then access via http://localhost:8080
```

---

### Issue: Audio files not playing

**Symptoms**: Frontend loads but audio doesn't play, 404 errors for audio files

**Causes**:
1. Audio files not extracted during segmentation
2. FFmpeg not installed
3. Segmentation failed silently

**Solutions**:
```bash
# 1. Check if FFmpeg is installed
ffmpeg -version

# Install FFmpeg if needed:
# macOS:
brew install ffmpeg
# Ubuntu/Debian:
sudo apt-get install ffmpeg

# 2. Check if audio files exist
ls -lh data/audio_shorts/

# 3. Re-run segmentation to extract audio
# First, reset segmented flag
python -c "
from backend.models.database import init_db, SessionLocal, Episode
init_db()
db = SessionLocal()
db.query(Episode).update({Episode.segmented: False})
db.commit()
print('Reset segmentation flags')
db.close()
"

# Then re-run segmentation
curl -X POST http://localhost:8000/admin/segment
```

---

### Issue: Recommendations not personalizing

**Symptoms**: Match percentage always shows 50%, recommendations seem random even after many upvotes

**Causes**:
1. User has fewer than 5 upvotes (cold start)
2. Embeddings not generated
3. User preference embedding not being calculated

**Solutions**:
```bash
# 1. Check if user has enough upvotes
curl http://localhost:8000/stats
# votes count should be > 5

# 2. Verify embeddings exist
python -c "
from backend.models.database import init_db, SessionLocal, AudioShort
init_db()
db = SessionLocal()
shorts_with_embeddings = db.query(AudioShort).filter(AudioShort.embedding_json != None).count()
total_shorts = db.query(AudioShort).count()
print(f'Shorts with embeddings: {shorts_with_embeddings}/{total_shorts}')
db.close()
"

# 3. Generate embeddings if missing
curl -X POST http://localhost:8000/admin/embed

# 4. Check user preference embedding
python -c "
from backend.models.database import init_db, SessionLocal, User
init_db()
db = SessionLocal()
user = db.query(User).filter(User.id == 1).first()
if user:
    pref_emb = user.get_preference_embedding()
    print(f'User 1 has preference embedding: {pref_emb is not None}')
db.close()
"
```

---

### Issue: Themes not loading

**Symptoms**: Right sidebar shows "Loading..." or "Unable to load themes"

**Causes**:
1. User has no upvotes yet
2. OpenAI API error
3. Network connectivity issue

**Solutions**:
```bash
# 1. Check if user has upvotes
# Vote on at least one short first

# 2. Test the themes endpoint directly
curl http://localhost:8000/users/1/themes

# 3. Check backend logs for OpenAI API errors
# Look for error messages in the terminal running the backend

# 4. Verify OpenAI API key is valid
python -c "
import os
from openai import OpenAI
client = OpenAI(api_key=os.getenv('OPENAI_API_KEY'))
print('API key is valid')
"
```

---

## Database Operations

### Reset Database
```bash
# ⚠️ WARNING: This deletes all data!
rm data/podcast_shorts.db

# Restart backend - it will recreate the database
python -m backend.main
```

### Backup Database
```bash
# Create backup
cp data/podcast_shorts.db data/podcast_shorts_backup_$(date +%Y%m%d).db

# List backups
ls -lh data/podcast_shorts_backup_*.db
```

### Restore Database
```bash
# Stop backend first!
# Then restore from backup
cp data/podcast_shorts_backup_20260109.db data/podcast_shorts.db

# Restart backend
python -m backend.main
```

### View Database Contents
```bash
# Using sqlite3
sqlite3 data/podcast_shorts.db

# Useful queries:
.tables
SELECT COUNT(*) FROM podcasts;
SELECT COUNT(*) FROM episodes;
SELECT COUNT(*) FROM audio_shorts;
SELECT COUNT(*) FROM users;
SELECT COUNT(*) FROM votes;

# See recent votes
SELECT u.username, v.vote_type, a.topic_summary
FROM votes v
JOIN users u ON v.user_id = u.id
JOIN audio_shorts a ON v.short_id = a.id
ORDER BY v.id DESC LIMIT 10;

# Exit
.quit
```

---

## Content Management

### Add New Podcasts
```bash
# 1. Edit config.json and add RSS URL to podcast_whitelist
# 2. Run download
curl -X POST http://localhost:8000/admin/download-podcasts

# 3. Process new episodes
curl -X POST http://localhost:8000/admin/transcribe
curl -X POST http://localhost:8000/admin/segment
curl -X POST http://localhost:8000/admin/embed
```

### Remove Podcast
```python
# Remove a podcast and all its data
python -c "
from backend.models.database import init_db, SessionLocal, Podcast

init_db()
db = SessionLocal()

# Find podcast by title
podcast = db.query(Podcast).filter(Podcast.title.like('%Huberman%')).first()

if podcast:
    print(f'Deleting: {podcast.title}')
    db.delete(podcast)  # Cascades to episodes, shorts, votes
    db.commit()
    print('Deleted successfully')
else:
    print('Podcast not found')

db.close()
"
```

### Clear All Votes (Keep Content)
```python
python -c "
from backend.models.database import init_db, SessionLocal, Vote

init_db()
db = SessionLocal()
count = db.query(Vote).delete()
db.commit()
print(f'Deleted {count} votes')
db.close()
"
```

---

## Performance Optimization

### Speed Up Processing

**Parallel Transcription** (Advanced):
```python
# Modify backend/services/transcription.py to use multiprocessing
# This is recommended only if you have multiple episodes to process
```

**Reduce Episode Count**:
```json
// In config.json, reduce max_episodes in podcast_downloader.py
// Default is 5, can reduce to 2-3 for faster testing
```

### Database Optimization
```bash
# Vacuum database to reclaim space and optimize
sqlite3 data/podcast_shorts.db "VACUUM;"

# Add indexes for common queries (already implemented)
# database.py has indexes on:
# - Vote.user_id, Vote.short_id
# - AudioShort.episode_id
# - Episode.podcast_id
```

---

## Monitoring

### Monitor API Costs

Track OpenAI API usage at: https://platform.openai.com/usage

**Estimated costs per episode (1 hour)**:
- Transcription: $0.36
- Segmentation: $0.10-0.20
- Embeddings: $0.001
- Themes (per request): $0.001

### Monitor Disk Space
```bash
# Check total data directory size
du -sh data/

# Check podcasts
du -sh data/podcasts/

# Check audio shorts
du -sh data/audio_shorts/

# Check transcripts
du -sh data/transcripts/
```

### Monitor Server Logs
```bash
# Run backend with verbose logging
python -m uvicorn backend.main:app --reload --log-level debug

# Or redirect logs to file
python -m uvicorn backend.main:app --reload > logs/backend.log 2>&1
```

---

## Backup & Recovery

### Full Backup Strategy

```bash
#!/bin/bash
# backup.sh - Run this daily/weekly

BACKUP_DIR="backups/$(date +%Y%m%d)"
mkdir -p "$BACKUP_DIR"

# Backup database
cp data/podcast_shorts.db "$BACKUP_DIR/"

# Backup config
cp config.json "$BACKUP_DIR/"

# Optionally backup audio (large!)
# cp -r data/audio_shorts "$BACKUP_DIR/"

echo "Backup completed: $BACKUP_DIR"
```

### Recovery Steps

1. **Database corrupted**:
```bash
# Restore from backup
cp backups/20260109/podcast_shorts.db data/
```

2. **Lost audio files**:
```bash
# Re-run segmentation (will re-extract from episodes)
python -c "
from backend.models.database import init_db, SessionLocal, Episode
init_db()
db = SessionLocal()
db.query(Episode).update({Episode.segmented: False})
db.commit()
db.close()
"
curl -X POST http://localhost:8000/admin/segment
```

3. **Lost transcripts**:
```bash
# Re-run transcription (costs money!)
python -c "
from backend.models.database import init_db, SessionLocal, Episode
init_db()
db = SessionLocal()
db.query(Episode).update({Episode.transcribed: False})
db.commit()
db.close()
"
curl -X POST http://localhost:8000/admin/transcribe
```

---

## Production Deployment Checklist

- [ ] Set `allow_origins` in CORS to specific domain (not "*")
- [ ] Add rate limiting middleware
- [ ] Use production-grade database (PostgreSQL instead of SQLite)
- [ ] Set up proper logging (not just print statements)
- [ ] Add authentication/authorization
- [ ] Move audio files to cloud storage (S3, etc.)
- [ ] Set up SSL/HTTPS
- [ ] Configure environment variables via secrets manager
- [ ] Set up monitoring and alerts
- [ ] Implement database connection pooling
- [ ] Add request validation and sanitization
- [ ] Set up CI/CD pipeline
- [ ] Configure backup automation

---

## Getting Help

If you encounter issues not covered here:

1. Check the logs for error messages
2. Verify all prerequisites are installed (Python, FFmpeg, etc.)
3. Check OpenAI API status: https://status.openai.com/
4. Review the API documentation: `API.md`
5. Check GitHub issues: https://github.com/anthropics/claude-code/issues
