import socket
import threading
import json
import os
from datetime import datetime

# Configurações do Servidor
HOST = '0.0.0.0'  # Escuta em todas as interfaces de rede (essencial para Docker)
PORT = 65432      # Porta padrão especificada nos requisitos do projeto

# =====================================================================
# 2. RECURSO COMPARTILHADO E SINCRONIZAÇÃO
# =====================================================================
# Este dicionário funcionará como a nossa "Central IoT de Sensores" em memória.
# Ele será compartilhado por todas as threads que gerenciam conexões com clientes.
sensors_database = {}

# Este Lock (bloqueio de exclusão mútua) garantirá que apenas uma thread possa
# alterar ou ler o 'sensors_database' e imprimir na tela por vez, evitando 
# Condições de Corrida (Race Conditions) e caracteres embaralhados no terminal.
db_lock = threading.Lock()

def clear_terminal():
    """Limpa a tela do terminal de maneira multiplataforma."""
    os.system('cls' if os.name == 'nt' else 'clear')

def render_dashboard():
    """
    Renderiza o painel visual da Central de Monitoramento NeoFace.
    ATENÇÃO: Esta função deve ser sempre chamada dentro da Zona Crítica (Lock)
    para garantir que os dados estejam consistentes no momento da exibição.
    """
    clear_terminal()
    print("=====================================================================")
    print("              CENTRAL DE MONITORAMENTO IoT - NEOFACE                ")
    print("=====================================================================")
    print(f" Status: ATIVO (Escutando na porta {PORT})")
    print(f" Horário Atual: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}")
    print(f" Total de Dispositivos Registrados: {len(sensors_database)}")
    print("---------------------------------------------------------------------")
    print(f"{'Sensor ID':<15} | {'Temp (°C)':<10} | {'Umidade (%)':<11} | {'Última Atualização':<18}")
    print("---------------------------------------------------------------------")
    
    if not sensors_database:
        print(" Nenhum sensor conectado até o momento...")
    else:
        for sensor_id, data in sorted(sensors_database.items()):
            temp = f"{data['temperature']:.1f}°C"
            hum = f"{data['humidity']:.1f}%"
            ts = data['timestamp']
            print(f"{sensor_id:<15} | {temp:<10} | {hum:<11} | {ts:<18}")
            
    print("=====================================================================")
    print(" Pressione Ctrl+C no terminal do servidor para encerrar.")

