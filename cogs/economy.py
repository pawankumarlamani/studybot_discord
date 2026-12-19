import discord
from discord.ext import commands
import aiosqlite
import time

class Economy(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.db_path = "yezdi.db" 
        
        # --- SHOP CATALOG ---
        self.shop_items = {
            "coffee": {
                "name": "Coffee", "type": "item", "price": 50, "emoji": "☕", 
                "desc": "A warm cup of coffee for late-night focus sessions."
            },
            "paradox_token": {
                "name": "Paradox Token", "type": "item", "price": 500, "emoji": "💠", 
                "desc": "A rare, mysterious digital artifact from Paradox Playworks."
            },
            "MVP++": {
                # ⚠️ Replace this with your actual Role ID!
                "name": "MVP++", "type": "role", "price": 5000, "role_id": 849877760557842442, "emoji": "💎", 
                "desc": "An exclusive, premium server role."
            }
        }

    async def cog_load(self):
        async with aiosqlite.connect(self.db_path) as db:
            # Existing economy table
            await db.execute('''
                CREATE TABLE IF NOT EXISTS economy (
                    user_id INTEGER PRIMARY KEY, wallet INTEGER DEFAULT 0, last_daily REAL DEFAULT 0
                )
            ''')
            # New inventory table for virtual items
            await db.execute('''
                CREATE TABLE IF NOT EXISTS inventory (
                    user_id INTEGER, item_id TEXT, quantity INTEGER DEFAULT 0,
                    PRIMARY KEY (user_id, item_id)
                )
            ''')
            await db.commit()
        print("Economy & Inventory databases initialized!")

    # --- EXISTING ECONOMY COMMANDS ---
    @commands.hybrid_command(name="balance", description="Check how many Server Coins you have")
    async def balance(self, ctx: commands.Context, member: discord.Member = None):
        member = member or ctx.author
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT wallet FROM economy WHERE user_id = ?', (member.id,)) as cursor:
                result = await cursor.fetchone()
        
        coins = result[0] if result else 0
        embed = discord.Embed(title=f"💳 {member.display_name}'s Balance", color=discord.Color.gold())
        embed.description = f"**Wallet:** 🪙 {coins} Coins"
        await ctx.send(embed=embed)

    @commands.hybrid_command(name="daily", description="Claim your daily free coins")
    async def daily(self, ctx: commands.Context):
        user_id = ctx.author.id
        current_time = time.time()
        cooldown = 86400
        reward = 100

        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT last_daily FROM economy WHERE user_id = ?', (user_id,)) as cursor:
                result = await cursor.fetchone()

            last_daily = result[0] if result else 0

            if current_time - last_daily < cooldown:
                remaining = int(cooldown - (current_time - last_daily))
                hours, remainder = divmod(remaining, 3600)
                minutes, _ = divmod(remainder, 60)
                await ctx.send(f"⏳ You have already claimed your daily reward! Try again in **{hours}h {minutes}m**.", ephemeral=True)
                return

            await db.execute('''
                INSERT INTO economy (user_id, wallet, last_daily) VALUES (?, ?, ?)
                ON CONFLICT(user_id) DO UPDATE SET wallet = wallet + ?, last_daily = ?
            ''', (user_id, reward, current_time, reward, current_time))
            await db.commit()

        await ctx.send(f"🎉 You claimed your daily reward of **🪙 {reward} Coins**!")
        
    @commands.hybrid_command(name="pay", description="Give coins to another member")
    async def pay(self, ctx: commands.Context, member: discord.Member, amount: int):
        if amount <= 0: return await ctx.send("❌ You must send a positive amount.", ephemeral=True)
        if member.bot or member.id == ctx.author.id: return await ctx.send("❌ You can't send coins to yourself or bots.", ephemeral=True)

        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT wallet FROM economy WHERE user_id = ?', (ctx.author.id,)) as cursor:
                result = await cursor.fetchone()
            
            balance = result[0] if result else 0
            if balance < amount: return await ctx.send(f"❌ You don't have enough coins! You only have **🪙 {balance}**.", ephemeral=True)
                
            await db.execute('UPDATE economy SET wallet = wallet - ? WHERE user_id = ?', (amount, ctx.author.id))
            await db.execute('''
                INSERT INTO economy (user_id, wallet) VALUES (?, ?)
                ON CONFLICT(user_id) DO UPDATE SET wallet = wallet + ?
            ''', (member.id, amount, amount))
            await db.commit()
            
        await ctx.send(f"💸 You successfully sent **🪙 {amount} Coins** to {member.mention}!")

    # --- NEW SHOP COMMANDS ---
    @commands.hybrid_command(name="shop", description="View the server shop")
    async def shop(self, ctx: commands.Context):
        embed = discord.Embed(title="🛒 Yezdi Shop", description="Use `/buy <item_id>` to purchase.", color=discord.Color.purple())
        
        for item_id, data in self.shop_items.items():
            item_type = "🏷️ Role" if data["type"] == "role" else "🎒 Item"
            embed.add_field(
                name=f"{data['emoji']} {data['name']} (`{item_id}`)", 
                value=f"**Cost:** 🪙 {data['price']} Coins\n**Type:** {item_type}\n*{data['desc']}*", 
                inline=False
            )
        
        await ctx.send(embed=embed)

    @commands.hybrid_command(name="buy", description="Buy an item or role from the shop")
    async def buy(self, ctx: commands.Context, item_id: str):
        item_id = item_id.lower()
        if item_id not in self.shop_items:
            await ctx.send("❌ That item doesn't exist! Use `/shop` to see what's available.", ephemeral=True)
            return

        item = self.shop_items[item_id]
        user_id = ctx.author.id

        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT wallet FROM economy WHERE user_id = ?', (user_id,)) as cursor:
                result = await cursor.fetchone()
            
            balance = result[0] if result else 0
            if balance < item["price"]:
                await ctx.send(f"❌ You don't have enough coins! This costs **🪙 {item['price']}**, but you have **🪙 {balance}**.", ephemeral=True)
                return

            # If it's a Role
            if item["type"] == "role":
                role = ctx.guild.get_role(item["role_id"])
                if not role:
                    return await ctx.send("❌ Error: Shop role not found in server settings.", ephemeral=True)
                if role in ctx.author.roles:
                    return await ctx.send("❌ You already own this role!", ephemeral=True)
                
                try:
                    await ctx.author.add_roles(role)
                except discord.errors.Forbidden:
                    return await ctx.send("❌ I lack permissions to give out this role. Ensure my bot role is higher in the hierarchy!", ephemeral=True)

            # If it's an Item, add it to inventory
            elif item["type"] == "item":
                await db.execute('''
                    INSERT INTO inventory (user_id, item_id, quantity) VALUES (?, ?, 1)
                    ON CONFLICT(user_id, item_id) DO UPDATE SET quantity = quantity + 1
                ''', (user_id, item_id))

            # Deduct the cost
            await db.execute('UPDATE economy SET wallet = wallet - ? WHERE user_id = ?', (item["price"], user_id))
            await db.commit()

        await ctx.send(f"🛍️ Successfully purchased **{item['emoji']} {item['name']}** for **🪙 {item['price']} Coins**!")

    @commands.hybrid_command(name="inventory", description="Check your virtual items")
    async def inventory(self, ctx: commands.Context, member: discord.Member = None):
        member = member or ctx.author
        
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute('SELECT item_id, quantity FROM inventory WHERE user_id = ? AND quantity > 0', (member.id,)) as cursor:
                items = await cursor.fetchall()

        embed = discord.Embed(title=f"🎒 {member.display_name}'s Inventory", color=discord.Color.green())
        
        if not items:
            embed.description = "This inventory is completely empty."
        else:
            desc = ""
            for item_id, quantity in items:
                # Look up the emoji and name from the shop config
                if item_id in self.shop_items:
                    data = self.shop_items[item_id]
                    desc += f"{data['emoji']} **{data['name']}** — x{quantity}\n"
                else:
                    desc += f"📦 **{item_id}** — x{quantity}\n"
            embed.description = desc

        await ctx.send(embed=embed)

async def setup(bot):
    await bot.add_cog(Economy(bot))