"""Bot de memórias — app de USUÁRIO do Discord (não funciona em servidores).

Uso:  DISCORD_TOKEN=seu_token python bot_memorias.py        (pip install discord.py)
      python bot_memorias.py --check                        (testa a leitura do index.html)

No Developer Portal: Installation -> desmarque "Guild Install", deixe só "User Install".
Quem usa /memorias recebe, na própria DM:
  - se já conversou com você (usuário listado na aba DM do site): a conversa DELE + a despedida;
  - senão: só a despedida geral. Conversa de outra pessoa nunca é enviada.
"""
import json, os, re, sys, random
from pathlib import Path

HTML = Path(__file__).with_name("index.html")
DESPEDIDA = ("foi muito bom conversar com você {name} mesmo que eu saia do discord "
             "por um tempo nunca vou esquecer das suas msgs")
MAX_MSGS = 20  # shortcut: só as últimas 20 msgs de cada conversa, p/ não floodar a DM


def carregar():
    """Lê a aba DM do index.html -> {usuario_minusculo: (titulo, [msgs])}."""
    txt = HTML.read_text(encoding="utf-8")
    arr, _ = json.JSONDecoder().raw_decode(txt, txt.index('"DM": [') + len('"DM": '))
    convs, atual = {}, None
    for it in arr:
        if "sep" in it:
            titulo = it["sep"].removeprefix("Conversa com ")
            p = re.search(r"\(([^)]+)\)$", titulo)
            chave = (p.group(1) if p else titulo).lower()
            atual = convs[chave] = (titulo, [])
        else:
            atual[1].append(it)
    return convs


def partes(texto, n=1900):
    return [texto[i:i + n] for i in range(0, len(texto), n)] or [""]


def montar(convs, user_name):
    """Textos (já fatiados) a enviar para esse usuário."""
    out = []
    achou = convs.get(user_name.lower())
    if achou:
        titulo, msgs = achou
        corpo = f"**Nossa conversa — {titulo}**\n" + "\n".join(
            f"[{m['data']}] **{m['autor']}**: {m['texto']}" for m in msgs[-MAX_MSGS:])
        out += partes(corpo)
    out.append(DESPEDIDA.format(name=user_name))
    return out


def run():
    import discord
    from discord import app_commands

    convs = carregar()
    client = discord.Client(intents=discord.Intents.none())
    tree = app_commands.CommandTree(client)

    @tree.command(name="memorias", description="Receba suas memórias comigo")
    @app_commands.allowed_installs(guilds=False, users=True)
    @app_commands.allowed_contexts(guilds=False, dms=True, private_channels=True)
    async def memorias(inter: discord.Interaction):
        textos = montar(convs, inter.user.name)
        await inter.response.send_message(textos[0])
        for t in textos[1:]:
            await inter.followup.send(t)

    @client.event
    async def on_guild_join(g):  # nunca fica em servidor
        await g.leave()

    @client.event
    async def on_ready():
        for g in client.guilds:
            await g.leave()
        await tree.sync()
        print("pronto:", client.user)

    client.run(os.environ["DISCORD_TOKEN"])


if __name__ == "__main__":
    if "--check" in sys.argv:
        c = carregar()
        assert len(c) >= 15 and "gosth6g" in c, c.keys()
        assert "Gosth" in montar(c, "gosth6g")[0] and "{" not in montar(c, "ninguem")[0]
        assert len(montar(c, "ninguem")) == 1  # desconhecido: só a despedida
        print("ok:", len(c), "conversas")
    else:
        run()
