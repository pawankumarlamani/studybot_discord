import discord
from discord.ext import commands
import os
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')

class Yezdi(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix=".", intents=discord.Intents.all())

    async def setup_hook(self):
        await self.load_extension("cogs.study")
        await self.load_extension("cogs.system")
        await self.load_extension("cogs.utilities")
        await self.load_extension("cogs.economy")
        await self.tree.sync()
        print("Yezdi is online and slash commands are synced! - main.py:19")

bot = Yezdi()

if __name__ == "__main__":
    bot.run(TOKEN)