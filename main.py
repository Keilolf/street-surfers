import os
import random
import sys

LARGURA = 800
ALTURA = 600
FAIXAS = [250, 400, 550]
META = 5000
VELOCIDADE_BASE = 440
OBSTACULOS = ["cone", "carro", "onibus", "policia", "bicicleta", "bandido"]
ALTURAS = {"cone": 36, "carro": 84, "onibus": 132, "policia": 84,
           "bicicleta": 64, "bandido": 60, "moeda": 20}
POSICAO_Y = 480


def nova_partida():
    return {"faixa": 1, "distancia": 0.0, "moedas": 0, "vidas": 3,
            "protecao": 0.0, "tempo": 0.0, "geracao": 0.0,
            "nivel": 1, "cenario": 0.0, "objetos": []}


def mover(jogo, direcao):
    jogo["faixa"] = max(0, min(2, jogo["faixa"] + direcao))


def gerar_objetos(jogo):
    chance = [0.75, 0.85, 0.90][jogo["nivel"] - 1]
    quantidade = 2 if random.random() < chance else 1
    ocupadas = random.sample([0, 1, 2], quantidade)
    livre = random.choice([f for f in range(3) if f not in ocupadas])
    for faixa in ocupadas:
        tipo = random.choice(OBSTACULOS)
        jogo["objetos"].append({"tipo": tipo, "faixa": faixa, "y": -72.0})
    for i in range(3):
        jogo["objetos"].append({"tipo": "moeda", "faixa": livre, "y": -72.0 - i * 30})


def atualizar(jogo, dt):
    sons = []
    nivel = 1
    if jogo["distancia"] >= 3000:
        nivel = 3
    elif jogo["distancia"] >= 1000:
        nivel = 2
    velocidade = [1, 1.25, 1.5][nivel - 1]
    jogo["tempo"] += dt
    jogo["distancia"] = min(META, jogo["distancia"] + (1000 + 2000 / 1.25 + 2000 / 1.5) / 300 * velocidade * dt)
    jogo["cenario"] = (jogo["cenario"] + VELOCIDADE_BASE * velocidade * dt) % ALTURA
    jogo["protecao"] = max(0, jogo["protecao"] - dt)
    jogo["geracao"] += dt
    intervalo = [0.75, 0.65, 0.55][nivel - 1]
    if jogo["geracao"] >= intervalo:
        jogo["geracao"] -= intervalo
        gerar_objetos(jogo)
    restantes = []
    for obj in jogo["objetos"]:
        obj["y"] += VELOCIDADE_BASE * velocidade * dt
        altura = ALTURAS[obj["tipo"]]
        colidiu = obj["faixa"] == jogo["faixa"] and abs(obj["y"] - POSICAO_Y) < (altura + 48) / 2
        if colidiu and obj["tipo"] == "moeda":
            jogo["moedas"] += 1
            sons.append("moeda")
        elif colidiu and jogo["protecao"] == 0:
            jogo["vidas"] -= 1
            jogo["protecao"] = 2.0
            sons.append("colisao")
        elif obj["y"] < ALTURA + 72:
            restantes.append(obj)
        if jogo["vidas"] == 0:
            break
    jogo["objetos"] = restantes
    if jogo["vidas"] == 0:
        return "derrota", sons
    if jogo["distancia"] >= META:
        return "vitoria", sons
    novo_nivel = 3 if jogo["distancia"] >= 3000 else 2 if jogo["distancia"] >= 1000 else 1
    if novo_nivel != jogo["nivel"]:
        jogo["nivel"] = novo_nivel
        sons.append("nivel")
    return "corrida", sons


