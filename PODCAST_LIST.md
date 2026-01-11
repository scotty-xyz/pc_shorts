# Podcast List - 50 Popular Podcasts

This file lists all 50 podcasts included in `config_50_podcasts.json`, organized by category.

## 🎙️ Interview & Conversation

1. **Lex Fridman Podcast** - Long-form conversations about AI, science, technology, history, philosophy
2. **The Tim Ferriss Show** - Interviews with world-class performers from all walks of life
3. **SmartLess** - Jason Bateman, Sean Hayes, Will Arnett interview celebrities
4. **Conan O'Brien Needs a Friend** - Conan interviews celebrities and friends
5. **Armchair Expert** - Dax Shepard and Monica Padman celebrate the messiness of being human
6. **WTF with Marc Maron** - Conversations with comedians, actors, directors, writers (historical episodes)
7. **Fresh Air** - Terry Gross interviews guests from pop culture and the arts

## 🧠 Science & Health

8. **Huberman Lab** - Dr. Andrew Huberman discusses neuroscience and science-based tools
9. **Hidden Brain** - NPR show exploring the unconscious patterns that drive human behavior
10. **Smologies with Alie Ward** - Kid-friendly science podcast shortened from Ologies

## 📰 News & Current Events

11. **The Daily** - New York Times flagship news podcast, 20 minutes a day
12. **Up First** - NPR's morning news briefing
13. **NPR News Now** - NPR's regular news updates
14. **ABC News Update** - News headlines from ABC, refreshed twice hourly
15. **Consider This** - NPR's evening news podcast (via feeds.npr.org)

## 🎭 Storytelling & Culture

16. **This American Life** - Weekly public radio show and podcast featuring true stories
17. **The Moth** - True stories told live on stage without notes
18. **Radiolab** - Investigating a strange world through science and philosophy
19. **99% Invisible** - Roman Mars explores design and architecture

## 💰 Business & Economics

20. **How I Built This** - Guy Raz interviews entrepreneurs about building their companies
21. **Planet Money** - NPR's economics podcast explaining the economy
22. **Freakonomics Radio** - Hidden side of everything with Stephen Dubner
23. **We Study Billionaires** - The Investor's Podcast Network on investing

## 💻 Technology

24. **Hard Fork** - Kevin Roose and Casey Newton explore tech's rapidly changing world
25. **On the Media** - Examining how the media sausage is made
26. **Reply All** - Stories about how people shape the internet
27. **Darknet Diaries** - True stories from the dark side of the internet

## 🎵 Music & Pop Culture

28. **Popcast** - New York Times pop music criticism and conversations
29. **Pop Culture Happy Hour** - NPR's discussion of pop culture
30. **Indiecast** - Music podcast about indie and alternative music
31. **Who Charted?** - Comedy podcast about music and movie charts

## 😂 Comedy

32. **Comedy Bang Bang** - Improv comedy podcast with Scott Aukerman
33. **Wonderful!** - Griffin and Rachel McElroy discuss Very Good Things

## 🔍 True Crime

34. **Crime Junkie** - Ashley Flowers unravels true crime cases
35. **Criminal** - Stories of people who've done wrong, been wronged, or gotten caught

## 🎓 Education & Ideas

36. **TED Radio Hour** - NPR explores the biggest questions through TED Talks
37. **Stuff You Should Know** - Josh and Chuck explain how things work
38. **No Stupid Questions** - Angela Duckworth and Stephen Dubner answer listener questions
39. **It's Been a Minute** - NPR's weekly culture roundup

## 🎬 Entertainment & Media

40. **Crime Junkie** - Popular true crime podcast
41. **The Vergecast** - The Verge's flagship tech podcast (estimated feed)
42. **Marketplace** - Daily business and economics news from American Public Media

## 🏈 Sports (Sample)

43. **Locked On Senators** - Daily podcast on Ottawa Senators hockey

## 📻 Mixed/General Interest

44. **Wait Wait... Don't Tell Me!** - NPR's weekly news quiz show
45. **Short Wave** - NPR's daily science podcast
46. **Invisibilia** - NPR exploring the invisible forces that shape human behavior
47. **Code Switch** - NPR conversations about race and identity
48. **Throughline** - NPR's history podcast
49. **The Indicator** - Quick economic insights from Planet Money
50. **The Ezra Klein Show** - Political conversations and big ideas

---

## Notes

- This list includes a mix of verified RSS feeds found through web search
- Some feeds may have episodes limits or require subscriptions for full archives
- All podcasts are active as of January 2025
- The list spans multiple categories for diverse content recommendations

## Cost Warning

**Important**: Processing all 50 podcasts will be expensive! Each hour of audio costs approximately $0.50-$1.00 to process (transcription + GPT-4 segmentation + embeddings).

**Recommendation**: Start with 5-10 podcasts from different categories to test the system before scaling up.

## How to Use

1. Copy `config_50_podcasts.json` to `config.json`
2. Add your OpenAI API key
3. Optionally remove podcasts you're not interested in
4. Run the processing pipeline

```bash
python process_pipeline.py
```
