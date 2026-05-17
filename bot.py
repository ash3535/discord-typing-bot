import discord
from discord.ext import commands
import os

TOKEN = os.getenv("TOKEN")

intents = discord.Intents.default()
intents.typing = True
intents.messages = True
intents.guilds = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# Store locked channels
locked_channels = {}

# Bot pause state
bot_paused = False

# CHANNEL IDs where the bot should work
ALLOWED_CHANNELS = [
    1505230140911911073,
    1505474357152059433
]


@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")


# ---------------- PAUSE COMMAND ----------------

@bot.command()
@commands.has_permissions(manage_messages=True)
async def pause(ctx):

    global bot_paused

    bot_paused = True

    await ctx.send("⏸️ Typing lock system paused.")


# ---------------- RESUME COMMAND ----------------

@bot.command()
@commands.has_permissions(manage_messages=True)
async def resume(ctx):

    global bot_paused

    bot_paused = False

    await ctx.send("▶️ Typing lock system resumed.")


# ---------------- TYPING EVENT ----------------

@bot.event
async def on_typing(channel, user, when):

    global bot_paused

    # If paused, do nothing
    if bot_paused:
        return

    # Ignore bots
    if user.bot:
        return

    # Only work in selected channels
    if channel.id not in ALLOWED_CHANNELS:
        return

    # If already locked, do nothing
    if channel.id in locked_channels:
        return

    try:

        # Save who is typing
        locked_channels[channel.id] = user.id

        # Lock channel for everyone
        overwrite = channel.overwrites_for(channel.guild.default_role)
        overwrite.send_messages = False

        await channel.set_permissions(
            channel.guild.default_role,
            overwrite=overwrite
        )

        # Allow only typing user to send messages
        user_overwrite = channel.overwrites_for(user)
        user_overwrite.send_messages = True

        await channel.set_permissions(
            user,
            overwrite=user_overwrite
        )

        await channel.send(
            f"🔒 {user.mention} is typing... others cannot send messages."
        )

    except Exception as e:
        print("Typing Error:", e)


# ---------------- MESSAGE EVENT ----------------

@bot.event
async def on_message(message):

    # Ignore bots
    if message.author.bot:
        return

    # Process commands first
    await bot.process_commands(message)

    global bot_paused

    # If paused, do nothing
    if bot_paused:
        return

    # Only work in selected channels
    if message.channel.id not in ALLOWED_CHANNELS:
        return

    channel = message.channel

    # Check if channel is locked
    if channel.id in locked_channels:

        typing_user_id = locked_channels[channel.id]

        # If correct user sends message
        if message.author.id == typing_user_id:

            try:

                # Unlock channel
                overwrite = channel.overwrites_for(
                    channel.guild.default_role
                )

                overwrite.send_messages = None

                await channel.set_permissions(
                    channel.guild.default_role,
                    overwrite=overwrite
                )

                # Remove temporary user permission
                user_overwrite = channel.overwrites_for(message.author)

                user_overwrite.send_messages = None

                await channel.set_permissions(
                    message.author,
                    overwrite=user_overwrite
                )

                # Remove lock record
                del locked_channels[channel.id]

                await channel.send("🔓 Channel unlocked.")

            except Exception as e:
                print("Unlock Error:", e)


bot.run(TOKEN)