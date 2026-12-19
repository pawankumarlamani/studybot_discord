import discord
from discord.ext import commands
from discord import app_commands

class Utilities(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # Create a sub-command group for "/role"
    role_group = app_commands.Group(name="role", description="Role management commands")

    @role_group.command(name="add", description="Give a role to a member")
    @app_commands.default_permissions(administrator=True)
    async def role_add(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role):
        # 🔒 Hard check for Administrator permissions
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ **Error:** Only Administrators can use this command!", ephemeral=True)
            return

        try:
            await member.add_roles(role)
            await interaction.response.send_message(f"✅ Successfully added {role.mention} to {member.mention}.")
        except discord.errors.Forbidden:
            await interaction.response.send_message(
                "❌ **Error:** I don't have permission to give that role. Ensure my `Yezdi` bot role is placed physically higher than the target role in Server Settings!", 
                ephemeral=True
            )

    @role_group.command(name="remove", description="Remove a role from a member")
    @app_commands.default_permissions(administrator=True)
    async def role_remove(self, interaction: discord.Interaction, member: discord.Member, role: discord.Role):
        # 🔒 Hard check for Administrator permissions
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ **Error:** Only Administrators can use this command!", ephemeral=True)
            return

        try:
            await member.remove_roles(role)
            await interaction.response.send_message(f"✅ Successfully removed {role.mention} from {member.mention}.")
        except discord.errors.Forbidden:
            await interaction.response.send_message(
                "❌ **Error:** I don't have permission to remove that role. Ensure my `Yezdi` bot role is higher in the hierarchy.", 
                ephemeral=True
            )

    @app_commands.command(name="help", description="Open Yezdi help menu")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="📚 Yezdi Help Menu", 
            description="Here are the active modules currently running on the server.",
            color=discord.Color.blue()
        )
        
        embed.add_field(
            name="🧠 Study System", 
            value="`/study_leaderboard` — View the top users by total focus time.\n*Note: Join the designated Voice Channel to automatically start a Pomodoro session!*", 
            inline=False
        )
        
        embed.add_field(
            name="🛠️ Server Utilities", 
            value="`/role add` — Give a role to a member (Admin Only)\n`/role remove` — Take a role from a member (Admin Only)\n`/help` — Open this directory\n`.ping` — Check network latency\n`.stats` — View live hardware performance", 
            inline=False
        )
        
        embed.set_footer(text="Yezdi Bot System")
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(Utilities(bot))