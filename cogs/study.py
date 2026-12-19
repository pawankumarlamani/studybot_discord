import discord
from discord.ext import commands, tasks
from discord import app_commands
import aiosqlite
import time

class Study(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db_path = "yezdi.db"
        self.active_sessions = {}
        
        # --- POMODORO SETTINGS ---
        # ⚠️ Replace these numbers with your actual IDs!
        self.study_vc_id =  
        self.study_text_id = 
        self.study_role_id = 
        
        self.session_active = False
        self.is_break = False
        self.minutes_left = 0
        self.cycle = 1
        self.dashboard_msg = None

    async def cog_load(self):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute('''
                CREATE TABLE IF NOT EXISTS study_stats (
                    user_id INTEGER PRIMARY KEY, total_time INTEGER DEFAULT 0, 
                    sessions INTEGER DEFAULT 0, streak INTEGER DEFAULT 0
                )
            ''')
            await db.commit()

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        # Prevent the bot from tracking itself
        if member.bot:
            return

        guild = member.guild
        study_role = guild.get_role(self.study_role_id)

        # 1. User joins the Study VC
        if after.channel and after.channel.id == self.study_vc_id:
            # Give them the role
            if study_role:
                try:
                    await member.add_roles(study_role)
                except discord.errors.Forbidden:
                    print(f"ERROR: I don't have permission to give the {study_role.name} role!")

            # Start tracking time
            if member.id not in self.active_sessions:
                self.active_sessions[member.id] = time.time()
            
            # Start Pomodoro if it's not running
            if not self.session_active:
                await self.start_pomodoro()

        # 2. User leaves the Study VC (or switches to another channel)
        if before.channel and before.channel.id == self.study_vc_id:
            if not after.channel or after.channel.id != self.study_vc_id:
                
                # Remove the role
                if study_role:
                    try:
                        await member.remove_roles(study_role)
                    except discord.errors.Forbidden:
                        pass

                # Calculate time and save to database
                if member.id in self.active_sessions:
                    start_time = self.active_sessions.pop(member.id)
                    minutes_spent = int((time.time() - start_time) // 60)
                    
                    if minutes_spent > 0:
                        # Reward rate: 10 coins per minute studied
                        coins_earned = minutes_spent * 10
                        
                        async with aiosqlite.connect(self.db_path) as db:
                            # Update Study Stats
                            await db.execute('''
                                INSERT INTO study_stats (user_id, total_time, sessions) VALUES (?, ?, 1) 
                                ON CONFLICT(user_id) DO UPDATE SET total_time = total_time + ?, sessions = sessions + 1
                            ''', (member.id, minutes_spent, minutes_spent))
                            
                            # Add Coins to Economy Wallet
                            await db.execute('''
                                INSERT INTO economy (user_id, wallet) VALUES (?, ?)
                                ON CONFLICT(user_id) DO UPDATE SET wallet = wallet + ?
                            ''', (member.id, coins_earned, coins_earned))
                            
                            await db.commit()
                        
                        print(f"Recorded {minutes_spent} study minutes and awarded {coins_earned} coins to {member.name}.")

                # If the VC is empty, stop the Pomodoro timer
                channel = self.bot.get_channel(self.study_vc_id)
                human_members = [m for m in channel.members if not m.bot]
                if channel and len(human_members) == 0 and self.session_active:
                    self.stop_pomodoro()

    # --- POMODORO LOGIC ---
    async def start_pomodoro(self):
        self.session_active = True
        self.is_break = False
        self.minutes_left = 55
        self.cycle = 1
        
        text_channel = self.bot.get_channel(self.study_text_id)
        if text_channel:
            await text_channel.send(f"<@&{self.study_role_id}> 🧠 Focus session started! **55 minutes**. Stay locked in. 💪")
            embed = self.build_embed()
            self.dashboard_msg = await text_channel.send(embed=embed)
        
        self.pomodoro_loop.start()

    def stop_pomodoro(self):
        self.session_active = False
        self.pomodoro_loop.cancel()
        self.dashboard_msg = None

    # Helper function for the embed's visual progress bar
    def make_bar(self, current, total, length=15):
        percentage = current / total if total > 0 else 0
        filled = int(percentage * length)
        empty = length - filled
        return f"{'█' * filled}{'░' * empty}"

    def build_embed(self):
        title = "☕ Break Time" if self.is_break else "🧠 Focus Session"
        color = discord.Color.green() if self.is_break else discord.Color.blue()
        
        # 1. Calculate the progress bar
        max_time = 5 if self.is_break else 55
        time_spent = max_time - self.minutes_left
        progress_bar = self.make_bar(time_spent, max_time, length=14)
        
        # 2. Count active human users in the voice channel
        channel = self.bot.get_channel(self.study_vc_id)
        active_members = len([m for m in channel.members if not m.bot]) if channel else 0
        
        embed = discord.Embed(title=title, color=color)
        
        # Main Layout
        embed.description = (
            f"**Cycle #{self.cycle}**\n"
            f"───────────────\n"
            f"⏳ **{self.minutes_left:02d}:00 remaining**\n"
            f"`[{progress_bar}]`\n"
        )
        
        # Extra Information
        embed.add_field(name="👥 Active Studiers", value=f"`{active_members} Users`", inline=True)
        embed.add_field(name="🪙 Reward Rate", value="`10 Coins/min`", inline=True)
        
        # Dynamic Footer
        status = "Relax and stretch!" if self.is_break else "Stay locked in to earn coins."
        embed.set_footer(text=f"Live Dashboard · {status}")
        
        return embed

    @tasks.loop(minutes=1)
    async def pomodoro_loop(self):
        self.minutes_left -= 1
        
        if self.minutes_left <= 0:
            text_channel = self.bot.get_channel(self.study_text_id)
            if not self.is_break:
                self.is_break = True
                self.minutes_left = 5
                if text_channel:
                    await text_channel.send(f"<@&{self.study_role_id}> ☕ Break time! Relax for **5 minutes**. You earned it. 🌿")
            else:
                self.is_break = False
                self.minutes_left = 55
                self.cycle += 1
                if text_channel:
                    await text_channel.send(f"<@&{self.study_role_id}> 🧠 Focus session started! **55 minutes**. Stay locked in. 💪")
            
            if text_channel:
                embed = self.build_embed()
                self.dashboard_msg = await text_channel.send(embed=embed)
        else:
            if self.dashboard_msg:
                try:
                    await self.dashboard_msg.edit(embed=self.build_embed())
                except:
                    pass

    @app_commands.command(name="study_leaderboard", description="Top users by study time")
    async def study_leaderboard(self, interaction: discord.Interaction):
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT user_id, total_time, sessions, streak FROM study_stats ORDER BY total_time DESC LIMIT 10') as cursor:
                top_users = await cursor.fetchall()

        if not top_users:
            await interaction.response.send_message("📚 The leaderboard is empty! Hop into a voice channel to start the first session.")
            return

        embed = discord.Embed(title="🏆 Study Leaderboard", color=discord.Color.gold())
        description = ""
        for index, row in enumerate(top_users):
            user_id, total_time, sessions, streak = row
            hours = total_time // 60
            minutes = total_time % 60
            time_str = f"{hours}h {minutes}m" if hours > 0 else f"{minutes}m"
            
            if index == 0: rank = "🥇"
            elif index == 1: rank = "🥈"
            elif index == 2: rank = "🥉"
            else: rank = f"**#{index + 1}**"

            description += f"{rank} <@{user_id}> — **{time_str}** · {sessions} sessions\n"

        embed.description = description
        embed.set_footer(text="Ranked by total study time")
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Study(bot))