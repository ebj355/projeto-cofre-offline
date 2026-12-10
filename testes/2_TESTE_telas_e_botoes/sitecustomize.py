"""Keeps automated Tk windows behind the user's active app on Windows."""
import os
import sys

_raiz_projeto = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_cache_teste = os.environ.get("COFRE_TEST_CACHE_DIR") or os.path.join(_raiz_projeto, "testes", "CACHE")
os.environ.setdefault("PYTHONPYCACHEPREFIX", os.path.join(_cache_teste, "pycache"))
os.environ.setdefault("RUFF_CACHE_DIR", os.path.join(_cache_teste, "ruff"))
sys.pycache_prefix = os.environ["PYTHONPYCACHEPREFIX"]


if os.name == "nt" and os.environ.get("COFRE_GUI_TESTS_BACKGROUND") == "1":
    import ctypes
    import tkinter as tk
    from ctypes import wintypes

    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _get_window_long = _user32.GetWindowLongPtrW
    _get_window_long.argtypes = [wintypes.HWND, ctypes.c_int]
    _get_window_long.restype = ctypes.c_ssize_t
    _set_window_long = _user32.SetWindowLongPtrW
    _set_window_long.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    _set_window_long.restype = ctypes.c_ssize_t
    _set_window_pos = _user32.SetWindowPos
    _set_window_pos.argtypes = [
        wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int,
        ctypes.c_int, wintypes.UINT,
    ]
    _set_window_pos.restype = wintypes.BOOL

    _GWL_EXSTYLE = -20
    _WS_EX_NOACTIVATE = 0x08000000
    _HWND_BOTTOM = wintypes.HWND(1)
    _SWP_NOSIZE = 0x0001
    _SWP_NOMOVE = 0x0002
    _SWP_NOACTIVATE = 0x0010
    _SWP_FRAMECHANGED = 0x0020

    def _send_to_background(window):
        try:
            if not window.winfo_exists():
                return
            raw_hwnd = window.tk.call("wm", "frame", window._w)
        except tk.TclError:
            return

        try:
            hwnd = wintypes.HWND(int(str(raw_hwnd), 0))
        except ValueError as exc:
            raise RuntimeError("Could not resolve Tk window handle for background GUI tests.") from exc

        style = _get_window_long(hwnd, _GWL_EXSTYLE)
        ctypes.set_last_error(0)
        if _set_window_long(hwnd, _GWL_EXSTYLE, style | _WS_EX_NOACTIVATE) == 0:
            error = ctypes.get_last_error()
            if error:
                raise ctypes.WinError(error)
        flags = _SWP_NOMOVE | _SWP_NOSIZE | _SWP_NOACTIVATE | _SWP_FRAMECHANGED
        if not _set_window_pos(hwnd, _HWND_BOTTOM, 0, 0, 0, 0, flags):
            raise ctypes.WinError(ctypes.get_last_error())

    def _wrap_constructor(window_type):
        original = window_type.__init__

        def init_background_window(self, *args, **kwargs):
            original(self, *args, **kwargs)
            _send_to_background(self)
            # `event=None`: o Tk às vezes chama este comando SEM evento (um `after` já pendente cujo nome de comando foi
            # reaproveitado por este bind quando a janela antiga foi destruída: o Python reutiliza o id do objeto). Sem o
            # padrão, isso virava "TypeError: ... missing 1 required positional argument: 'event'" e derrubava o teste de
            # fluidez. É a mesma convenção dos binds de <Map> do próprio cofre (`lambda e=None: ...`).
            self.bind(
                "<Map>",
                lambda event=None, window=self: (
                    _send_to_background(window) if event is None or event.widget is window else None
                ),
                add="+",
            )

        window_type.__init__ = init_background_window

    _wrap_constructor(tk.Tk)
    _wrap_constructor(tk.Toplevel)

    _original_deiconify = tk.Wm.wm_deiconify

    def _deiconify_in_background(self, *args):
        result = _original_deiconify(self, *args)
        _send_to_background(self)
        return result

    tk.Wm.wm_deiconify = tk.Wm.deiconify = _deiconify_in_background

    _original_attributes = tk.Wm.wm_attributes

    def _background_attributes(self, *args):
        if len(args) >= 2 and args[0] == "-topmost" and bool(args[1]):
            args = (args[0], False, *args[2:])
        result = _original_attributes(self, *args)
        _send_to_background(self)
        return result

    tk.Wm.wm_attributes = tk.Wm.attributes = _background_attributes

    def _focus_without_activation(self):
        result = self.focus_set()
        _send_to_background(self.winfo_toplevel())
        return result

    tk.Misc.focus_force = _focus_without_activation


# Caps Lock: o cofre lê o estado REAL da tecla no Windows (GetKeyState). Com o Caps ligado no PC de quem roda os
# testes, o ícone "⇪ Caps" aparecia nas telas e dois testes falharam (rodada de 09/12). Em teste o padrão da CLASSE
# passa a ser "Caps desligado"; o teste do próprio ícone (2_teste_gui_caps_fido.py) troca na instância e continua
# testando os dois estados. COFRE_TESTE_CAPS_REAL=1 volta a usar a tecla de verdade.
_CAPS_FIXO = os.environ.get("COFRE_TESTE_CAPS_REAL") != "1"
_FOCO_FIXO = os.environ.get("COFRE_GUI_TESTS_BACKGROUND") == "1"

if _CAPS_FIXO or _FOCO_FIXO:
    # As janelas de teste em segundo plano são criadas NÃO ATIVÁVEIS (bloco acima): o Windows nunca dá o foco a
    # elas, então App._app_sem_foco() responde "outro programa está na frente" o tempo todo. Com o bloqueio fora do
    # foco em 20 s (BLOQUEIO_SEM_FOCO_S), o cofre se trancava sozinho no meio de quase todo teste de tela (~27 s:
    # janelas destruídas, cofre = None). Aqui o padrão da CLASSE passa a ser "com foco", só nestes processos de
    # teste. Os testes que medem o foco de propósito (semfoco, alerta, navegação, resiliência, relógio) trocam o
    # _app_sem_foco na PRÓPRIA instância, o que continua valendo por cima deste padrão; o cofre real não muda.
    import importlib.abc
    import importlib.machinery

    class _CofreComFocoNosTestes(importlib.abc.MetaPathFinder):
        def find_spec(self, nome, caminho=None, alvo=None):
            if nome != "cofre_senhas":
                return None
            spec = importlib.machinery.PathFinder.find_spec(nome, caminho)
            if spec is None or spec.loader is None or not hasattr(spec.loader, "exec_module"):
                return spec
            executar_original = spec.loader.exec_module

            def exec_module(modulo):
                executar_original(modulo)
                app = getattr(modulo, "App", None)
                if _FOCO_FIXO and app is not None and hasattr(app, "_app_sem_foco"):
                    app._app_sem_foco = lambda self: False
                if _CAPS_FIXO and app is not None and hasattr(app, "_caps_ligado"):
                    app._caps_ligado = staticmethod(lambda evento=None: False)

            spec.loader.exec_module = exec_module
            return spec

    sys.meta_path.insert(0, _CofreComFocoNosTestes())