# =====================================================================
# 1. SERVIDOR MULTITHREADED - GERENCIADOR DE CLIENTES
# =====================================================================
def handle_client(client_socket, client_address):
    """
    Função executada por uma Thread dedicada para cada cliente.
    Recebe os dados do sensor, atualiza o recurso compartilhado e responde.
    """
    # Identificação do cliente pelo endereço IP e porta de origem
    client_ip, client_port = client_address
    print(f"\n[+] Nova conexão estabelecida com {client_ip}:{client_port}")
    
    sensor_id_associated = None
    
    try:
        while True:
            # Recebe os dados transmitidos pelo cliente (buffer de 1024 bytes)
            raw_data = client_socket.recv(1024)
            if not raw_data:
                # Se recv retornar vazio, o cliente fechou a conexão de forma limpa
                break
                
            # Decodifica os bytes recebidos para string e converte de JSON para dicionário
            message_str = raw_data.decode('utf-8')
            try:
                payload = json.loads(message_str)
            except json.JSONDecodeError:
                error_response = {"status": "error", "message": "Formato JSON inválido."}
                client_socket.sendall(json.dumps(error_response).encode('utf-8'))
                continue
            
            # Extrai os parâmetros enviados pelo cliente
            sensor_id = payload.get("sensor_id", "Desconhecido")
            temperature = payload.get("temperature", 0.0)
            humidity = payload.get("humidity", 0.0)
            timestamp = payload.get("timestamp", datetime.now().strftime("%H:%M:%S"))
            
            sensor_id_associated = sensor_id

            # -----------------------------------------------------------------
            # ZONA CRÍTICA: Sincronização de acesso ao recurso compartilhado
            # -----------------------------------------------------------------
            # O bloco 'with db_lock' adquire o Lock no início e garante a sua
            # liberação automática no final (mesmo se ocorrer alguma exceção).
            with db_lock:
                # Modificação do recurso em memória compartilhado
                sensors_database[sensor_id] = {
                    "temperature": temperature,
                    "humidity": humidity,
                    "timestamp": timestamp,
                    "address": f"{client_ip}:{client_port}"
                }
                # Renderiza o dashboard atualizado com os novos dados
                render_dashboard()
            # -----------------------------------------------------------------
            # FIM DA ZONA CRÍTICA: O Lock é liberado automaticamente aqui
            # -----------------------------------------------------------------
            
            # Envia uma mensagem de confirmação para o cliente (Ack)
            response = {
                "status": "success",
                "message": f"Leitura do sensor {sensor_id} recebida com sucesso pela Central NeoFace."
            }
            client_socket.sendall(json.dumps(response).encode('utf-8'))
            
    except ConnectionResetError:
        pass  # O cliente encerrou a conexão de forma abrupta
    except Exception as e:
        print(f"\n[!] Erro ao processar cliente {client_ip}:{client_port}: {e}")
    finally:
        # Fechamento seguro do socket do cliente após sair do loop de comunicação
        client_socket.close()
        # Ao desconectar, remove o sensor da tela para mostrar dinamismo em tempo real
        with db_lock:
            if sensor_id_associated and sensor_id_associated in sensors_database:
                del sensors_database[sensor_id_associated]
                render_dashboard()
        print(f"\n[-] Conexão encerrada com {client_ip}:{client_port} (Sensor: {sensor_id_associated or 'Sem ID'})")

def start_server():
    """Configura e inicia o servidor TCP principal."""
    # Cria o socket TCP (AF_INET = IPv4, SOCK_STREAM = TCP)
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    # Define a opção SO_REUSEADDR para permitir reutilizar a porta imediatamente após reiniciar
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    try:
        # Associa o socket ao endereço e porta definidos
        server_socket.bind((HOST, PORT))
        # Começa a escutar por conexões (parâmetro 5 é o tamanho da fila de conexões pendentes)
        server_socket.listen(5)
        
        # Limpa o terminal inicial e exibe a mensagem de ativação do servidor
        clear_terminal()
        print("=====================================================================")
        print("              CENTRAL DE MONITORAMENTO IoT - NEOFACE                ")
        print("=====================================================================")
        print(f" Servidor iniciado com sucesso!")
        print(f" Escutando em: {HOST}:{PORT}")
        print(" Aguardando conexões de sensores...")
        print("=====================================================================")
        
        while True:
            # Aguarda uma nova conexão de cliente (esta chamada é bloqueante)
            client_socket, client_address = server_socket.accept()
            
            # -----------------------------------------------------------------
            # MULTITHREADING: Dedicação de Thread exclusiva por Cliente
            # -----------------------------------------------------------------
            # Cria uma Thread dedicada para tratar o ciclo de vida deste cliente.
            # O parâmetro daemon=True faz com que as threads finalizem caso o processo principal pare.
            client_thread = threading.Thread(
                target=handle_client,
                args=(client_socket, client_address),
                daemon=True
            )
            # Inicia a execução da thread em paralelo ao loop principal
            client_thread.start()
            
    except KeyboardInterrupt:
        print("\n[!] Encerrando o servidor Central NeoFace via comando do operador...")
    except Exception as e:
        print(f"\n[!] Erro no socket do servidor: {e}")
    finally:
        # Fecha o socket principal do servidor de forma limpa
        server_socket.close()
        print("[*] Servidor finalizado com sucesso.")

if __name__ == "__main__":
    start_server()
