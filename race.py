import discord
from discord.ext import commands
import random
import asyncio

intents = discord.Intents.default()
intents.messages = True
intents.reactions = True
intents.guilds = True
intents.message_content = True
intents.members = True

# AI 설정 변수
ai_enabled = False
ai_id = 9999999999  # AI 고유 ID (실제 유저 ID와 중복되지 않는 값)
ai_name = "AI"  # 기본 AI 이름
ai_emoji = "🤖"  # 기본 AI 이모지

bot = commands.Bot(command_prefix="!", intents=intents)
race_games = {}
player_records = {}
user_names = {}


@bot.event
async def on_ready():
    print(f"✅ 봇 로그인 완료! 이름: {bot.user}")


@bot.command()
async def 명령어(ctx):
    commands_list = """
    **🏁 세피아 레이싱 봇 명령어 목록 🏁**

    **!소개** - 게임 소개 및 규칙 안내  
    **!레이싱** - 새 레이싱 게임 시작  
    **!참가 [이름] [이모지]** - 레이스 참가, 이름과 이모지 커스텀 가능 (기본: 본인 닉네임, 🏎️)  
    **!ai참가 [이름] [이모지]** - AI 참가자 추가 (기본 이름: AI, 이모지: 🤖)  
    **!ai취소** - AI 참가자 취소  
    **!주사위** - 주사위 굴려서 전진 (게임 시작 후 사용 가능)
    **!랭킹 [이름]** - 해당 이름 참가자의 경기 기록 조회  
    **!명령어** - 사용 가능한 명령어 목록 확인
    """
    await ctx.send(commands_list)


@bot.command()
async def 소개(ctx):
    await ctx.send("🏁 세피아 레이싱을 소개합니다!\n"
                   "**1. 게임 시작**\n"
                   "참가자는 최소 2명부터 참여 가능합니다.(ai포함)\n"
                   "게임 시작 전, 참여 캐릭터가 사용할 이모티콘을 선택합니다.\n\n"
                   "게임의 트랙 길이는 다음과 같습니다:\n\n"
                   "2인 플레이: 트랙 길이 15칸\n"
                   " 🏁▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️ 🚥\n"
                   "2인 이상: 트랙 길이 20칸\n"
                   "🏁▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️▫️ 🚥\n\n"
                   "**2. 게임 진행**\n"
                   "게임은 총 10턴을 기준으로 진행됩니다. (단, 트랙 끝에 한 캐릭터가 도달하면 즉시 종료)\n"
                   "매 턴마다 각 캐릭터는 주사위(1d6)를 굴려 나온 수만큼 전진합니다.\n\n"
                   "**3. 우승 조건**\n"
                   "먼저 트랙 끝에 도달한 차가 우승합니다.\n"
                   "10턴 종료 시 가장 멀리 간 참가자가 우승합니다.\n\n"
                   "게임을 준비하려면 `!레이싱` 명령어를 입력해주세요!")


@bot.command()
async def ai참가(ctx, 이름: str = "AI", 이모지: str = "🤖"):
    global ai_enabled, ai_name, ai_emoji
    if ai_enabled:
        await ctx.send("AI선수는 이미 몸을 풀고 있습니다.")
    else:
        ai_enabled = True
        ai_name = 이름
        ai_emoji = 이모지
        await ctx.send(f"{ai_emoji} **{ai_name}**(AI)선수가 참가합니다!")


@bot.command()
async def ai취소(ctx):
    global ai_enabled
    if not ai_enabled:
        await ctx.send("AI선수는 트랙 바깥에 있습니다.")
    else:
        ai_enabled = False
        await ctx.send("AI선수가 트랙에서 내려갔습니다.")


