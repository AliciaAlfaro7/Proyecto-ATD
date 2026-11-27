#Server1, funcionalidad basica
#Hay que añadir:
#Añadir eliminar ingrediente al menu.
#Borrar todos los ingredientes extra.
#Pasar todos los ingredientes a minusculas.
#Limpiar la pantalla cada vez que sale el menu
#...
#Se pide al iniciar un ingrediente principal, y se abre el menu.
#Si no encuentra el ingrediente dice que no es válido y muestra algunos 
#parecidos o pide otro.
#Menu inicial:
    #1. Explorar recetas
    #2. Añadir otro ingrediente
    #3. Eliminar un ingrediente
    #4. Ver lista de ingredientes
    #5. Cambiar ingrediente principal
    #6. Borrar todos los extras.
    #7. Salir
#Despues, el 1 bucara las recetas en la página, similar a recetas.py
#mostrará una lista de recetas numeradas, que ademas tendra un numero de 
#ingredientes (2/4) que cumple de los introducidos. Excepto la ultima que es
#un numero para volver al menu.
#Al pulsar el numero correspondiente o volvera o abrira la receta.
#Si abre una receta, mostrara el nombre, la lista de ingredientes y los pasos 
#de la elaboración. Además de un mini menu, con las opciones Volver, buscar 
#ingredientes faltantes (solo cuando la fracción de ingredientes 2/4 no sea 1, 
#4/4), descargar la receta y salir.
#Si se pulsa salir se desconecta el cliente, ha logrado su objetivo.
#Si pulsa volver, vuelve pero a la lista de recetas no al menu.
#Si es descargar la receta crear un archivo con la info de la receta.
#Si le da a ingredientes faltantes, mediante webscrapping buscara en los supers
# y devolvera una lista para cada ingrediente, el nombre del supermercado, el 
#precio y un link a la tienda?? (Sino no se como puede llegar a ser util).
#Ademas de unas opciones para salir, volver, descargar lista de la compra o
#descargar lista de la compra y receta UN SOLO ARCHIVO.
#Descargar en cualquier momento no altera lo que se muestra por pantalla salvo
#añadir una linea de Archivo descargado. 

from socket import *

HOST = ""          
PORT = 12000       

MENU = (
    "\n--- MENÚ DE OPCIONES ---\n"
    "1. Explorar recetas\n"
    "2. Añadir otro ingrediente\n"
    "3. Ver lista de ingredientes\n"
    "4. Cambiar ingrediente principal\n"
    "5. Salir\n"
    "Elige una opción (1-5):"
)

def obtener_lista_ingredientes(principal, extras):
    extras_txt = ", ".join(extras) if extras else "Ninguno"
    return (
        f"\n[Lista actual]\n"
        f"- Ingrediente principal: {principal}\n"
        f"- Otros ingredientes: {extras_txt}"
    )

# Funcionalidad mal implementada, despues buscara las recetas
def explorar_recetas(principal, extras):
    return obtener_lista_ingredientes(principal, extras)

def manejar_cliente(connectionSocket):
    connectionSocket.send("Conectado. Introduce el ingrediente principal:".encode())
    principal = connectionSocket.recv(1024).decode().strip()
    if not principal:
        return

    ingredientes_extra = []
    respuesta_anterior = f"\nIngrediente principal guardado: '{principal}'."

    # 2. Bucle principal del menú
    while True:
        mensaje_salida = f"{respuesta_anterior}\n{MENU}"
        connectionSocket.send(mensaje_salida.encode())

        opcion = connectionSocket.recv(1024).decode().strip()
        if not opcion:  # El cliente cerró la conexión abruptamente
            break

        if opcion == "1":
            respuesta_anterior = explorar_recetas(principal, ingredientes_extra)

        elif opcion == "2":
            connectionSocket.send("Introduce el ingrediente que quieres añadir:".encode())
            nuevo = connectionSocket.recv(1024).decode().strip()
            if not nuevo:
                break
            ingredientes_extra.append(nuevo)
            respuesta_anterior = f"\n[OK] Ingrediente '{nuevo}' añadido a la lista."

        elif opcion == "3":
            respuesta_anterior = obtener_lista_ingredientes(principal, ingredientes_extra)

        elif opcion == "4":
            connectionSocket.send("Introduce el nuevo ingrediente principal:".encode())
            nuevo_principal = connectionSocket.recv(1024).decode().strip()
            if not nuevo_principal:
                break
            principal = nuevo_principal
            respuesta_anterior = f"\n[OK] Ingrediente principal cambiado a '{principal}'."

        elif opcion == "5":
            connectionSocket.send("SALIR".encode())
            break

        else:
            respuesta_anterior = "\n[Error] Opción no válida. Elige un número del 1 al 5."

def iniciar_servidor():
    serverSocket = socket(AF_INET, SOCK_STREAM)
    serverSocket.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
    serverSocket.bind((HOST, PORT))
    serverSocket.listen(1)
    print(f"Servidor listo y escuchando en el puerto {PORT}...")

    try:
        while True:
            connectionSocket, addr = serverSocket.accept()
            print(f"Cliente conectado desde {addr}")
            manejar_cliente(connectionSocket)
            connectionSocket.close()
            print(f"Conexión cerrada con {addr}\n")
    except KeyboardInterrupt:
        print("\nApagando servidor...")
    finally:
        serverSocket.close()

if __name__ == "__main__":
    iniciar_servidor()