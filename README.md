# Central de Monitoramento IoT - NeoFace (Sistemas Distribuídos)

Este projeto implementa um sistema de comunicação cliente-servidor multithread utilizando sockets TCP em Python puro, com armazenamento em memória sincronizado por Locks e conteinerização do servidor via Docker.

O objetivo do sistema é simular uma central IoT que recebe leituras de múltiplos sensores de temperatura e umidade simultaneamente, garantindo a consistência das leituras exibidas.

---

## 🛠️ Pré-requisitos
* **Python 3.8+** instalado na sua máquina.
* **Docker** (para a parte de conteinerização).

---

## 🚀 Como Executar Localmente (Sem Docker)

Para testar o funcionamento e a concorrência na sua máquina antes de usar o Docker:

### Passo 1: Iniciar o Servidor
Abra um terminal (PowerShell, CMD ou terminal do VS Code) na pasta do projeto e execute:
```bash
python server.py
```
O servidor será iniciado, limpará a tela e exibirá o painel da **Central NeoFace** aguardando conexões na porta `65432`.

### Passo 2: Simular Múltiplos Clientes Simultâneos (Concorrência)
1. Abra **dois ou mais terminais adicionais** na sua máquina.
2. Em cada um dos novos terminais, execute o script do cliente:
   ```bash
   python client.py
   ```
3. O cliente solicitará o nome/ID do sensor (ex: `Sensor_A`, `Sensor_B`). Insira nomes diferentes em cada terminal.
4. Pressione `Enter` para o endereço de IP (ele utilizará o padrão `127.0.0.1`).
5. Observe que ambos os sensores enviarão dados em paralelo e o servidor atualizará a tela dinamicamente sem travar ou misturar as informações de cada sensor, provando o funcionamento concorrente com threads.

---

## 🐳 Como Executar com Docker

Para cumprir a **Parte B** do trabalho acadêmico:

### Passo 1: Compilar a Imagem Docker (Build)
No terminal da pasta do projeto, execute o comando para construir a imagem Docker do servidor:
```bash
docker build -t neoface-server .
```
* O parâmetro `-t neoface-server` define a tag/nome da nossa imagem.
* O `.` indica que o Dockerfile está na pasta atual.

### Passo 2: Executar o Container (Run)
Inicie o container mapeando a porta do container (`65432`) para a porta da sua máquina física (`65432`):
```bash
docker run -it -p 65432:65432 --name central-neoface neoface-server
```
* A opção `-it` permite ver os logs e a tela do console de forma interativa.
* O mapeamento `-p 65432:65432` é fundamental para que o cliente executando fora do container consiga se comunicar com a aplicação dentro dele.

### Passo 3: Conectar os Clientes (Fora do Container)
Com o container rodando, abra novos terminais na sua máquina local (host) e execute o script cliente normalmente:
```bash
python client.py
```
Insira o ID do sensor e use o IP padrão `127.0.0.1`. O tráfego de rede passará da sua máquina para dentro do container Docker com sucesso!

---

## 🧠 Conceitos Teóricos para o Vídeo de Apresentação

Para obter a nota máxima, explique os seguintes tópicos no seu vídeo de entrega:

1. **Arquitetura Multithread (TCP)**:
   * O servidor principal escuta em um loop infinito. Ao receber uma conexão com `accept()`, ele não processa o cliente na thread principal para não bloquear novos acessos.
   * Em vez disso, ele cria uma thread dedicada (`threading.Thread`) passando o socket do cliente recém-conectado. Isso permite que dezenas de clientes transmitam dados em paralelo.

2. **Recurso Compartilhado e Zona Crítica**:
   * O dicionário `sensors_database` na memória RAM é o nosso recurso compartilhado.
   * Quando várias threads tentam escrever (inserir leituras) ou ler (para imprimir a tabela) o dicionário ao mesmo tempo, pode ocorrer uma **Condição de Corrida (Race Condition)**.
   * Para evitar isso, utilizamos um **Lock de Exclusão Mútua** (`db_lock = threading.Lock()`).
   * No `server.py`, a escrita no dicionário e a renderização do painel no terminal são protegidas por um bloco `with db_lock:`. Isso garante atomicidade, ou seja, enquanto uma thread edita e desenha os dados, nenhuma outra thread pode interferir.

3. **Comunicação Limpa (Graceful Shutdown)**:
   * O cliente envia exatamente 3 leituras, esperando o retorno (Ack) do servidor antes de cada envio, com pausas (`sleep`).
   * Ao finalizar, o cliente executa `close()` no socket, gerando um sinalizador que o servidor detecta para fechar sua ponta da conexão de forma limpa e remover o sensor inativo do painel em tempo real.