@bot.command()
async def 레이싱(ctx):
    channel_id = ctx.channel.id
    if channel_id in race_games:
        await ctx.send("이미 진행 중인 게임이 있어요!")
        return

    # 게임 데이터 초기화
    game_data = {
        "players": {},  # user_id: {"name": str, "emoji": str, "records": list}
        "positions": {},  # user_id: 위치
        "emojis": [],
        "track_length": 20,
        "max_turns": 10,
        "current_turn": 1,
        "turn_data": {},  # user_id: 주사위 굴림 여부
        "order": [],
        "ai_user": None
    }
    race_games[channel_id] = game_data

    # 참가 모집 메시지 + 리액션 (유저 직접 참가 명령어 !참가 사용 유도)
    msg = await ctx.send("**✅ 참가하려면 `!참가 이름 이모지` 명령어를 사용하세요!**\n"
                         "참가 예시: `!참가 세피아 🏎️`\n"
                         "AI 참가자는 `!ai참가 이름 이모지`를 사용하세요.\n"
                         "🏁을 눌러 게임을 시작합니다!")
    await msg.add_reaction("🏁")

    def check_reaction(reaction, user):
        return (reaction.message.id == msg.id and str(reaction.emoji) == "🏁"
                and not user.bot)

    try:
        while True:
            reaction, user = await bot.wait_for("reaction_add",
                                                timeout=60.0,
                                                check=check_reaction)
            if str(reaction.emoji) == "🏁":
                if len(game_data["players"]) < 1:
                    await ctx.send("적어도 한 명의 플레이어가 필요해요. 참가해주세요!")
                else:
                    break
    except asyncio.TimeoutError:
        del race_games[channel_id]
        await ctx.send("시간 초과로 게임이 취소되었습니다.")
        return

    # AI 참가 자동 등록
    if ai_enabled:
        game_data["players"][ai_id] = {
            "name": ai_name,
            "emoji": ai_emoji,
            "records": []
        }
        game_data["positions"][ai_id] = 0
        game_data["turn_data"][ai_id] = False
        game_data["ai_user"] = ai_id
        await ctx.send(f"{ai_emoji} **{ai_name}**(AI)가 자동 등록되었습니다.")

    # 2인일 때 트랙 길이 15로 단축
    if len(game_data["players"]) == 2:
        game_data["track_length"] = 15

    game_data["order"] = list(game_data["players"].keys())
    await ctx.send("🚦 **게임을 시작합니다!** 각 턴마다 `!주사위`를 입력해주세요!")


