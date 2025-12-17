import asyncio
import logging
import snap7
import os
import random
from snap7.util import get_real
from asyncua import Server, ua

# --- CONFIGURACIÓN ---
PLC_IP = os.getenv('PLC_IP', '192.168.0.1')
RACK = int(os.getenv('PLC_RACK', '0'))
SLOT = int(os.getenv('PLC_SLOT', '2'))
DB_NUMBER = int(os.getenv('DB_NUMBER', '1'))
DB_OFFSET = int(os.getenv('DB_OFFSET', '0'))

# Interruptor de Simulación
MOCK_MODE = os.getenv('MOCK_MODE', 'false').lower() == 'true'

async def run_server():
    server = Server()
    await server.init()
    server.set_endpoint("opc.tcp://0.0.0.0:4840/easypanel/s7gateway")
    server.set_server_name("Docker S7-OPCUA Gateway")

    uri = "http://easypanel.docker.local"
    idx = await server.register_namespace(uri)
    objects = server.nodes.objects
    my_plc = await objects.add_object(idx, "Siemens_S7_317")
    temp_node = await my_plc.add_variable(idx, "Temperatura_Horno", 0.0)
    await temp_node.set_writable(True)

    client = snap7.client.Client()
    
    # --- ESTE ES EL MENSAJE CLAVE PARA SABER SI SE ACTUALIZÓ ---
    logging.info(f"--- INICIANDO GATEWAY V2.0 ---") 

    if MOCK_MODE:
        logging.warning("⚠️ MODO SIMULACIÓN ACTIVADO: Se generarán datos aleatorios.")
    else:
        logging.info(f"Modo REAL: Intentando conectar a {PLC_IP}")

    async with server:
        logging.info("🚀 Servidor OPC-UA corriendo en opc.tcp://0.0.0.0:4840")
        while True:
            try:
                val_to_write = 0.0
                if MOCK_MODE:
                    val_to_write = round(random.uniform(20.5, 80.0), 2)
                else:
                    if not client.get_connected():
                        try:
                            client.connect(PLC_IP, RACK, SLOT)
                        except:
                            pass
                    if client.get_connected():
                        buffer = client.db_read(DB_NUMBER, DB_OFFSET, 4)
                        val_to_write = get_real(buffer, 0)
                
                await temp_node.write_value(val_to_write)
            except Exception as e:
                logging.error(f"Error: {e}")
            await asyncio.sleep(1)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_server())
