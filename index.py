import os
import asyncio
from dotenv import load_dotenv
import discord
from discord.ext import commands

load_dotenv()
TOKEN = os.getenv("TOKEN")

intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"🤖 Bot conectado como {bot.user}")

@bot.command()
@commands.has_permissions(manage_threads=True)
async def criar_threads(ctx):
    def check(m):
        return m.author == ctx.author and m.channel == ctx.channel

    try:
        # Nome base da thread
        await ctx.send("✏️ Qual será o nome base da thread? (ex: Turma)")
        nome_base_msg = await bot.wait_for("message", check=check)
        nome_base = nome_base_msg.content.strip()

        # Tipo de thread
        await ctx.send("📌 Pública ou Privada? (P/Privada, U/Pública)")
        tipo_msg = await bot.wait_for("message", check=check)
        tipo_thread = discord.ChannelType.private_thread if tipo_msg.content.lower() == "p" else discord.ChannelType.public_thread

        # Seleção de canais
        await ctx.send("📌 Mencione os canais ou digite nomes separados por espaço:")
        canais_msg = await bot.wait_for("message", check=check)
        canais = []

        if canais_msg.channel_mentions:
            canais.extend(canais_msg.channel_mentions)

        for nome in canais_msg.content.split():
            ch = discord.utils.find(lambda c: c.name.lower() == nome.lower(), ctx.guild.channels)
            if ch and ch not in canais:
                canais.append(ch)

        if not canais:
            await ctx.send("❌ Nenhum canal válido encontrado.")
            return

        # Quantidade de threads
        await ctx.send("🔢 Quantas threads por canal?")
        qtd_msg = await bot.wait_for("message", check=check)
        quantidade = int(qtd_msg.content)

        # Perguntar cargos por thread
        threads_info = []

        for i in range(1, quantidade + 1):
            nome_thread = f"{nome_base}-{i:02d}"

            await ctx.send(f"👥 Para a thread {nome_thread}, digite cargos separados por espaço ou mencione com @\n"
                           "ou apenas S para digitar na próxima pergunta:")

            cargos_msg = await bot.wait_for("message", check=check)
            cargos = []

            # Captura menções de cargos
            if cargos_msg.role_mentions:
                cargos.extend(cargos_msg.role_mentions)

            # Captura cargos digitados
            for nome in cargos_msg.content.split():
                if nome.lower() not in ("s", "n"):
                    r = discord.utils.find(lambda r: r.name.lower() == nome.lower(), ctx.guild.roles)
                    if r and r not in cargos:
                        cargos.append(r)

            # Se respondeu "S" e não colocou cargos, pergunta novamente
            if not cargos and cargos_msg.content.lower() == "s":
                await ctx.send("🏷️ Digite os cargos separados por espaço ou mencione eles com @:")
                msg_cargos = await bot.wait_for("message", check=check)

                if msg_cargos.role_mentions:
                    cargos.extend(msg_cargos.role_mentions)

                for nome in msg_cargos.content.split():
                    r = discord.utils.find(lambda r: r.name.lower() == nome.lower(), ctx.guild.roles)
                    if r and r not in cargos:
                        cargos.append(r)

            # Salvar informações da thread
            threads_info.append({
                "nome": nome_thread,
                "cargos": cargos
            })

        await ctx.send("✅ Informações coletadas! Começando a criar as threads no Discord...")

        # --- Criação das threads ---
        for thread_data in threads_info:
            nome_thread = thread_data["nome"]
            cargos = thread_data["cargos"]

            for canal in canais:
                thread = await canal.create_thread(name=nome_thread, type=tipo_thread)
                print(f"[DEBUG] Thread criada: {thread.name} no canal {canal.name}")

                await asyncio.sleep(1)  # Delay anti-rate-limit

                if cargos:
                    if tipo_thread == discord.ChannelType.public_thread:
                        mentions = " ".join(c.mention for c in cargos)
                        await thread.send(f"{mentions} A thread {nome_thread} foi criada!")
                    else:
                        # Thread privada: adiciona membros
                        membros = []
                        for cargo in cargos:
                            membros.extend(cargo.members)
                        for membro in set(membros):
                            await thread.add_user(membro)
                            await asyncio.sleep(0.5)
                        await thread.send(f"A thread {nome_thread} foi criada para os cargos selecionados!")

                await asyncio.sleep(1)  # Delay entre threads

        await ctx.send("✅ Todas as threads foram criadas com sucesso!")

    except Exception as e:
        await ctx.send(f"❌ Ocorreu um erro: {e}")
        print(f"[ERROR] {e}")

bot.run(TOKEN)
