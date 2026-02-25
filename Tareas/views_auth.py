import os
import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from firebase_admin import auth, firestore
from Backend.Firebase_config import initialize_firebase

db = initialize_firebase()

class RegistroAPIView(APIView):
    """
    ENDPOINT publico para registrar un nuevo aprendiz
    """

    # Hago que no requiera el inicio de sesion 
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')

        if not email or not password:
            return Response({"Error": "Faltan Credenciales"}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            # Creamos el usuario en Firebase auth   
            user = auth.create_user(email = email, password = password)

            # Creamos su perfil en firestore
            db.collection('perfiles').document(user.uid).set({
                'email' : email,
                'rol' : 'aprendiz',
                'fecha_registro' : firestore.SERVER_TIMESTAMP
            })

            return Response({"Mensaje": "✅Usuario Creado Correctamente", "uid" : user.uid}, status=status.HTTP_201_CREATED)
        
        except Exception as e:
            return Response({"Error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        
class LoginAPIView(APIView):
    """
    ENDPOINT publico que valida las credenciales y obtiene el JWT de FireBase
    """
    authentication_classes = []
    permission_classes = []
    def post(self, request):
        email = request.data.get('email')
        password = request.data.get('password')
        api_key = os.getenv('FIREBASE_WEB_API_KEY')
        print(api_key)

        if not email or not password:
            return Response({"Error": "Faltan Credenciales"}, status=status.HTTP_400_BAD_REQUEST)
    
        #Endpoint oficial de google
        url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={api_key}"
        payload = {
            "email" : email,
            "password" : password,
            "returnSecureToken" : True
        }

        try: 
            response = requests.post(url, json=payload)
            data = response.json()

            if response.status_code == 200:
                return Response({"m ensaje": "Login Exitoso", "token": data['idToken'], "uid": data['localId']}, status=status.HTTP_200_OK)
            else:
                error_msg = data.get('Error', {}).get('message', 'Error Desconocido')
                return Response({"Error": "Error de conexion"}, status=status.HTTP_401_UNAUTHORIZED)
        except Exception as e:
            return Response({"Error": "Error de conexion"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
 