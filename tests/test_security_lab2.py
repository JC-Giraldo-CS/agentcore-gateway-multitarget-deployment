import boto3
import requests
import json
import sys

# ==========================================
# CONFIGURACIÓN (Extraída de tus Outputs)
# ==========================================
# El ARN del secreto donde están las credenciales del robot
SECRET_ARN = "arn:aws:secretsmanager:us-east-1:503353479140:secret:/agent-core/y/client-credentials-Su8WFm"

# La URL de tu API Gateway (Endpoint de salud)
API_URL = "https://t828zxzhe3.execute-api.us-east-1.amazonaws.com/v1/health"

def get_agent_credentials():
    """Recupera ClientID y Secret de AWS Secrets Manager"""
    print(f"🔐 Consultando Secrets Manager: {SECRET_ARN}...")
    client = boto3.client('secretsmanager', region_name='us-east-1')
    response = client.get_secret_value(SecretId=SECRET_ARN)
    return json.loads(response['SecretString'])

def get_oauth_token(creds):
    """Intercambia credenciales por un Token JWT en Cognito"""
    print(f"🔄 Autenticando con Cognito en: {creds['TokenUrl']}...")
    
    # Basic Auth con Client ID y Secret
    auth = (creds['ClientId'], creds['ClientSecret'])
    
    # Solicitamos el scope específico que definimos en el template
    data = {
        'grant_type': 'client_credentials',
        'scope': 'tools/invoke'
    }
    
    response = requests.post(creds['TokenUrl'], auth=auth, data=data)
    
    if response.status_code == 200:
        print("✅ Token JWT recibido exitosamente.")
        return response.json()['access_token']
    else:
        print(f"❌ Error obteniendo token: {response.text}")
        sys.exit(1)

def test_access():
    print("--- INICIANDO TEST DE SEGURIDAD (LAB 2) ---\n")

    # 1. TEST NEGATIVO: Intentar entrar sin credenciales
    print("TEST 1: Intento de acceso SIN Token (Hacker Simulation)...")
    response = requests.get(API_URL)
    if response.status_code == 401:
        print("✅ ÉXITO: Acceso denegado (401 Unauthorized) como se esperaba.\n")
    else:
        print(f"❌ FALLO: El API dejó entrar sin permiso! Status: {response.status_code}\n")
        return

    # 2. OBTENER CREDENCIALES
    creds = get_agent_credentials()
    token = get_oauth_token(creds)

    # 3. TEST POSITIVO: Intentar entrar CON Token válido
    print("\nTEST 2: Intento de acceso CON Token válido (Agent Simulation)...")
    headers = {'Authorization': token} # Cognito espera el token puro en el header Authorization
    
    response = requests.get(API_URL, headers=headers)
    
    if response.status_code == 200:
        print(f"✅ ÉXITO: Acceso concedido.")
        print(f"📩 Respuesta del Server: {response.json()}")
    else:
        print(f"❌ FALLO: Acceso denegado con token válido. Status: {response.status_code}")
        print(response.text)

if __name__ == "__main__":
    test_access()