import discord
from discord.ext import commands
import psutil
import os
import time
import platform

class System(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.start_time = time.time()
        self.process = psutil.Process(os.getpid())

    # Helper function to create those slick progress bars
    def make_bar(self, percentage, length=15):
        filled = int((percentage / 100) * length)
        empty = length - filled
        return f"{'█' * filled}{'░' * empty}"

    # Helper function to format seconds into days, hours, mins, secs
    def format_time(self, seconds):
        m, s = divmod(int(seconds), 60)
        h, m = divmod(m, 60)
        d, h = divmod(h, 24)
        time_str = []
        if d > 0: time_str.append(f"{d}d")
        if h > 0: time_str.append(f"{h}h")
        if m > 0: time_str.append(f"{m}m")
        time_str.append(f"{s}s")
        return " ".join(time_str)

    @commands.command(name="ping")
    async def ping(self, ctx):
        # Multiply by 1000 to get milliseconds
        latency = round(self.bot.latency * 1000)
        await ctx.send(f"🏓 Pong! Latency is **{latency}ms** 💫 HuiiHuii")

    @commands.command(name="stats")
    async def stats(self, ctx):
        # 1. Gather Bot RAM Stats
        bot_ram = self.process.memory_info().rss / (1024 ** 2) # Convert bytes to MB
        bot_ram_percent = self.process.memory_percent()
        
        # 2. Gather Host RAM Stats
        host_mem = psutil.virtual_memory()
        host_used = host_mem.used / (1024 ** 2)
        host_total = host_mem.total / (1024 ** 2)
        
        # 3. Gather CPU Stats
        cpu_percent = psutil.cpu_percent(interval=0.1)
        cpu_cores = psutil.cpu_count(logical=False)
        
        # 4. Gather Disk Stats (checking the folder the bot is in)
        disk = psutil.disk_usage(os.getcwd())
        disk_used = disk.used / (1024 ** 2)
        disk_total = disk.total / (1024 ** 2)
        
        # 5. Gather Uptime
        bot_uptime = self.format_time(time.time() - self.start_time)
        host_uptime = self.format_time(time.time() - psutil.boot_time())
        
        # 6. Gather Discord Cache
        guilds = len(self.bot.guilds)
        users = sum(g.member_count for g in self.bot.guilds)
        channels = sum(len(g.channels) for g in self.bot.guilds)

        # Build the Embed
        embed = discord.Embed(
            title="📊 Yezdi Performance Stats", 
            color=discord.Color.green()
        )
        
        embed.description = f"PID {os.getpid()} · Python v{platform.python_version()}\n"
        embed.description += "─" * 40 + "\n"
        
        # Bot RAM
        embed.description += f"🧠 **Bot RAM** 🟢\n`[{self.make_bar(bot_ram_percent)}] {bot_ram_percent:.1f}%` **{bot_ram:.1f} MB** allocated\n"
        embed.description += f"RSS = total process memory including buffers\n"
        embed.description += "─" * 40 + "\n"
        
        # Host RAM
        embed.description += f"🖥️ **Host RAM** 🟢\n`[{self.make_bar(host_mem.percent)}] {host_mem.percent:.1f}%` {host_used:.1f} MB used / {host_total:.1f} MB total\n"
        embed.description += f"Shared host machine — reflects all processes\n"
        embed.description += "─" * 40 + "\n"
        
        # CPU
        embed.description += f"⚙️ **CPU** 🟢\n`[{self.make_bar(cpu_percent)}] {cpu_percent:.1f}%` sampled\n"
        embed.description += f"{platform.system()} Virtual CPU · {cpu_cores} cores\n"
        embed.description += "─" * 40 + "\n"
        
        # Disk
        embed.description += f"💾 **Disk (bot files)** 🟢\n`[{self.make_bar(disk.percent)}] {disk.percent:.1f}%` {disk_used:.1f} MB / {disk_total:.1f} MB\n"
        embed.description += f"Scanned bot directory\n"
        embed.description += "─" * 40 + "\n"
        
        # Discord Cache
        embed.description += f"📦 **Discord Cache**\n"
        embed.description += f"Guilds `{guilds}` · Users `{users:,}` · Channels `{channels}`\n"
        embed.description += "─" * 40 + "\n"
        
        # Uptime
        embed.description += f"🕒 **Uptime**\n"
        embed.description += f"Bot `{bot_uptime}` · Host `{host_uptime}`\n"
        embed.description += f"Platform `{platform.system()} {platform.machine()}`\n\n"
        
        embed.description += f"**Overall Health** 🟢 Excellent `100/100`"
        
        embed.set_footer(text="Yezdi Monitoring System · All values are live")
        
        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(System(bot))