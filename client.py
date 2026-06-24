import socket
import json
import time
import random
from datetime import datetime

def run_client():
    print("=====================================================================")
    print("                SIMULADOR DE DISPOSITIVO SENSOR IoT                  ")
    print("=====================================================================")
    
    # 1. Pede o nome/ID do sensor no terminal
    sensor_id = input("Digite o nome/ID do sensor (ex: Sensor_01): ").strip()
    if not sensor_id:
        sensor_id = f"Sensor_{random.randint(100, 999)}"
        print(f"[!] Nome vazio detectado. Gerando nome automático: {sensor_id}")
        
    # 2. Configurações de Conexão (Permite conectar a servidores remotos ou Docker)
    server_ip = input("Digite o IP do servidor [Padrão: 127.0.0.1]: ").strip()
    if not server_ip:
        server_ip = "127.0.0.1"
        
    port = 65432
    
    # Cria o socket TCP
    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    
    try:
        print(f"\n[*] Conectando ao servidor Central NeoFace em {server_ip}:{port}...")
        client_socket.connect((server_ip, port))
        print("[+] Conectado com sucesso!")
        
        # 3. Envia exatamente 3 leituras fictícias
        total_leituras = 3
        for i in range(1, total_leituras + 1):
            # Gera leituras simuladas de temperatura e umidade
            temperature = random.uniform(20.0, 35.0)
            humidity = random.uniform(40.0, 85.0)
            
            # Monta o pacote JSON conforme os requisitos
            payload = {
                "sensor_id": sensor_id,
                "temperature": round(temperature, 2),
                "humidity": round(humidity, 2),
                "timestamp": datetime.now().strftime("%H:%M:%S")
            }
            
            # Converte o dicionário para string JSON e codifica em bytes UTF-8
            message_bytes = json.dumps(payload).encode('utf-8')
            
            print(f"\n[->] Enviando leitura {i}/{total_leituras}:")
            print(f"     Temp: {payload['temperature']}°C | Umid: {payload['humidity']}%")
            
            # Envia a mensagem TCP de forma garantida
            client_socket.sendall(message_bytes)
            
            # Aguarda a resposta de confirmação (Ack) do servidor (bloqueante)
            response_bytes = client_socket.recv(1024)
            if not response_bytes:
                print("[!] O servidor encerrou a conexão inesperadamente.")
                break
                
            # Decodifica e imprime o retorno do servidor
            response_data = json.loads(response_bytes.decode('utf-8'))
            print(f"[<-] Resposta do Servidor: {response_data.get('message')}")
            
            # Dá um time.sleep() curto entre as mensagens (2 segundos)
            if i < total_leituras:
                print("[*] Aguardando 2 segundos para o próximo envio...")
                time.sleep(2)
                
    except ConnectionRefusedError:
        print("\n[!] Erro: Conexão recusada. Certifique-se de que o servidor está ativo na porta 65432.")
    except Exception as e:
        print(f"\n[!] Ocorreu um erro durante a comunicação: {e}")
    finally:
        # 4. Encerra a conexão de forma limpa
        client_socket.close()
        print("\n[-] Conexão com o servidor fechada de forma limpa.")
        print("=====================================================================")

if __name__ == "__main__":
    run_client()
