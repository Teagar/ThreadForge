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
        await ctx.send("✏️ Qual será o nome base da thread? (ex: Turma)")
        nome_base = (await bot.wait_for("message", check=check)).content.strip()

        await ctx.send("📌 Pública ou Privada? (P/Privada, U/Pública)")
        tipo_msg = await bot.wait_for("message", check=check)
        tipo_thread = discord.ChannelType.private_thread if tipo_msg.content.lower() == "p" else discord.ChannelType.public_thread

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

        await ctx.send("🔢 Quantas threads por canal?")
        quantidade = int((await bot.wait_for("message", check=check)).content)

        threads_info = []

        for i in range(1, quantidade + 1):
            nome_thread = f"{nome_base}-{i:02d}"
            cargos_thread = []

            while True:
                await ctx.send(
                    f"👥 Para a thread {nome_thread}, digite cargos separados por espaço ou mencione com @.\n"
                    "Digite `S` para pular e não adicionar cargos nesta thread."
                )
                msg_cargos = await bot.wait_for("message", check=check)

                if msg_cargos.role_mentions:
                    cargos_thread.extend(msg_cargos.role_mentions)

                for nome in msg_cargos.content.split():
                    if nome.lower() not in ("s", "n"):
                        r = discord.utils.find(lambda r: r.name.lower() == nome.lower(), ctx.guild.roles)
                        if r:
                            if r not in cargos_thread:
                                cargos_thread.append(r)
                        else:
                            await ctx.send(f"⚠️ Cargo `{nome}` não encontrado no servidor.")

                if msg_cargos.content.lower() == "s" or cargos_thread:
                    break

            threads_info.append({"nome": nome_thread, "cargos": cargos_thread})

        await ctx.send("✅ Informações coletadas! Criando threads...")

        for thread_data in threads_info:
            nome_thread = thread_data["nome"]
            cargos = thread_data["cargos"]

            for canal in canais:
                try:
                    thread = await canal.create_thread(name=nome_thread, type=tipo_thread)
                    print(f"[DEBUG] Thread criada: {thread.name} no canal {canal.name}")
                    await asyncio.sleep(1)

                    if cargos:
                        membros = []
                        for cargo in cargos:
                            membros.extend(cargo.members)
                        membros = list(set(membros))

                        if tipo_thread == discord.ChannelType.private_thread:
                            for membro in membros:
                                try:
                                    await thread.add_user(membro)
                                    await asyncio.sleep(0.5)
                                except discord.Forbidden:
                                    print(f"[WARN] Sem permissão para adicionar {membro} à thread {thread.name}")

                        mentions = " ".join(c.mention for c in cargos)
                        await thread.send(f"{mentions} A thread {nome_thread} foi criada!")
                    else:
                        await thread.send(f"A thread {nome_thread} foi criada!")

                    await asyncio.sleep(1)

                except discord.Forbidden:
                    await ctx.send(f"❌ Sem permissão para criar thread no canal {canal.name}")
                except Exception as e:
                    await ctx.send(f"❌ Erro ao criar thread no canal {canal.name}: {e}")
                    print(f"[ERROR] {e}")

        await ctx.send("✅ Todas as threads foram criadas com sucesso!")

    except Exception as e:
        await ctx.send(f"❌ Ocorreu um erro: {e}")
        print(f"[ERROR] {e}")

@bot.command()
@commands.has_permissions(manage_threads=True)
async def deletar_threads(ctx):
    def check(m):
        return m.author == ctx.author and m.channel == ctx.channel

    try:
        await ctx.send("📌 Mencione os canais ou digite nomes separados por espaço para deletar todas as threads:")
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

        threads_para_deletar = []
        for canal in canais:
            threads = [t for t in canal.threads if t.type in (discord.ChannelType.public_thread, discord.ChannelType.private_thread)]
            threads_para_deletar.extend(threads)

        if not threads_para_deletar:
            await ctx.send("✅ Não há threads para deletar nos canais selecionados.")
            return

        preview_msg = "⚠️ As seguintes threads serão deletadas:\n"
        count = 0
        for thread in threads_para_deletar:
            linha = f"- {thread.name} (Canal: {thread.parent.name if thread.parent else 'Sem canal'})\n"
            if len(preview_msg) + len(linha) > 1900:
                await ctx.send(preview_msg)
                preview_msg = ""
            preview_msg += linha
            count += 1
        if preview_msg:
            await ctx.send(preview_msg)

        await ctx.send(f"Total de threads listadas: {count}\nDigite `CONFIRMAR` para deletar todas ou qualquer outra coisa para cancelar.")

        confirm_msg = await bot.wait_for("message", check=check)
        if confirm_msg.content.strip().lower() != "confirmar":
            await ctx.send("❌ Exclusão cancelada.")
            return

        total_deletadas = 0
        nao_deletadas = []

        for thread in threads_para_deletar:
            try:
                await thread.delete()
                print(f"[DEBUG] Thread deletada: {thread.name}")
                total_deletadas += 1
                await asyncio.sleep(1)
            except discord.Forbidden:
                print(f"[WARN] Sem permissão para deletar a thread: {thread.name}")
                nao_deletadas.append(thread.name)
            except Exception as e:
                print(f"[ERROR] Erro ao deletar thread {thread.name}: {e}")
                nao_deletadas.append(thread.name)

        msg_resultado = f"✅ Threads deletadas com sucesso: {total_deletadas}"
        if nao_deletadas:
            msg_resultado += f"\n⚠️ Threads que não puderam ser deletadas: {', '.join(nao_deletadas)}"

        await ctx.send(msg_resultado)

    except Exception as e:
        await ctx.send(f"❌ Ocorreu um erro inesperado: {e}")
        print(f"[ERROR] {e}")

