---
name: yt-seo
description: >-
  Writes a YouTube video's description with chapters, tags and three
  hashtags, and checks them against YouTube's rules (chapters at 0:00
  first, at least three, ten seconds each), so more people find the video
  in search. Use for "write my description", "add chapters", "YouTube SEO",
  "tags for this video".
---

# Description, chapters, tags

Replace `<skill-dir>` with the absolute directory containing this SKILL.md. Keep input files in the working project and use only the intended draft files.

1. **Search words.** Ask what someone would type to find this video, or
   work it out from the title and script: one main phrase and two or three
   others. Use supplied search data if available. Label inferred phrases as suggestions.
2. **Description.** The first two lines show before "...more" and in
   search: put the main phrase there, in a sentence a person would say.
   Then what the video covers, then links, then three hashtags.
3. **Chapters** from the transcript or script: the first at 0:00, at least
   three, each ten seconds or longer, named the way a viewer would search.
4. **Tags:** the main phrase, its variations, common misspellings, the
   topic. 500 characters in all at most.
5. **Check:**

   ```bash
   python3 "<skill-dir>/seocheck.py" description description.txt --length 12:48 --words "main phrase, second phrase"
   python3 "<skill-dir>/seocheck.py" tags tags.txt
   ```

   Resolve flagged issues and review the wording for clarity. Return the description and tags as drafts.
