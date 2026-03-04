from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from .serializer import TareasSerializer
from .authentication import FirebaseAuthentication
from Backend.Firebase_config import initialize_firebase
from firebase_admin import firestore

db = initialize_firebase()


class TareaAPIView(APIView):
    # Traemos nuestro guardia de seguridad
    authentication_classes = [FirebaseAuthentication]
    permission_classes = [IsAuthenticated]

    """
    EndPoint para listar todas las tareas (GET) y crear una nueva tarea (POST)
    """

    def get(self, request, tarea_id=None):
        """
        GET Ahora solo trae las tareas del usuario dueño del TOKEN
        """
        limit = int(request.query_params.get('limit', 10))  # Llamamos al limite de la peticion
        last_doc_id = request.query_params.get('last_doc_id')  # El id del documento en el que quedo

        uid_usuario = request.user.uid
        rol_usuario = request.user.rol  # Traemos el rol

        try:
            # Logica de los roles
            if rol_usuario == 'instructor':
                # El instructor va a poder ver todas las tareas
                query = db.collection('Tareas').order_by('fecha_creacion')
            else:
                # El aprendiz solo podra ver sus tareas
                query = (
                    db.collection('Tareas')
                    .where('usuario_id', '==', uid_usuario)
                    .order_by('fecha_creacion')
                )

            # Aplicar cursor de paginación
            if last_doc_id:
                last_doc = db.collection('Tareas').document(last_doc_id).get()
                if last_doc.exists:
                    query = query.start_after(last_doc)

            # Aplicamos el limite
            docs = query.limit(limit).stream()

            tareas = []
            for doc in docs:
                data = doc.to_dict()
                data['id'] = doc.id
                tareas.append(data)

            return Response(
                {"Mensaje": f"Listando como rol {rol_usuario}", "datos": tareas},
                status=status.HTTP_200_OK
            )

        except Exception as e:
            return Response(
                {"Error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def post(self, request):
        # 1. Pasar el JSON al serializador para que valide los campos
        serializer = TareasSerializer(data=request.data)

        # 2. Si el JSON cumple las reglas:
        if serializer.is_valid():
            datos_validados = serializer.validated_data

            datos_validados['usuario_id'] = request.user.uid
            datos_validados['fecha_creacion'] = firestore.SERVER_TIMESTAMP

            try:
                # 3. Guardamos los datos en Firestore
                nuevo_doc = db.collection('Tareas').add(datos_validados)
                # Obtener el id generado
                id_generado = nuevo_doc[1].id

                return Response(
                    {"mensaje": "Tarea creada correctamente", "id": id_generado},
                    status=status.HTTP_201_CREATED
                )

            except Exception as e:
                return Response(
                    {"Error": str(e)},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request, tarea_id=None):
        """
        PUT: Actualiza una tarea existente.
        """
        if not tarea_id:
            return Response(
                {"error": "ID requerido"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            tarea_ref = db.collection('Tareas').document(tarea_id)
            doc = tarea_ref.get()

            if not doc.exists:
                return Response(
                    {"error": "No encontrado"},
                    status=status.HTTP_404_NOT_FOUND
                )

            tarea_data = doc.to_dict()

            if tarea_data.get('usuario_id') != request.user.uid:
                return Response(
                    {"Error": "No tienes permiso para editar esa tarea"},
                    status=status.HTTP_403_FORBIDDEN
                )

            # 1. Validamos los datos nuevos con el Serializador
            serializer = TareasSerializer(data=request.data, partial=True)

            if serializer.is_valid():
                # 2. Guardamos los cambios en Firestore
                tarea_ref.update(serializer.validated_data)

                return Response(
                    {
                        "mensaje": f"Tarea {tarea_id} actualizada",
                        "datos": serializer.validated_data
                    },
                    status=status.HTTP_200_OK
                )

            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def delete(self, request, tarea_id=None):
        """
        DELETE: Eliminar una tarea especifica por su id. el id viene de la url
        """
        if not tarea_id:
            return Response(
                {"Error": "Se requiere el id de alguna tarea"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Referencia al documento
            tarea_ref = db.collection('Tareas').document(tarea_id)
            doc = tarea_ref.get()

            # Verificar que el doc existe antes de borrarlo
            if not doc.exists:
                return Response(
                    {"Error": "NO encontrado"},
                    status=status.HTTP_404_NOT_FOUND
                )

            tarea_data = doc.to_dict()

            if tarea_data.get('usuario_id') != request.user.uid:
                return Response(
                    {"Error": "No tienes permiso para eliminar esa tarea"},
                    status=status.HTTP_403_FORBIDDEN
                )

            tarea_ref.delete()

            return Response(
                {"Mensaje": f"Tarea {tarea_id} Se ha eliminado Correctamente"},
                status=status.HTTP_200_OK
            )

        except Exception as e:
            return Response(
                {"Error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )