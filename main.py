import discord
from discord.ext import commands, tasks
# import logging
from dotenv import load_dotenv
import os
import aiohttp

load_dotenv()
token = os.getenv('TOKEN')

# handler = logging.FileHandler(filename='discord.log', encoding='utf-8', mode='w')
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)
clans = dict()
queue = dict()

@tasks.loop(seconds=5)
async def watch_api():
    global queue
    channel = bot.get_channel(int(os.getenv('CHANNEL_ID')))

    for clan, trops in queue.items():
        clans[clan] = trops
    queue = dict()

    for clan, trops in clans.items():
        url = f"https://stats.jartexnetwork.com/api/clans/{clan}"
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(url) as response:
                    if response.status == 404:
                        clans.pop(clan)
                        await channel.send(f"{clan} removed")
                        return

                    response.raise_for_status()
                    data = await response.json()
                    newTrops = data['currentTrophies']

                    if newTrops != trops:
                        clans[clan] = data['currentTrophies']

                        if trops > newTrops:
                            embed = discord.Embed(
                                color=discord.Color.red()
                            )

                            embed.add_field(
                                name="Clan",
                                value=clan,
                                inline=True
                            )

                            embed.add_field(
                                name="Trophies Lost",
                                value=f"-{trops - newTrops}",
                                inline=True
                            )
                            await channel.send(embed=embed)
                        else:
                            embed = discord.Embed(
                                color=discord.Color.green()
                            )

                            embed.add_field(
                                name="Clan",
                                value=clan,
                                inline=True
                            )

                            embed.add_field(
                                name="Trophies Won",
                                value=f"{newTrops - trops}",
                                inline=True
                            )
                            await channel.send(embed=embed)

            except aiohttp.ClientError as e:
                await channel.send("API is not working.")
                print(e)

def initialize_clans():
    for val in ['Late','Crypt', 'Decals', 'S1LENT']:
        clans[val] = 0

@bot.event
async def on_ready():
    print(f"The bot is active, {bot.user.name}")
    initialize_clans()
    watch_api.start()

@bot.command()
async def add(ctx, *, text):
    url = f"https://stats.jartexnetwork.com/api/clans/{text}"

    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url) as response:
                if response.status == 404:
                    await ctx.send("Clan does not exit")
                    return

                response.raise_for_status()
                data = await response.json()

                if str(data['name']) in clans or str(data['name']) in queue:
                    await ctx.send("Clan already added")
                    return 
                
                queue[data['name']] = data['currentTrophies']
                await ctx.send(f"{data['name']} added\n")

        except aiohttp.ClientError as e:
            await ctx.send("API error")
            print(e)

@bot.command()
async def remove(ctx, *, text):
    if text in clans:
        clans.pop(text)
        await ctx.send(f"{text} removed")
    else:
        await ctx.send("Clan is not part of the current list")

@bot.command()
async def active(ctx):
    if not clans:
        await ctx.send("No clans here")
        return

    embed = discord.Embed(
        title="🏆 Tracking Clans",
        color=discord.Color.blue()
    )

    clan_names = ""
    trophy_values = ""

    for clan, trophies in clans.items():
        clan_names += f"**{clan}**\n"
        trophy_values += f"{trophies}\n"

    embed.add_field(name="Clan", value=clan_names, inline=True)
    embed.add_field(name="Trophies", value=trophy_values, inline=True)

    await ctx.send(embed=embed)


# bot.run(token, log_handler=handler, log_level=logging.DEBUG)
bot.run(token)