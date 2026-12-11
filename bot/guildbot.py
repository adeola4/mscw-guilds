#!/usr/bin/env python3
"""Guild Vault Bot — MSCW guild suite for Discord. v1 = exactly three things:
1. register your guild   2. meso donation tally (raised/left/top donors)   3. map holds.
Multi-server. SQLite. Prefix commands. No bloat: features exist only if the operator named them.
"""
import os, sqlite3, time, datetime
import discord
from discord.ext import commands

DB = os.path.expanduser(os.environ.get('GUILDBOT_DB', '~/mscw-guilds/bot/guildbot.db'))
TOKEN = os.getenv('GUILDBOT' + '_TOKEN', '')

intents = discord.Intents.default()
intents.message_content = True
bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

def db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB)
    c.executescript("""
    CREATE TABLE IF NOT EXISTS guilds(discord_id INTEGER PRIMARY KEY, mscw_name TEXT,
        owner_id INTEGER, cap INTEGER DEFAULT 20, goal_label TEXT, goal_cost INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS donations(discord_id INTEGER, user_id INTEGER, name TEXT,
        amount INTEGER, at TEXT);
    CREATE TABLE IF NOT EXISTS holds(discord_id INTEGER, user_id INTEGER, name TEXT,
        map TEXT, since REAL, PRIMARY KEY(discord_id, user_id));
    CREATE TABLE IF NOT EXISTS market(discord_id INTEGER, user_id INTEGER, name TEXT,
        kind TEXT, item TEXT, price INTEGER, since REAL, PRIMARY KEY(discord_id, user_id, kind, item));
    """)
    return c

# ladder: cap x 10,000 per rung, 25..200 step 5 (verified vs Nexon patch table)
def ladder_cost(cur, goal):
    return sum(c * 10000 for c in range(25, goal + 1, 5) if c > cur)

def fmt(n): return f'{int(n):,}'

def grow(c, gid):
    return c.execute('SELECT mscw_name,owner_id,cap,goal_label,goal_cost FROM guilds WHERE discord_id=?', (gid,)).fetchone()

@bot.event
async def on_ready():
    db().close()
    print(f'guildbot live as {bot.user} in {len(bot.guilds)} servers')

@bot.command(name='register')
@commands.has_guild_permissions(administrator=True)
async def register(ctx, *, name: str):
    """Claim this Discord for your MSCW guild."""
    c = db()
    c.execute('INSERT INTO guilds(discord_id,mscw_name,owner_id) VALUES(?,?,?) '
              'ON CONFLICT(discord_id) DO UPDATE SET mscw_name=?,owner_id=?',
              (ctx.guild.id, name, ctx.author.id, name, ctx.author.id))
    c.commit(); c.close()
    await ctx.reply(f'⚔️ **{name}** registered. Set your vault goal: `!goal <target cap 25-200>` or `!goal <mesos> <label>`.')

@bot.command(name='cap')
@commands.has_guild_permissions(administrator=True)
async def setcap(ctx, n: int):
    c = db(); g = grow(c, ctx.guild.id)
    if not g: return await ctx.reply('Register first: `!register <guild name>`')
    c.execute('UPDATE guilds SET cap=? WHERE discord_id=?', (n, ctx.guild.id)); c.commit(); c.close()
    await ctx.reply(f'Current capacity set to {n}.')

@bot.command(name='goal')
@commands.has_guild_permissions(administrator=True)
async def goal(ctx, a: str, *, label: str = ''):
    """!goal 50  (target cap, auto-priced)  or  !goal 2250000 expand to 50"""
    c = db(); g = grow(c, ctx.guild.id)
    if not g: return await ctx.reply('Register first: `!register <guild name>`')
    if a.isdigit() and 25 <= int(a) <= 200 and int(a) % 5 == 0 and not label:
        cost = ladder_cost(g[2], int(a)); label = f'expand to cap {int(a)}'
    elif a.replace(',', '').isdigit():
        cost = int(a.replace(',', '')); label = label or 'vault goal'
    else:
        return await ctx.reply('Use `!goal 50` (target cap) or `!goal 2250000 <label>`')
    c.execute('UPDATE guilds SET goal_label=?,goal_cost=? WHERE discord_id=?', (label, cost, ctx.guild.id))
    c.commit(); c.close()
    await ctx.reply(f'🎯 Goal set: **{label}** — {fmt(cost)} mesos. Members log donations with `!donate <amount>`.')

