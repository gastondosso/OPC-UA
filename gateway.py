import asyncio
import logging
import snap7
from snap7.util import get_real
from asyncua import Server, ua

# --- CONFIGURACIÓN PLC ---
PLC_IP = '192.168.0.1'  # <--- CAMBIAR POR LA IP DE TU SIEMENS
RACK = 0
SLOT = 2 # Estándar para S7-300
DB_NUMBER = 1 # DB donde están los datos
DB_OFFSET = 0 # Byte de inicio (ej. DB1.DBD0)

async def run_server():
    # 1. Configurar Servidor OPC-UA
    server = Server()
    await server.init()
    server.set_endpoint("opc.tcp://0.0.0.0:4840/easypanel/s7gateway")
    server.set_server_name("Docker S7-OPCUA Gateway")

    # Configurar espacio de nombres
    idx = await server.register_namespace("http://easypanel.docker.local")
    objects = server.nodes.objects
    
    # Crear un objeto carpeta
    my_plc = await objects.add_object(idx, "Siemens_S7_317")
    
    # Crear variable OPC-UA (que mapearemos al PLC)
    # Variable de ejemplo: Temperatura (Float/Real)
    temp_node = await my_plc.add_variable(idx, "Temperatura_Horno", 0.0)
    await temp_node.set_writable(True) # Permitir escritura si es necesario

    # 2. Conectar al PLC Siemens (Cliente S7)
    client = snap7.client.Client()
    try:
        logging.info(f"Conectando al PLC {PLC_IP}...")
        client.connect(PLC_IP, RACK, SLOT)
        logging.info("Conexión PLC exitosa")
    except Exception as e:
        logging.error(f"Fallo conectando al PLC: {e}")
        return

    logging.info("Iniciando Servidor OPC-UA...")
    async with server:
        while True:
            try:
                # A) LEER DEL PLC (DB1, Start 0, Size 4 bytes para REAL)
                # Lee 4 bytes desde DB1.DBD0
                buffer = client.db_read(DB_NUMBER, DB_OFFSET, 4)
                plc_value = get_real(buffer, 0)
                
                # B) ESCRIBIR AL OPC-UA
                await temp_node.write_value(plc_value)
                
                logging.debug(f"Lectura: {plc_value}")
                
            except Exception as e:
                logging.error(f"Error en ciclo de lectura: {e}")
                # Intentar reconexión básica
                if not client.get_connected():
                    try:
                        client.connect(PLC_IP, RACK, SLOT)
                    except:
                        pass

            await asyncio.sleep(1) # Ciclo de 1 segundo

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_server())
