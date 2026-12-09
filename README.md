# MSCW Guild Board

Public guild directory + recruitment board for **MapleStory Classic World (Windia)** — live day one of the v3.0 "Hearth and Hollow" update (Dec 9, 2026), the patch that adds in-game guilds.

**Live site:** https://mscw-guilds.vercel.app
**Companion:** [MSCW Market Board](https://mscw-ticker.vercel.app) · [pipeline + agent skill](https://github.com/adeola4/mscw-ticker)

## Why this exists

Guilds became creatable in-game on Dec 9, 2026 (Lv. 25+, 500,000 mesos, via Mariel at the Lith Harbor Guild Headquarters; joining is Lv. 10+ by invite; capacity 20→200; five ranks; Guild Journal/Chat; emblems by Inky). Every new guild needs members, and every memberless player needs a guild — a two-sided matching problem with no public board on launch day. This repo is that board.

The one thing nobody else has: the **500k founding-fee panel**, which prices the guild-creation cost in live market terms (how many Iron Ore / Emerald Earrings / Gloves ATT Scrolls is one guild?) using the sample-gated medians from the [mscw-ticker-data](https://github.com/adeola4/mscw-ticker-data) feed.

## How it works (zero backend, $0)

- `site/index.html` — static Vercel site; fetches `guilds.json` from this repo's raw URL (cache-busted, 2-min refresh) and live prices from mscw-ticker-data
- `guilds.json` — the directory feed; listings added from GitHub issues after a basic check
- `.github/ISSUE_TEMPLATE/guild-listing.md` — the submission form (name, GM, recruiting, focus, hours, members/capacity, contact, message)

Submission flow: player opens an issue with the template → maintainer checks it (no RMT, real guild) → appends to `guilds.json` → push → site updates itself.

## Rules (non-negotiable)

1. **No RMT.** Listings facilitating real-money trading are removed. Footer says so on every page.
2. **No fabricated listings.** The board may be empty; it may never be padded. An empty board with an honest empty-state beats ten fake guilds.
3. **Facts are quoted, not remembered.** Guild-system numbers on the site cite the Nexon patch notes URL. If Nexon changes a number, the card changes with a new citation.
4. **Free forever.** No paid placement in the directory. If this ever monetizes, it sits beside the board (tiers/alerts via the Discord funnel), never inside listings.

## License

MIT. Not affiliated with Nexon. Guild-system facts © Nexon, quoted from public patch notes for reference.
