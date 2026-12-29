---
name: social-calendar
description: Plan a social campaign, adapt captions for YouTube, Instagram, TikTok, Facebook, LinkedIn or X, import a ContentStudio delivery, or prepare a local calendar and review gallery. Use for draft preparation and editorial approval.
---

# Plan a campaign

1. Identify the audience, outcome, content language, owned or licensed asset, account labels and time zone. Use known context. When the user wants ideas only, provide a plan without writing records. Keep stems, unpublished edits and account data private.
2. Draft a short table of local time, platform, account, asset, opening line and one desired viewer action. If no performance data exists, call posting times hypotheses. Distinguish a handle from a verified connection. Never infer rights to an asset from its availability.
3. Make each caption independent. For Instagram or TikTok lead with the payoff visible in the first frames. For YouTube use yt-hook, yt-title and yt-seo when appropriate. For LinkedIn explain the problem, a decision, and an observable result. For Facebook identify who the post helps. For X keep a single claim and relevant context. Preserve Hebrew reading order, punctuation, factual claims and attribution. Avoid invented numbers or automated engagement.
4. With a concrete schedule request, check list_posts for overlap. Use import_handoff once per account for a ContentStudio manifest. Supply manifest_path, platform, account, publish_at, timezone and rights_reference. Supply caption when absent or adapted. For a standalone asset use schedule_post with media_path and caption instead. Both require absolute paths. One asset per post. Validate actual platform dimensions, duration and required metadata before external delivery.
5. Use local ISO dates with a named time zone. If unavailable, use an explicit UTC offset valid on the requested date. Ambiguous times require the matching offset. Never silently shift a signed-off time.
6. Return pending post IDs and the full captions, account labels and dates. Use export_dashboard for a private preview or export_calendar for CSV. Both include local metadata. Do not upload these exports. A draft is local until the delivery workflow confirms otherwise.
7. Use review_post with approve or reject only for specific records covered by the user's decision. For revisions reject the obsolete pending or approved row and create a replacement for review. Never change an external schedule through local records. Route actual delivery or receipt handling to social-delivery.
