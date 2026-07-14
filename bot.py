import os
import sqlite3
import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime, timezone

# ============ الإعدادات ============
TOKEN = os.getenv("DISCORD_TOKEN")  # التوكن يُقرأ من متغير بيئة (لا تكتبه هنا مباشرة)
DB_FILE = "ratings.db"

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# ============ قاعدة البيانات ============
def init_db():
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ratings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            rater_id INTEGER NOT NULL,
            target_id INTEGER NOT NULL,
            guild_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            comment TEXT,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

def add_rating(rater_id, target_id, guild_id, score, comment):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    # منع نفس الشخص من تقييم نفس العضو أكثر من مرة (تحديث بدل تكرار)
    cur.execute("""
        SELECT id FROM ratings WHERE rater_id=? AND target_id=? AND guild_id=?
    """, (rater_id, target_id, guild_id))
    existing = cur.fetchone()
    now = datetime.now(timezone.utc).isoformat()
    if existing:
        cur.execute("""
            UPDATE ratings SET score=?, comment=?, created_at=? WHERE id=?
        """, (score, comment, now, existing[0]))
        updated = True
    else:
        cur.execute("""
            INSERT INTO ratings (rater_id, target_id, guild_id, score, comment, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (rater_id, target_id, guild_id, score, comment, now))
        updated = False
    conn.commit()
    conn.close()
    return updated

def get_stats(target_id, guild_id):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT score FROM ratings WHERE target_id=? AND guild_id=?
    """, (target_id, guild_id))
    rows = [r[0] for r in cur.fetchall()]
    conn.close()
    if not rows:
        return 0, 0
    return round(sum(rows) / len(rows), 2), len(rows)

def get_leaderboard(guild_id, limit=10):
    conn = sqlite3.connect(DB_FILE)
    cur = conn.cursor()
    cur.execute("""
        SELECT target_id, AVG(score) as avg_score, COUNT(*) as cnt
        FROM ratings WHERE guild_id=?
        GROUP BY target_id
        HAVING cnt >= 1
        ORDER BY avg_score DESC, cnt DESC
        LIMIT ?
    """, (guild_id, limit))
    rows = cur.fetchall()
    conn.close()
    return rows

def stars(score: float) -> str:
    full = round(score)
    return "⭐" * full + "☆" * (5 - full)

# ============ أحداث البوت ============
@bot.event
async def on_ready():
    init_db()
    try:
        synced = await bot.tree.sync()
        print(f"تم مزامنة {len(synced)} أمر سلاش")
    except Exception as e:
        print(f"خطأ بالمزامنة: {e}")
    print(f"البوت شغال باسم {bot.user}")

# ============ أوامر السلاش ============
@bot.tree.command(name="تقييم", description="قيّم عضو من 1 إلى 5 نجوم")
@app_commands.describe(العضو="الشخص المراد تقييمه", النجوم="من 1 إلى 5", تعليق="تعليق اختياري")
async def rate(interaction: discord.Interaction, العضو: discord.Member, النجوم: app_commands.Range[int, 1, 5], تعليق: str = None):
    if العضو.id == interaction.user.id:
        await interaction.response.send_message("ما تقدر تقيّم نفسك 🙂", ephemeral=True)
        return
    if العضو.bot:
        await interaction.response.send_message("ما تقدر تقيّم بوت.", ephemeral=True)
        return

    updated = add_rating(interaction.user.id, العضو.id, interaction.guild_id, النجوم, تعليق)
    avg, count = get_stats(العضو.id, interaction.guild_id)

    embed = discord.Embed(
        title="تم تحديث التقييم" if updated else "تم إضافة التقييم",
        description=f"{interaction.user.mention} قيّم {العضو.mention} بـ {stars(النجوم)} ({النجوم}/5)",
        color=discord.Color.gold()
    )
    if تعليق:
        embed.add_field(name="التعليق", value=تعليق, inline=False)
    embed.add_field(name="المتوسط الحالي", value=f"{stars(avg)} ({avg}/5) من {count} تقييم", inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="متوسط", description="اعرض متوسط تقييم عضو")
@app_commands.describe(العضو="الشخص المراد عرض تقييمه")
async def average(interaction: discord.Interaction, العضو: discord.Member = None):
    target = العضو or interaction.user
    avg, count = get_stats(target.id, interaction.guild_id)
    if count == 0:
        await interaction.response.send_message(f"{target.mention} ما عنده أي تقييم لحد الآن.", ephemeral=True)
        return
    embed = discord.Embed(
        title=f"تقييم {target.display_name}",
        description=f"{stars(avg)}\n**{avg}/5** من أصل **{count}** تقييم",
        color=discord.Color.blue()
    )
    embed.set_thumbnail(url=target.display_avatar.url)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="الأعلى_تقييما", description="أفضل الأعضاء تقييمًا في السيرفر")
async def leaderboard(interaction: discord.Interaction):
    rows = get_leaderboard(interaction.guild_id)
    if not rows:
        await interaction.response.send_message("ما فيه تقييمات بعد.", ephemeral=True)
        return
    lines = []
    for i, (target_id, avg, cnt) in enumerate(rows, start=1):
        member = interaction.guild.get_member(target_id)
        name = member.mention if member else f"<@{target_id}>"
        lines.append(f"**{i}.** {name} — {stars(avg)} ({round(avg,2)}/5) من {cnt} تقييم")
    embed = discord.Embed(
        title="🏆 الأعلى تقييمًا",
        description="\n".join(lines),
        color=discord.Color.orange()
    )
    await interaction.response.send_message(embed=embed)

# ============ تشغيل البوت ============
if __name__ == "__main__":
    if not TOKEN:
        raise SystemExit("خطأ: لازم تحط التوكن في متغير البيئة DISCORD_TOKEN")
    bot.run(TOKEN)
