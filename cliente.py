import os
from socket import *

# Activa el soporte de secuencias ANSI en terminales de Windows para limpiar pantalla
os.system("")

SERVER_PORT = 12000

def iniciar_cliente():
    host_input = input("Introduce la IP del servidor (Enter para 127.0.0.1): ").strip()
    server_host = host_input if host_input else "127.0.0.1"
    clientSocket = socket(AF_INET, SOCK_STREAM)

    try:
        clientSocket.connect((server_host, SERVER_PORT))
    except (ConnectionRefusedError, TimeoutError, gaierror, OSError):
        print(
            f"No se pudo conectar con el servidor en {server_host}:{SERVER_PORT}. "
            "Comprueba que el servidor esté ejecutándose."
        )
        return

    try:
        while True:
            datos = clientSocket.recv(16384)
            if not datos:
                print("\nEl servidor cerró la conexión.")
                break

            mensaje_servidor = datos.decode("utf-8", errors="replace")

            # Mensajes de estado (no requieren input del usuario)
            if mensaje_servidor.startswith("INFO:"):
                contenido = mensaje_servidor[5:]
                linea_info, _, resto = contenido.partition("\n")
                print(linea_info, flush=True)
                if not resto:
                    continue
                mensaje_servidor = resto

            if mensaje_servidor.strip() == "SALIR":
                print("\nDesconectado del servidor. ¡Hasta pronto!")
                break

            print(mensaje_servidor, end=" ", flush=True)

            # Evita mandar un Enter vacío, ya que el servidor lo interpreta como desconexión
            entrada = ""
            while not entrada.strip():
                entrada = input()

            clientSocket.send(entrada.encode("utf-8"))

    except (ConnectionResetError, BrokenPipeError):
        print("\nSe perdió la conexión con el servidor.")
    except KeyboardInterrupt:
        print("\nCerrando cliente...")
    finally:
        clientSocket.close()


if __name__ == "__main__":
    iniciar_cliente()