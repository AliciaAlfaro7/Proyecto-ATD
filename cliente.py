import os
from socket import *

# Activa el soporte de secuencias ANSI en terminales de Windows para limpiar pantalla
os.system("")

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 12000


def iniciar_cliente():
    clientSocket = socket(AF_INET, SOCK_STREAM)

    try:
        clientSocket.connect((SERVER_HOST, SERVER_PORT))
    except ConnectionRefusedError:
        print(
            f"No se pudo conectar con el servidor en {SERVER_HOST}:{SERVER_PORT}. "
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

            if mensaje_servidor.strip() == "SALIR":
                print("\nDesconectado del servidor. ¡Hasta pronto!")
                break

            print(mensaje_servidor, end=" ")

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