@bot.command()
@commands.has_permissions(send_messages=True, manage_messages=True)
async def ping_threads(ctx):
    """
    Ping os cargos associados a threads específicas, agrupando threads com o mesmo nome.
    """
    def check(m):
        return m.author == ctx.author and m.channel == ctx.channel

    try:
        todas_threads = []
        for canal in ctx.guild.text_channels:
            for thread in canal.threads:
                if not thread.archived:
                    todas_threads.append(thread)

        if not todas_threads:
            await ctx.send("❌ Não há threads ativas no servidor.")
            return

        threads_por_nome = {}
        for thread in todas_threads:
            if thread.name not in threads_por_nome:
                threads_por_nome[thread.name] = []
            threads_por_nome[thread.name].append(thread)

        nomes_threads = list(threads_por_nome.keys())

        lista_msg = "📋 Threads disponíveis:\n"
        for idx, nome in enumerate(nomes_threads, start=1):
            canais = ", ".join(t.parent.name if t.parent else "Sem canal" for t in threads_por_nome[nome])
            lista_msg += f"{idx}. {nome} (Canais: {canais})\n"
            if len(lista_msg) > 1900:
                await ctx.send(lista_msg)
                lista_msg = ""
        if lista_msg:
            await ctx.send(lista_msg)

        await ctx.send("Digite os números das threads que deseja pingar, separados por espaço (ex: 1 3 5):")
        msg_threads = await bot.wait_for("message", check=check)
        numeros = msg_threads.content.split()
        threads_selecionadas = []

        for num in numeros:
            if num.isdigit():
                idx = int(num) - 1
                if 0 <= idx < len(nomes_threads):
                    threads_selecionadas.extend(threads_por_nome[nomes_threads[idx]])
                else:
                    print(f"[DEBUG] Número fora do intervalo: {num}")
            else:
                print(f"[DEBUG] Entrada inválida: {num}")

        if not threads_selecionadas:
            await ctx.send("❌ Nenhuma thread válida selecionada.")
            return

        total = 0
        for thread in threads_selecionadas:
            try:
                cargos = []
                async for msg in thread.history(limit=20):
                    for role in msg.role_mentions:
                        if role not in cargos:
                            cargos.append(role)
                    if cargos:
                        break

                if cargos:
                    mention_text = " ".join(role.mention for role in cargos)
                    print(f"[DEBUG] Mencionando cargos na thread {thread.name}: {[r.name for r in cargos]}")
                else:
                    mention_text = f"A thread {thread.name} foi criada!"
                    print(f"[DEBUG] Nenhum cargo encontrado para {thread.name}")

                msg = await thread.send(mention_text)
                await msg.delete(delay=1)
                total += 1

            except discord.Forbidden:
                await ctx.send(f"❌ Sem permissão para enviar mensagem na thread {thread.name}")
                print(f"[WARN] Sem permissão para enviar mensagem na thread {thread.name}")
            except Exception as e:
                await ctx.send(f"❌ Erro ao enviar ping na thread {thread.name}")
                print(f"[ERROR] {e}")

        print(f"[DEBUG] Ping enviado em {total} threads selecionadas.")
        await ctx.send(f"✅ Ping enviado e apagado em {total} threads!")

    except Exception as e:
        await ctx.send(f"❌ Ocorreu um erro inesperado: {e}")
        print(f"[ERROR] {e}")

bot.run(TOKEN)
