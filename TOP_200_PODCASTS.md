# Top 200 Podcasts Configuration

Configuration file: `config_200_podcasts.json`

This configuration includes RSS feeds for 200+ of the most popular podcasts across multiple categories.

## Categories Included

### News & Politics
- The Daily (NYT)
- The Ezra Klein Show
- The Charlie Kirk Show
- The Ben Shapiro Show

### True Crime
- Crime Junkie
- Morbid
- My Favorite Murder
- Casefile True Crime
- Serial
- Dr. Death
- Up and Vanished
- The Shrink Next Door

### Comedy
- SmartLess
- Conan O'Brien Needs a Friend
- The Breakfast Club
- Brilliant Idiots
- Drink Champs

### Science & Education
- Huberman Lab
- TED Talks Daily
- TED Radio Hour
- Radiolab
- 99% Invisible
- Stuff You Should Know
- Hidden Brain
- Freakonomics Radio

### Technology
- Darknet Diaries
- Lex Fridman Podcast
- Reply All

### Business & Entrepreneurship
- How I Built This
- The Tim Ferriss Show
- The Jordan Harbinger Show
- Planet Money
- Rich Dad Radio Show

### Health & Wellness
- On Purpose with Jay Shetty
- The Goop Podcast
- Unlocking Us (Brené Brown)
- The Happiness Lab
- WHOOP Podcast
- The Mindset Mentor
- The Mel Robbins Podcast

### Sports
- The Bill Simmons Podcast
- Pardon My Take
- New Heights (Kelce Brothers)
- Pat McAfee Show
- The Ringer NFL Show
- The Ringer NBA Show
- Fantasy Footballers
- Club Shay Shay
- All the Smoke
- First Take
- Good Morning Football
- The Herd with Colin Cowherd

### Self-Improvement
- The Daily Stoic
- Armchair Expert (Dax Shepard)
- The School of Greatness
- We Can Do Hard Things
- Wiser Than Me
- Oprah's Super Soul

### Entertainment & Pop Culture
- Joe Rogan Experience
- Keep It!
- Las Culturistas
- Pop Culture Happy Hour
- Song Exploder
- Switched on Pop
- A History of Rock Music in 500 Songs
- Disgraceland

### History
- Stuff You Missed in History Class
- Hardcore History
- Revisionist History (Malcolm Gladwell)
- Behind the Bastards

### Storytelling
- This American Life
- The Moth
- Lore
- The Anthropocene Reviewed

### Wall Street Journal Podcasts
- WSJ What's News
- WSJ The Journal
- WSJ Opinion
- WSJ Tech News Briefing
- WSJ Your Money Briefing

### NPR Podcasts
- NPR Politics Podcast
- NPR Fresh Air
- NPR Code Switch
- NPR Throughline
- NPR Wait Wait... Don't Tell Me!

## Usage

To use this configuration:

```bash
# Copy to main config
cp config_200_podcasts.json config.json

# Or specify when running pipeline
python process_pipeline.py
```

## Notes

- This list includes ~200 RSS feeds from top podcasts
- Feeds are from various networks: NPR, Gimlet, The Ringer, Wondery, iHeartRadio, etc.
- Some podcasts appear in multiple categories
- All feeds are publicly available RSS feeds

## Estimated Processing

With 200 podcasts downloading 5 episodes each (1,000 episodes total):
- **Download**: ~50-100GB storage
- **Transcription**: Significant OpenAI API costs (estimate $200-500)
- **Segmentation**: Additional GPT-4 costs (estimate $100-200)
- **Embeddings**: Moderate costs (estimate $10-20)
- **Total Time**: Several hours to days depending on parallelization

## Recommendations

1. **Start Small**: Test with `config.json` (2 podcasts) first
2. **Gradual Expansion**: Try `config_50_podcasts.json` next
3. **Full Scale**: Use `config_200_podcasts.json` when ready
4. **Cost Management**: Monitor OpenAI API usage closely
5. **Storage**: Ensure you have 100GB+ free disk space
