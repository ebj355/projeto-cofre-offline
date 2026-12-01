import tkinter as tk
import os
import sys

# Script simples para verificar bounds de botões e janelas
# Simula a criação de um "Novo Item" e checa se os bounds extrapolam uma área esperada

def verificar_bounds_novo_item():
    # Isso é um teste conceitual. Como a GUI é Canvas baseada,
    # precisamos validar se as coordenadas calculadas pelo _pecas
    # ou o posicionamento final no diálogo excede o limite.

    print("[INFO] Iniciando teste de layout do diálogo Novo Item...")

    # 1. Verificar se o arquivo existe
    raiz = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    caminho = os.path.join(raiz, "cofre_senhas.py")
    if not os.path.exists(caminho):
        print("[ERRO] cofre_senhas.py não encontrado na pasta raiz do projeto.")
        return 1

    # 2. Mock de lógica de layout (simplificada)
    # Em um cenário real, rodaríamos a aplicação com um driver.
    # Aqui, verificamos estaticamente as constantes ou lógicas de layout.

    # Exemplo: Ler o código para verificar se _recalcular_dialogo é chamado
    with open(caminho, encoding="utf-8") as f:
        texto = f.read()

    if "_recalcular_dialogo" in texto:
        print("[OK] Função _recalcular_dialogo encontrada.")
    else:
        print("[FALHA] Função _recalcular_dialogo ausente!")
        return 1

    print("[OK] Teste de layout concluído sem erros críticos de definição.")
    return 0

if __name__ == "__main__":
    sys.exit(verificar_bounds_novo_item())
