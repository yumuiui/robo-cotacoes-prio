"""Abre o portal para VOCÊ fazer o login e guarda a sessão neste computador.

O robô não pede, não preenche e não guarda senha.
O arquivo sessao.json dá acesso à sua conta: não compartilhe.
"""
from playwright.sync_api import sync_playwright

from robo import BASE_PRIO, SESSAO

if __name__ == "__main__":
    with sync_playwright() as p:
        navegador = p.chromium.launch(headless=False)
        contexto = navegador.new_context()
        pagina = contexto.new_page()
        pagina.goto(f"{BASE_PRIO}/auth-angular/?tenant=prio#/auth/login")
        print("Faça o login na janela. Você tem 5 minutos.")
        pagina.wait_for_url("**/smart/main.php*", timeout=300_000)
        contexto.storage_state(path=str(SESSAO))
        navegador.close()
    print("Sessão salva. Agora rode: python robo.py --prio")
