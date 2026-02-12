import discord
from discord import app_commands
import json
import os

# ========================
# 設定（Render用）
# ========================
TOKEN = os.getenv("TOKEN")
GUILD_ID = 1468459837351268559

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
POKEDEX_FILE = os.path.join(BASE_DIR, "pokedex.json")

# ========================
# データ処理
# ========================

def load_pokedex():
    if not os.path.exists(POKEDEX_FILE):
        return {"global": {}, "users": {}}
    with open(POKEDEX_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_pokedex(data):
    with open(POKEDEX_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# ========================
# 起動時
# ========================

@client.event
async def on_ready():
    guild = discord.Object(id=GUILD_ID)
    await tree.sync(guild=guild)
    print("✅ 全国図鑑Bot 起動完了（クラウド版）")

# ========================
# 登録処理
# ========================

@client.event
async def on_message(message):
    if message.author.bot:
        return

    content = message.content.strip()
    data = load_pokedex()

    for key in data["global"]:
        number, name = key.split("_", 1)

        if content == name:
            data["global"][key] += 1

            user_id = str(message.author.id)
            if user_id not in data["users"]:
                data["users"][user_id] = {}

            if key not in data["users"][user_id]:
                data["users"][user_id][key] = 0

            data["users"][user_id][key] += 1

            save_pokedex(data)

            embed = discord.Embed(
                description=f"No.{number} **{name}** を登録！\n\n"
                            f"🌍 全体: {data['global'][key]} 回\n"
                            f"👤 あなた: {data['users'][user_id][key]} 回",
                color=0xFFF160
            )

            await message.channel.send(embed=embed)
            return

# ========================
# /ranking
# ========================

@tree.command(
    name="ranking",
    description="捕獲数ランキング",
    guild=discord.Object(id=GUILD_ID)
)
async def ranking(interaction: discord.Interaction):
    data = load_pokedex()
    ranking_list = []

    for user_id, pokes in data["users"].items():
        total = sum(pokes.values())
        ranking_list.append((user_id, total))

    ranking_list.sort(key=lambda x: x[1], reverse=True)

    description = ""

    for i, (user_id, total) in enumerate(ranking_list[:10], start=1):
        user = await client.fetch_user(int(user_id))
        description += f"{i}. {user.name} - {total}匹\n"

    if not description:
        description = "まだ誰も捕獲していません。"

    embed = discord.Embed(
        title="🏆 捕獲ランキング",
        description=description,
        color=0xFFF160
    )

    await interaction.response.send_message(embed=embed)

# ========================
# /mydex
# ========================

@tree.command(
    name="mydex",
    description="自分の図鑑進捗を見る",
    guild=discord.Object(id=GUILD_ID)
)
async def mydex(interaction: discord.Interaction):
    data = load_pokedex()
    user_id = str(interaction.user.id)

    if user_id not in data["users"]:
        await interaction.response.send_message(
            "まだポケモンを登録していません。",
            ephemeral=True
        )
        return

    total_caught = sum(data["users"][user_id].values())
    unique_caught = len(data["users"][user_id])
    total_species = len(data["global"])

    completion = 0
    if total_species > 0:
        completion = round((unique_caught / total_species) * 100, 2)

    embed = discord.Embed(
        title="📖 あなたの図鑑",
        description=f"捕獲総数: {total_caught}匹\n"
                    f"登録種数: {unique_caught}種\n"
                    f"完成度: {completion}%",
        color=0xFFF160
    )

    await interaction.response.send_message(embed=embed)

# ========================
# /reset
# ========================

@tree.command(
    name="reset",
    description="自分の図鑑データをリセット",
    guild=discord.Object(id=GUILD_ID)
)
async def reset(interaction: discord.Interaction):
    data = load_pokedex()
    user_id = str(interaction.user.id)

    if user_id not in data["users"]:
        await interaction.response.send_message(
            "リセットするデータがありません。",
            ephemeral=True
        )
        return

    del data["users"][user_id]
    save_pokedex(data)

    await interaction.response.send_message(
        "✅ あなたの図鑑データをリセットしました。",
        ephemeral=True
    )

# ========================
# /reset_global
# ========================

@tree.command(
    name="reset_global",
    description="【管理者専用】図鑑データ完全リセット",
    guild=discord.Object(id=GUILD_ID)
)
async def reset_global(interaction: discord.Interaction):

    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "❌ 管理者のみ使用可能です。",
            ephemeral=True
        )
        return

    data = load_pokedex()

    for key in data["global"]:
        data["global"][key] = 0

    data["users"] = {}
    save_pokedex(data)

    await interaction.response.send_message(
        "⚠ 図鑑データを完全リセットしました。"
    )

# ========================
# 起動
# ========================

client.run(TOKEN)