@bot.command(name='donate')
async def donate(ctx, amount: str):
    a = amount.replace(',', '').replace('k', '000').replace('m', '000000')
    if not a.isdigit() or int(a) <= 0: return await ctx.reply('`!donate 250000`')
    c = db(); g = grow(c, ctx.guild.id)
    if not g: return await ctx.reply('Guild not registered — GM: `!register <guild name>`')
    c.execute('INSERT INTO donations VALUES(?,?,?,?,?)',
              (ctx.guild.id, ctx.author.id, ctx.author.display_name, int(a),
               datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')))
    c.commit()
    raised, n = c.execute('SELECT COALESCE(SUM(amount),0),COUNT(*) FROM donations WHERE discord_id=?', (ctx.guild.id,)).fetchone()
    c.close()
    left = max(0, (g[4] or 0) - raised)
    pct = f' ({raised*100//g[4]}%)' if g[4] else ''
    await ctx.reply(f'🪙 **{ctx.author.display_name}** donated **{fmt(a)}** mesos{pct}\n'
                    f'Vault: **{fmt(raised)}** raised · **{fmt(left)}** to go for *{g[3] or "the goal"}* · {n} donations logged.')

@bot.command(name='vault')
async def vault(ctx):
    c = db(); g = grow(c, ctx.guild.id)
    if not g: return await ctx.reply('Guild not registered — GM: `!register <guild name>`')
    raised, n = c.execute('SELECT COALESCE(SUM(amount),0),COUNT(*) FROM donations WHERE discord_id=?', (ctx.guild.id,)).fetchone()
    top = c.execute('SELECT name,SUM(amount) s FROM donations WHERE discord_id=? GROUP BY user_id,name ORDER BY s DESC LIMIT 3', (ctx.guild.id,)).fetchall()
    c.close()
    left = max(0, (g[4] or 0) - raised)
    bar = ''
    if g[4]:
        pct = min(100, raised * 100 // g[4])
        bar = '\n' + '█' * (pct // 5) + '░' * (20 - pct // 5) + f' {pct}%'
    tops = '\n'.join(f'🥇🥈🥉'[i] + f' {name} — {fmt(s)}' for i, (name, s) in enumerate(top)) or 'no donations yet'
    await ctx.reply(f'**{g[0]} vault** — {g[3] or "no goal set"}\n'
                    f'Raised **{fmt(raised)}** · left **{fmt(left)}** · {n} donations{bar}\nTop donors:\n{tops}')

@bot.command(name='hold')
async def hold(ctx, *, mapname: str):
    """Claim a map for your guild: !hold Ant Tunnel II"""
    c = db(); g = grow(c, ctx.guild.id)
    if not g: return await ctx.reply('Guild not registered — GM: `!register <guild name>`')
    c.execute('INSERT INTO holds VALUES(?,?,?,?,?) ON CONFLICT(discord_id,user_id) DO UPDATE SET map=?,since=?',
              (ctx.guild.id, ctx.author.id, ctx.author.display_name, mapname, time.time(), mapname, time.time()))
    c.commit()
    who = c.execute('SELECT name,map,since FROM holds WHERE discord_id=? ORDER BY since', (ctx.guild.id,)).fetchall()
    c.close()
    lines = [f'{"🟢" if time.time()-s < 7200 else "🟡"} **{n}** → {m} ({int((time.time()-s)//60)}m)' for n, m, s in who]
    await ctx.reply(f'📍 **{ctx.author.display_name}** holds **{mapname}**.\n' + '\n'.join(lines))

@bot.command(name='leave')
async def leave(ctx):
    c = db()
    row = c.execute('SELECT map FROM holds WHERE discord_id=? AND user_id=?', (ctx.guild.id, ctx.author.id)).fetchone()
    c.execute('DELETE FROM holds WHERE discord_id=? AND user_id=?', (ctx.guild.id, ctx.author.id)); c.commit(); c.close()
    await ctx.reply(f'👋 {ctx.author.display_name} left **{row[0]}** — it is open now.' if row else 'You were not holding a map.')

@bot.command(name='maps')
async def maps(ctx):
    c = db(); g = grow(c, ctx.guild.id)
    if not g: return await ctx.reply('Guild not registered — GM: `!register <guild name>`')
    who = c.execute('SELECT name,map,since FROM holds WHERE discord_id=? ORDER BY since', (ctx.guild.id,)).fetchall()
    c.close()
    if not who: return await ctx.reply('Nobody is holding a map. Claim one: `!hold <map name>`')
    lines = [f'{"🟢" if time.time()-s < 7200 else "🟡"} **{n}** → {m} ({int((time.time()-s)//60)}m ago)' for n, m, s in who]
    await ctx.reply('**Map holds:**\n' + '\n'.join(lines) + '\n🟢 fresh · 🟡 over 2h — ping them in chat. Release: `!leave`')

@bot.command(name='sell')
async def sell(ctx, price: str, *, item: str):
    """List an item you're selling: !sell 150000 Fireman's Axe"""
    await _list(ctx, 'sell', price, item)

@bot.command(name='buy')
async def buy(ctx, price: str, *, item: str):
    """Post what you want to buy: !buy 80000 Emerald Earrings"""
    await _list(ctx, 'buy', price, item)

async def _list(ctx, kind, price, item):
    p = price.replace(',', '').replace('k', '000').replace('m', '000000')
    if not p.isdigit() or int(p) <= 0: return await ctx.reply(f'`!{kind} <price> <item>` — price like 150000 or 150k')
    c = db(); g = grow(c, ctx.guild.id)
    if not g: return await ctx.reply('Guild not registered — GM: `!register <guild name>`')
    c.execute('INSERT INTO market VALUES(?,?,?,?,?,?,?) ON CONFLICT(discord_id,user_id,kind,item) DO UPDATE SET price=?,name=?,since=?',
              (ctx.guild.id, ctx.author.id, ctx.author.display_name, kind, item, int(p), time.time(),
               int(p), ctx.author.display_name, time.time()))
    c.commit()
    # match: someone on the opposite side already listed this item
    opp = 'buy' if kind == 'sell' else 'sell'
    match = c.execute('SELECT name,price FROM market WHERE discord_id=? AND kind=? AND LOWER(item)=? AND user_id!=?',
                      (ctx.guild.id, opp, item.lower(), ctx.author.id)).fetchone()
    c.close()
    verb = 'selling' if kind == 'sell' else 'buying'
    line = f'🛒 **{ctx.author.display_name}** is {verb} **{item}** at **{fmt(p)}** mesos.'
    if match:
        line += f'\n🤝 **MATCH:** {match[0]} already has a {opp} listing for it at {fmt(match[1])} — ping each other!'
    await ctx.reply(line)

@bot.command(name='market')
async def market(ctx):
    """Live guild trade board: who's selling what, who's buying what."""
    c = db(); g = grow(c, ctx.guild.id)
    if not g: return await ctx.reply('Guild not registered — GM: `!register <guild name>`')
    rows = c.execute('SELECT kind,name,item,price,since FROM market WHERE discord_id=? ORDER BY kind,since DESC LIMIT 30', (ctx.guild.id,)).fetchall()
    c.close()
    if not rows: return await ctx.reply('Trade board is empty. Post one: `!sell 150000 Fireman\'s Axe` or `!buy 80000 Emerald Earrings`')
    sells = [f'💰 **{n}** sells {i} — {fmt(p)} ({int((time.time()-s)//60)}m)' for k, n, i, p, s in rows if k == 'sell']
    buys = [f'🛍️ **{n}** buys {i} — {fmt(p)} ({int((time.time()-s)//60)}m)' for k, n, i, p, s in rows if k == 'buy']
    out = '**Guild trade board**\n'
    if sells: out += '**Selling:**\n' + '\n'.join(sells) + '\n'
    if buys: out += '**Buying:**\n' + '\n'.join(buys)
    await ctx.reply(out + '\nDone trading? `!unlist <item>` removes your listing.')

@bot.command(name='unlist')
async def unlist(ctx, *, item: str):
    c = db()
    n = c.execute('DELETE FROM market WHERE discord_id=? AND user_id=? AND LOWER(item)=?',
                  (ctx.guild.id, ctx.author.id, item.lower())).rowcount
    c.commit(); c.close()
    await ctx.reply(f'Removed your {item} listing.' if n else 'No listing found for that item — check `!market`.')

@bot.command(name='gvhelp')
async def gvhelp(ctx):
    await ctx.reply('**Guild Vault bot**\n'
                    'GM: `!register <guild name>` · `!cap <n>` · `!goal <cap|mesos> [label]`\n'
                    'Money: `!donate <amount>` · `!vault`\n'
                    'Maps: `!hold <map>` · `!leave` · `!maps`\n'
                    'Trading: `!sell <price> <item>` · `!buy <price> <item>` · `!market` · `!unlist <item>`')

if __name__ == '__main__':
    if not TOKEN:
        raise SystemExit('set GUILDBOT' + '_TOKEN')
    bot.run(TOKEN)