def main():
    import pygame
    pygame.init()
    tela = pygame.display.set_mode((LARGURA, ALTURA))
    pygame.display.set_caption("Street Surfers")
    relogio = pygame.time.Clock()
    arquivo = sys.executable if getattr(sys, "frozen", False) else __file__
    pasta = os.path.join(os.path.dirname(os.path.abspath(arquivo)), "assets")
    imagens = {}
    for nome in ["cenario", "detetive1", "detetive2", "moeda"] + OBSTACULOS:
        imagens[nome] = pygame.image.load(os.path.join(pasta, "imagens", nome + ".png")).convert_alpha()
    fonte = pygame.font.SysFont("georgia,dejavuserif,timesnewroman", 23)
    pequena = pygame.font.SysFont("georgia,dejavuserif,timesnewroman", 18)
    grande = pygame.font.SysFont("georgia,dejavuserif,timesnewroman", 42)
    titulo = pygame.font.SysFont("georgia,dejavuserif,timesnewroman", 58)
    claro = (239, 229, 211)
    dourado = (244, 211, 94)
    escuro = (16, 23, 36)
    bege = (195, 164, 119)
    audio = pygame.mixer.get_init() is not None
    efeitos = {}
    if audio:
        for nome in ["moeda", "colisao", "vitoria", "derrota", "nivel"]:
            efeitos[nome] = pygame.mixer.Sound(os.path.join(pasta, "sons", nome + ".wav"))
            efeitos[nome].set_volume(0.6)
        musica = os.path.join(pasta, "sons", "musica.mp3")
        if not os.path.exists(musica):
            musica = os.path.join(pasta, "sons", "musica.wav")
        try:
            pygame.mixer.music.load(musica)
            pygame.mixer.music.set_volume(0.64)
            pygame.mixer.music.play(-1)
        except pygame.error:
            audio = False

    def texto(frase, x, y, letra=fonte, cor=claro):
        img = letra.render(frase, True, cor)
        tela.blit(img, img.get_rect(center=(x, y)))

    def botao(frase, y):
        area = pygame.Rect(270, y, 260, 44)
        cor = (224, 194, 144) if area.collidepoint(pygame.mouse.get_pos()) else bege
        pygame.draw.rect(tela, cor, area)
        pygame.draw.rect(tela, dourado, area, 2)
        texto(frase, 400, y + 22, fonte, escuro)
        return area

    def fundo(escurecer=False, deslocamento=0):
        y = int(deslocamento)
        tela.blit(imagens["cenario"], (0, y - ALTURA))
        tela.blit(imagens["cenario"], (0, y))
        if escurecer:
            camada = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
            camada.fill((10, 15, 25, 190))
            tela.blit(camada, (0, 0))

    def desenhar_corrida(jogo):
        fundo(False, jogo["cenario"])
        for obj in jogo["objetos"]:
            img = imagens[obj["tipo"]]
            tela.blit(img, img.get_rect(center=(FAIXAS[obj["faixa"]], int(obj["y"]))))
        if jogo["protecao"] == 0 or int(jogo["tempo"] * 6) % 2 == 0:
            quadro = "detetive1" if int(jogo["tempo"] * 8) % 2 == 0 else "detetive2"
            img = imagens[quadro]
            tela.blit(img, img.get_rect(center=(FAIXAS[jogo["faixa"]], POSICAO_Y)))
        pygame.draw.rect(tela, escuro, (0, 0, 800, 65))
        texto(f'Distância: {int(jogo["distancia"])}/{META} m', 180, 17, pequena)
        texto(f'Moedas: {jogo["moedas"]}', 620, 17, pequena, dourado)
        texto(f'Vidas: {jogo["vidas"]}/3', 180, 44, pequena)
        texto('Nível: ' + ["Fácil", "Médio", "Difícil"][jogo["nivel"] - 1], 620, 44, pequena)

    def tocar_musica():
        if audio:
            pygame.mixer.music.play(-1)

    jogo = nova_partida()
    estado = "menu"
    aberto = True
    botoes = {}
    while aberto:
        dt = min(relogio.tick(60) / 1000, 0.05)
        for evento in pygame.event.get():
            if evento.type == pygame.QUIT:
                aberto = False
            elif evento.type == pygame.KEYDOWN:
                if estado == "preparar" and evento.key == pygame.K_SPACE:
                    estado = "corrida"
                elif estado == "corrida":
                    if evento.key in [pygame.K_LEFT, pygame.K_a]:
                        mover(jogo, -1)
                    elif evento.key in [pygame.K_RIGHT, pygame.K_d]:
                        mover(jogo, 1)
                    elif evento.key == pygame.K_ESCAPE:
                        estado = "pausa"
                        if audio:
                            pygame.mixer.music.pause()
                elif estado == "pausa" and evento.key == pygame.K_ESCAPE:
                    estado = "corrida"
                    if audio:
                        pygame.mixer.music.unpause()
            elif evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                acao = None
                for nome in botoes:
                    if botoes[nome].collidepoint(evento.pos):
                        acao = nome
                if acao == "sair":
                    aberto = False
                elif acao == "jogar":
                    if estado in ["vitoria", "derrota", "pausa"]:
                        tocar_musica()
                    jogo = nova_partida()
                    estado = "preparar"
                elif acao == "continuar":
                    estado = "corrida"
                    if audio:
                        pygame.mixer.music.unpause()
                elif acao == "menu":
                    estado = "menu"
                    tocar_musica()
                botoes = {}
        if estado == "corrida":
            estado, sons = atualizar(jogo, dt)
            if audio:
                for som in sons:
                    efeitos[som].play()
                if estado in ["vitoria", "derrota"]:
                    pygame.mixer.music.stop()
                    efeitos[estado].play()
        botoes = {}
        if estado == "menu":
            fundo(True)
            texto("Street Surfers", 400, 100, titulo, dourado)
            texto("Alcance 5.000 metros", 400, 165)
            botoes["jogar"] = botao("Jogar", 230)
            botoes["sair"] = botao("Sair", 290)
            texto("Seta esquerda / A: esquerda", 400, 410, pequena)
            texto("Seta direita / D: direita", 400, 439, pequena)
            texto("ESPAÇO: iniciar   |   ESC: pausar / continuar", 400, 468, pequena)
            texto("Desvie dos obstáculos e colete moedas.", 400, 510, pequena)
        elif estado in ["corrida", "preparar", "pausa"]:
            desenhar_corrida(jogo)
            if estado in ["preparar", "pausa"]:
                camada = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
                camada.fill((10, 15, 25, 190))
                tela.blit(camada, (0, 0))
                if estado == "preparar":
                    texto("Pressione ESPAÇO para começar", 400, 270, fonte, dourado)
                else:
                    texto("Pausado", 400, 155, grande, dourado)
                    botoes["continuar"] = botao("Continuar", 225)
                    botoes["jogar"] = botao("Reiniciar", 285)
                    botoes["menu"] = botao("Voltar ao menu", 345)
        else:
            fundo(True, jogo["cenario"])
            mensagem = "Winner Winner Chicken Dinner" if estado == "vitoria" else "Wasted"
            cor = dourado if estado == "vitoria" else (230, 92, 92)
            texto(mensagem, 400, 140, grande, cor)
            texto(f'Distância: {int(jogo["distancia"])} m', 400, 225)
            texto(f'Moedas: {jogo["moedas"]}', 400, 260)
            texto(f'Vidas: {jogo["vidas"]}/3', 400, 295)
            botoes["jogar"] = botao("Jogar novamente", 365)
            botoes["menu"] = botao("Voltar ao menu", 425)
        pygame.display.flip()
    pygame.quit()


if __name__ == "__main__":
    main()
