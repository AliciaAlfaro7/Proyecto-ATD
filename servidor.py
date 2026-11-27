#Server1, funcionalidad basica
#Hay que añadir:
#Añadir eliminar ingrediente al menu.
#Pasar todos los ingredientes a minusculas.
#Limpiar la pantalla cada vez que sale el menu
#...
#Se pide al iniciar un ingrediente principal, y se abre el menu.
#Si no encuentra el ingrediente dice que no es válido y muestra algunos 
#parecidos o pide otro.
#Menu inicial:
    #1. Explorar recetas
    #2. Cambiar ingrediente principal
    #3. Buscar ingrediente en supermercados
    #4. Salir
#Despues, el 1 bucara las recetas en la página, metodo en recetas3.py
#mostrará una lista de recetas numeradas. Excepto si escribes VOLVER volverá al menu principal.
#Poner un print para que sepan que pueden VOLVER.
#Al pulsar el numero correspondiente o volvera o abrira la receta.
#Si abre una receta, mostrara el nombre, la lista de ingredientes y los pasos 
#de la elaboración. Además de un mini menu, con las opciones Volver, buscar todos los ingredientes, 
#descargar recete o salir.
#Si se pulsa salir se desconecta el cliente, ha logrado su objetivo.
#Si pulsa volver, vuelve pero a la lista de recetas no al menu.
#Si es descargar la receta crear un archivo con la info de la receta.
#Si le da a buscar ingredientes, mediante el metodo en recetas3 buscar en los supers
#y devolvera la lista de la compra. y pregunta si volver a la receta, al menu o salir
#Descargar en cualquier momento no altera lo que se muestra por pantalla salvo
#añadir una linea de Archivo descargado. 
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