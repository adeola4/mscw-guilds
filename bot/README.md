# Guild Vault Bot — v1 (built 2026-12-09, guild launch day)

Discord bot = the Guild Master Pack product. Website stays small (directory + ladder + planner).

## Features (operator-named, nothing else)
1. **Register** — GM claims the Discord for their MSCW guild: `!register <name>`
2. **Meso donation tally** — members log in-game donations: `!donate 250000` → public raised/left/top-donors; `!vault` shows the board + medal podium; goal auto-priced from the expansion ladder (`!goal 50` → "expand to cap 50 — 2,250,000 mesos")
3. **Map holds** — `!hold <map>` / `!leave` / `!maps` (who holds what, elapsed time, 🟡 flag past 2h)

## Commands
GM/admin: `!register` `!cap <n>` `!goal <cap|mesos> [label]`
Everyone: `!donate` `!vault` `!hold` `!leave` `!maps` `!gvhelp`

## Deploy
1. Operator creates a Discord application (discord.com/developers → New Application → Bot → Reset Token), enables **Message Content Intent**, invites with OAuth2 URL (bot + Send Messages + Read History)
2. `echo "GUILDBOT_TOKEN=***" > guildbot.env && chmod 600 guildbot.env` (gitignored)
3. `sudo cp guildbot.service /etc/systemd/system/ && sudo systemctl enable --now guildbot`

## Tests passed (offline, pre-token)
- ladder_cost(20→25)=250k · (20→50)=2.25M · (20→200)=40.5M — matches all 36 patch rows
- donation sum/top-donor aggregation, holds upsert, goal completion flag
- 9 commands registered

## Not built (operator veto / not greenlit)
- Share "pressure card" — killed 2026-12-09 (operator: "pressure them into what?")
- Paywall — bot installs free during launch window; $15 gate added after operator's Stripe/Ko-fi exists
- Any website feature not already live