@bot.command()
async def 참가(ctx, 이름: str = None, 이모지: str = "🏎️"):
    channel_id = ctx.channel.id
    user_id = ctx.author.id

    if channel_id not in race_games:
        await ctx.send("진행 중인 게임이 없습니다. 먼저 !레이싱 으로 게임을 시작하세요.")
        return

    game_data = race_games[channel_id]

    if user_id in game_data["players"]:
        await ctx.send("이미 참가하셨습니다!")
        return

    이름 = 이름 or ctx.author.display_name
    # 중복된 이모지 방지
    used_emojis = {pdata["emoji"] for pdata in game_data["players"].values()}
    if 이모지 in used_emojis:
        await ctx.send("이미 사용 중인 이모지입니다. 다른 이모지를 사용해주세요.")
        return

    game_data["players"][user_id] = {"name": 이름, "emoji": 이모지, "records": []}
    game_data["positions"][user_id] = 0
    game_data["turn_data"][user_id] = False
    user_names[user_id] = 이름

    await ctx.send(f"{ctx.author.mention} 님이 '{이름}'({이모지}) 이름으로 참가했습니다!")

    @bot.command()
    async def 주사위(ctx):
        channel_id = ctx.channel.id
        user_id = ctx.author.id

        if channel_id not in race_games:
            await ctx.send("진행 중인 게임이 없습니다.")
            return

        game_data = race_games[channel_id]
        if user_id not in game_data["players"]:
            await ctx.send("당신은 이 게임에 참가하지 않았습니다.")
            return
        if game_data["turn_data"].get(user_id):
            await ctx.send("이미 주사위를 굴리셨습니다!")
            return

        dice = random.randint(1, 6)
        game_data["positions"][user_id] += dice
        game_data["turn_data"][user_id] = True

        emoji = game_data["players"][user_id]["emoji"]
        name = game_data["players"][user_id]["name"]
        pos = min(game_data["positions"][user_id],
                  game_data["track_length"] - 1)

        # 트랙 표시 (오른쪽 출발, 왼쪽 도착)
        empty_left = game_data["track_length"] - 1 - pos
        empty_right = pos
        track = "▫️" * empty_left + emoji + "▫️" * empty_right
        track = f"🏁 {track} 🚥"

        await ctx.send(f"\n🎲 {name}({emoji}) 님의 주사위: {dice}\n{track}")

        # AI 자동 굴림
        ai_user = game_data.get("ai_user")
        if ai_enabled and ai_user and not game_data["turn_data"].get(
                ai_user, True):
            await asyncio.sleep(1)
            ai_dice = random.randint(1, 6)
            game_data["positions"][ai_user] += ai_dice
            game_data["turn_data"][ai_user] = True

            ai_pos = min(game_data["positions"][ai_user],
                         game_data["track_length"] - 1)
            left_ai = game_data["track_length"] - 1 - ai_pos
            right_ai = ai_pos
            ai_track = "▫️" * left_ai + ai_emoji + "▫️" * right_ai
            ai_track = f"🏁 {ai_track} 🚥"

            await ctx.send(
                f"\n🤖 {ai_name}({ai_emoji}) 주사위: {ai_dice}\n{ai_track}")

        # 턴 종료 및 우승/순위 처리
        if all(game_data["turn_data"].values()):
            game_data["current_turn"] += 1

            def save_records():
                for uid2, pdata in game_data["players"].items():
                    if "records" not in pdata:
                        pdata["records"] = []
                    rank = sorted(game_data["positions"].items(),
                                  key=lambda x: x[1],
                                  reverse=True).index(
                                      (uid2, game_data["positions"][uid2])) + 1
                    pdata["records"].append(rank)
                    if uid2 not in player_records:
                        player_records[uid2] = []
                    player_records[uid2].append(rank)

            # 결승선 통과 체크
            for uid, p in game_data["positions"].items():
                if p >= game_data["track_length"]:
                    winner_data = game_data["players"][uid]
                    winner = winner_data["name"]
                    winner_e = winner_data["emoji"]

                    await ctx.send(
                        f"🏆 {winner}({winner_e}) 님이 결승선을 통과하여 우승했습니다!")

                    save_records()
                    await show_leaderboard(ctx, game_data)
                    del race_games[channel_id]
                    return

            # 최대 턴 도달 시
            if game_data["current_turn"] > game_data["max_turns"]:
                max_pos = max(game_data["positions"].values())
                winners = [
                    uid for uid, pos in game_data["positions"].items()
                    if pos == max_pos
                ]
                if len(winners) == 1:
                    uid = winners[0]
                    winner_data = game_data["players"][uid]
                    winner = winner_data["name"]
                    winner_e = winner_data["emoji"]
                    await ctx.send(f"\n🏁 10턴 종료! 우승자: {winner}({winner_e}) 🎉")
                else:
                    names = ", ".join(game_data["players"][uid]["name"]
                                      for uid in winners)
                    await ctx.send(f"\n🤝 10턴 종료! 공동 우승: {names}")

                save_records()
                await show_leaderboard(ctx, game_data)
                del race_games[channel_id]
            else:
                # 다음 턴 준비
                game_data["turn_data"] = {
                    uid: False
                    for uid in game_data["players"]
                }
                await ctx.send(
                    f"\n🎲 **{game_data['current_turn']}턴 시작!** `!주사위`를 입력해주세요!"
                )

    async def show_leaderboard(ctx, game_data):
        sorted_players = sorted(game_data["positions"].items(),
                                key=lambda x: x[1],
                                reverse=True)
        board = "**📊 최종 순위 전광판 📊**"
        for idx, (uid, pos) in enumerate(sorted_players, 1):
            pdata = game_data["players"][uid]
            name = pdata["name"]
            emoji = pdata["emoji"]
            board += f"\n{idx}. {name} {emoji} - {pos}칸 이동"
        await ctx.send(board)
        await ctx.send("\n🏁레이싱이 종료되었습니다! 안녕히 가십시오!🤝")


@bot.command()
async def 랭킹(ctx, *, 이름: str):
    # 이름 -> user_id 찾기
    found_id = None
    for uid, cname in user_names.items():
        if cname == 이름:
            found_id = uid
            break

    if not found_id:
        await ctx.send(f"'{이름}' 님의 기록을 찾을 수 없습니다.")
        return

    records = player_records.get(found_id)
    if not records:
        await ctx.send(f"'{이름}' 님은 아직 레이싱에 참가한 기록이 없습니다.")
        return

    msg = f"📊 '{이름}' 님의 경기 기록:\n"
    for i, rank in enumerate(records, 1):
        msg += f"{i}번째 경기: {rank}위\n"
    await ctx.send(msg)


bot.run('MTQwMzA0MjQxNDM0Mzc1Mzg0OQ.GDQ4fZ.6Ksg4bQ-XxbTYfqA-RiM0DqkZdEuOwD6mk3B3A')
