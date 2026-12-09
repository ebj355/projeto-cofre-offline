"""Tempo de reação do WATCHDOG (vigia de segurança em thread à parte, App._watchdog_seguranca) - item 56 do
MODELO_DE_AMEACAS.

Decisão registrada: a "folga" de ~3 s é o período da vigia (WATCHDOG_PERIODO_S = 3) e FICA como está. Motivos:
- a vigia só ANOTA o motivo; quem tranca o cofre é sempre o laço da janela, no próximo tique - apertar o período
  não faz a reação acontecer antes se a janela estiver parada;
- um depurador nativo que pausa o PROCESSO inteiro pausa a vigia junto (limite já reconhecido no documento), então
  um período menor não ganha nada contra ele;
- cada volta lista processos e mede tempo de CPU: rodar mais vezes gasta CPU à toa e aumenta o risco de alarme falso.

O que este teste PROVA (com um relógio falso, sem esperar de verdade e sem abrir janela):
1) os valores combinados continuam 3 s (período) e 12 s (janela parada);
2) ambiente suspeito é anotado já na PRIMEIRA volta, ou seja, em no máximo 3 s;
3) janela parada (sem tique) é anotada em no máximo 12 s + 3 s = 15 s, e nunca antes de passar dos 12 s;
4) janela viva (tique em dia) nunca gera alarme, nem depois de muitas voltas;
5) depois que o PC dormiu (a própria espera da vigia durou muito mais que o período) não há alarme falso;
6) o primeiro motivo anotado não é sobrescrito por outro depois (não dá para "apagar o rastro")."""
import os, sys, threading, types

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, RAIZ)
import cofre_senhas as c

falhas = []
def ok(cond, nome):
    """Registra uma verificação (mostra [OK] ou [FALHOU])."""
    print(("  [OK] " if cond else "  [FALHOU] ") + nome)
    if not cond:
        falhas.append(nome)


class RelogioFalso:
    """Substitui o módulo 'time' do cofre: o tempo só anda quando a vigia 'espera' (nada de esperar de verdade)."""
    def __init__(self):
        self.agora = 1000.0
    def monotonic(self):
        return self.agora
    def time(self):
        return self.agora
    def __getattr__(self, nome):               # o resto (sleep, perf_counter...) continua sendo o 'time' de verdade
        import time as _t
        return getattr(_t, nome)


class EsperaFalsa:
    """Faz o papel do threading.Event da vigia: cada wait(periodo) avança o relógio falso e roda 'a cada_volta';
    depois de 'voltas' voltas devolve True (= pediram para a vigia parar)."""
    def __init__(self, relogio, voltas, cada_volta=None, extra_na_volta=None):
        self.relogio, self.voltas, self.feitas = relogio, voltas, 0
        self.cada_volta, self.extra = cada_volta, extra_na_volta or {}
    def wait(self, periodo):
        if self.feitas >= self.voltas:
            return True
        self.feitas += 1
        self.relogio.agora += periodo + self.extra.get(self.feitas, 0)
        if self.cada_volta:
            self.cada_volta(self.feitas)
        return False


def rodar(voltas, suspeito=False, tique=lambda n: False, extra_na_volta=None):
    """Roda a vigia de verdade (App._watchdog_seguranca) num objeto mínimo, com as checagens trocadas por respostas
    falsas e o relógio falso. 'tique(n)' diz se a janela bateu na volta n. Devolve (objeto, segundos até o primeiro
    motivo anotado, ou None se nada foi anotado)."""
    relogio = RelogioFalso()
    eu = types.SimpleNamespace(_watchdog_resultado=None, _ultimo_tique=relogio.agora)
    inicio, anotado = relogio.agora, {}
    def cada_volta(n):
        if tique(n):
            eu._ultimo_tique = relogio.agora       # a janela bateu nesta volta
    espera = EsperaFalsa(relogio, voltas, cada_volta, extra_na_volta)
    def wait_registrando(periodo):
        """Antes de cada nova espera, guarda quando o primeiro motivo apareceu."""
        if eu._watchdog_resultado and "t" not in anotado:
            anotado["t"] = relogio.agora - inicio
        return EsperaFalsa.wait(espera, periodo)
    espera.wait = wait_registrando
    eu._watchdog_parar = espera
    trocas = {
        "time": relogio,
        # suspeito=True: sempre suspeito; suspeito=função(n): só nas voltas em que ela disser
        "ambiente_suspeito": lambda: "depurador falso" if (suspeito(espera.feitas) if callable(suspeito)
                                                          else suspeito) else None,
        "processo_pai_suspeito": lambda: None,
        "ambiente_analise_suspeito": lambda: None,
        "tempo_suspeito": lambda: False,
        "_tempo_suspeito_relogio_vs_cpu": lambda: False,
    }
    originais = {k: getattr(c, k) for k in trocas}
    try:
        for k, v in trocas.items():
            setattr(c, k, v)
        c.App._watchdog_seguranca(eu)
    finally:
        for k, v in originais.items():         # devolve as funções verdadeiras mesmo se algo falhar
            setattr(c, k, v)
    return eu, anotado.get("t")


SEMPRE = lambda n: True


print("1) Valores combinados")
ok(c.WATCHDOG_PERIODO_S == 3, f"período da vigia = 3 s (atual: {c.WATCHDOG_PERIODO_S})")
ok(c.WATCHDOG_TRAVADO_S == 12, f"janela parada = 12 s (atual: {c.WATCHDOG_TRAVADO_S})")
P, T = c.WATCHDOG_PERIODO_S, c.WATCHDOG_TRAVADO_S

print("\n2) Ambiente suspeito (depurador, processo pai, análise)")
eu, t = rodar(voltas=5, suspeito=True, tique=SEMPRE)
ok(eu._watchdog_resultado is not None, "ambiente suspeito é anotado")
ok(t is not None and t <= P, f"anotado em no máximo {P} s (foi em {t} s)")

print("\n3) Janela parada (sem tique), como um depurador pausando só a thread da interface")
eu, t = rodar(voltas=10)
ok(eu._watchdog_resultado is not None and "sem responder" in eu._watchdog_resultado, "janela parada é anotada")
ok(t is not None and T < t <= T + P, f"anotada depois de {T} s e em no máximo {T + P} s (foi em {t} s)")

print("\n4) Janela viva não dá alarme")
eu, t = rodar(voltas=200, tique=SEMPRE)
ok(eu._watchdog_resultado is None, "200 voltas (10 minutos de relógio) com a janela batendo: nenhum alarme")

print("\n5) PC dormiu/hibernou")
# na volta 3 a espera da vigia durou 1 hora a mais (o sistema inteiro dormiu) e a janela não bateu nessa volta
eu, t = rodar(voltas=10, extra_na_volta={3: 3600}, tique=lambda n: n != 3)
ok(eu._watchdog_resultado is None, "acordar do sono não vira alarme de depurador")

print("\n6) O primeiro motivo não é sobrescrito")
eu, t = rodar(voltas=10, suspeito=lambda n: n == 1)   # suspeito só na 1ª volta; depois a janela fica parada
ok(eu._watchdog_resultado == "depurador falso", "fica o motivo da primeira detecção (a janela parada não o troca)")

print("\nFALHAS:", len(falhas))
sys.exit(1 if falhas else 0)
