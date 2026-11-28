"""Cotizaire de escritorio (Cotizaire.exe).

Arranca el servidor local de Cotizaire y lo muestra en su propia ventana, como un
programa de Windows. Si la ventana propia no está disponible en el equipo
(falta el componente WebView2 de Microsoft Edge), abre el navegador y muestra una
ventana pequeña para cerrar el programa.

Los datos se guardan en %LOCALAPPDATA%\\Cotizaire (ver app/config.py).
"""
from __future__ import annotations

import json
import logging
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser

TITLE = "Software Cotizaciones · Construaire del Caribe S.A.S."
HOST = "127.0.0.1"
PREFERRED_PORT = 8765


def _message(text: str, title: str = "Software Cotizaciones") -> None:
    """Mensaje nativo de Windows (sin consola)."""
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, title, 0x40)
    except Exception:
        print(f"{title}: {text}")


def _health(port: int, timeout: float = 0.8) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/health", timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data if data.get("product_id") == "cotizaire" else None
    except Exception:
        return None


def _port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind((HOST, port))
            return True
        except OSError:
            return False


def _choose_port() -> int:
    for port in range(PREFERRED_PORT, PREFERRED_PORT + 20):
        if _port_free(port):
            return port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((HOST, 0))
        return s.getsockname()[1]


class DesktopApi:
    """Funciones que la interfaz puede llamar desde la ventana propia."""

    def abrir_pdf(self, quote_id):
        from app.services.pdf import generate_quote_pdf
        path = generate_quote_pdf(int(quote_id))
        os.startfile(str(path))  # abre con el lector de PDF de Windows
        return True

    def abrir_carpeta_pdf(self):
        from app.config import QUOTE_DIR
        os.startfile(str(QUOTE_DIR))
        return True


def _fallback_window(url: str, stop) -> None:
    """Si no hay ventana propia: navegador + ventanita para cerrar Cotizaire."""
    webbrowser.open(url)
    try:
        import tkinter as tk
        root = tk.Tk()
        root.title("Software Cotizaciones")
        root.resizable(False, False)
        tk.Label(root, text="Software Cotizaciones está abierto en su navegador.", padx=24, pady=14,
                 font=("Segoe UI", 11)).pack()
        row = tk.Frame(root, padx=16, pady=12)
        row.pack()
        tk.Button(row, text="Abrir de nuevo", width=16, command=lambda: webbrowser.open(url)).pack(side="left", padx=6)
        tk.Button(row, text="Cerrar Software Cotizaciones", width=26,
                  command=lambda: (stop(), root.destroy())).pack(side="left", padx=6)
        root.protocol("WM_DELETE_WINDOW", lambda: (stop(), root.destroy()))
        root.mainloop()
    except Exception:
        # Sin interfaz gráfica: mantener el servidor hasta que se cierre el proceso.
        while True:
            time.sleep(3600)


def main() -> int:
    # La configuración (carpeta de datos) se resuelve al importar la app.
    import uvicorn
    from app.config import PROJECT_DIR, LOG_DIR

    logging.basicConfig(filename=str(LOG_DIR / "escritorio.log"), level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s")
    log = logging.getLogger("cotizaire.escritorio")

    # Una sola instancia: si ya hay un Cotizaire abierto, avisar.
    for port in range(PREFERRED_PORT, PREFERRED_PORT + 20):
        if _health(port, 0.4):
            _message("Software Cotizaciones ya está abierto en este equipo.\nBúsquelo en la barra de tareas.")
            return 0

    port = _choose_port()
    url = f"http://{HOST}:{port}/"
    from app.main import app

    config = uvicorn.Config(app, host=HOST, port=port, log_config=None, access_log=False)
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, name="cotizaire-servidor", daemon=True)
    thread.start()

    deadline = time.time() + 40
    while time.time() < deadline and not _health(port):
        if not thread.is_alive():
            break
        time.sleep(0.25)
    if not _health(port):
        log.error("El servidor no respondió en el puerto %s", port)
        _message("Software Cotizaciones no pudo iniciar.\nRevise el registro en:\n" + str(LOG_DIR), "Software Cotizaciones - error")
        return 1
    log.info("Servidor listo en %s; datos en %s", url, PROJECT_DIR)

    def stop():
        server.should_exit = True

    try:
        import webview
        try:
            webview.settings["ALLOW_DOWNLOADS"] = True  # exportaciones Excel y plantillas
        except Exception:
            pass
        webview.create_window(TITLE, url, width=1366, height=860, min_size=(1000, 640),
                              maximized=True, js_api=DesktopApi(), text_select=True)
        webview.start(private_mode=False, storage_path=str(PROJECT_DIR / "ventana"))
    except Exception:
        log.exception("Ventana propia no disponible; se usa el navegador")
        _fallback_window(url, stop)
    finally:
        stop()
        thread.join(timeout=5)
    return 0


if __name__ == "__main__":
    sys.exit(main())
