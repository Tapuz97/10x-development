---
name: social-performance
description: Analyze a local social metrics CSV, compare content across reporting windows, review YouTube retention evidence, and turn observed results into a specific next creative experiment.
---

# Review results

Start from a user export or an authorized read-only provider report. Do not assume access to channel analytics. Keep account information and raw exports outside the plugin checkout.

1. Record date range, time zone, source and whether numbers are lifetime or period totals. Normalize a copy to UTF-8 CSV with platform, post_id, views, likes, comments and shares. Keep the source unchanged. Each row represents one post in one comparable window. Do not silently replace missing counts with zero or combine repeated snapshots.
2. Run analyze_performance with absolute csv_path. State views, interactions, post count and weighted engagement percentage per platform. This is total likes, comments and shares divided by total views, multiplied by 100. Zero views means undefined. Views, reach and impressions are distinct. Avoid ranking channels by incomparable definitions.
3. Compare like-for-like formats at the same age using separate files for each period. Show change in percentage points. Flag tiny samples and large outliers. If a retention graph and time-coded transcript are available, describe the observed drop and corresponding scene. Viewer motivation is a hypothesis.
4. Recommend one change to the next hook, shot sequence or caption. Keep other variables stable, define the metric and evaluation window, and pass a compact experiment brief back to ContentStudio. Do not automatically schedule a repeat or reply to a viewer.
