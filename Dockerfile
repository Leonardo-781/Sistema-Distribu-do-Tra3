# Usa uma imagem base oficial do Python em versão leve (slim Linux)
FROM python:3.10-slim

# Define o diretório de trabalho padrão dentro do container
WORKDIR /app

# Copia apenas a aplicação do SERVIDOR para o container
COPY server.py .

# Expõe a porta específica configurada no servidor TCP
EXPOSE 65432

# Define a variável de ambiente para evitar que o Python escreva arquivos .pyc no disco
ENV PYTHONDONTWRITEBYTECODE=1
# Garante que as saídas do console sejam enviadas diretamente ao terminal sem buffer
ENV PYTHONUNBUFFERED=1

# Comando executado ao iniciar o container
CMD ["python", "server.py"]
