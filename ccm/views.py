# views.py
import logging
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import login as django_login, logout as django_logout
from django.db.models import Q
from .models import Client, CaseNote
from .serializers import (
    SignupSerializer, LoginSerializer,
    ClientSerializer, ClientCreateSerializer, CaseNoteSerializer, CaseNoteListSerializer
)
from rest_framework import viewsets, status

logger = logging.getLogger('myapp')


# ---------- Authentication Views ----------
class SignupView(APIView):
    """
    Register a new user (caseworker).
    Returns JWT tokens.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SignupSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            refresh = RefreshToken.for_user(user)
            logger.info(f"User {user.username} signed up.")
            return Response({
                "message": "User created successfully.",
            }, status=status.HTTP_201_CREATED)
        logger.warning(f"Signup failed: {serializer.errors}")
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LoginView(APIView):
    """
    Login user and return JWT tokens.
    """
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            django_login(request, user)
            refresh = RefreshToken.for_user(user)
            logger.info(f"User {user.username} logged in.")
            return Response({
                "message": "Login successful.",
                "tokens": {
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                }
            })
        logger.warning(f"Login failed: {serializer.errors}")
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class LogoutView(APIView):
    """
    Logout user and blacklist refresh token.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            token = RefreshToken(request.data.get("refresh"))
            token.blacklist()
            django_logout(request)
            logger.info(f"User {request.user.username} logged out.")
            return Response({"message": "Logout successful."})
        except Exception as e:
            logger.error(f"Logout failed: {str(e)}")
            return Response({"error": "Invalid refresh token."}, status=status.HTTP_400_BAD_REQUEST)


# ---------- Client Search View ----------
class ClientSearchView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        query = request.query_params.get('q', '').strip()
        clients = Client.objects.filter(assigned_caseworker=request.user)

        if query:
            clients = clients.filter(
                Q(first_name__icontains=query) |
                Q(last_name__icontains=query) |
                Q(client_id__icontains=query)
            )

        serializer = ClientSerializer(clients, many=True)
        return Response({"results": serializer.data})


class ClientViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    def list(self, request):
        query = request.query_params.get('q', '').strip()

        # ✅ Exclude clients already assigned to this user
        clients = Client.objects.exclude(assigned_caseworker=request.user)

        if query:
            clients = clients.filter(
                Q(first_name__icontains=query) |
                Q(last_name__icontains=query) |
                Q(client_id__icontains=query)
            )

        serializer = ClientSerializer(clients, many=True)
        return Response({"results": serializer.data})



class ClientCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        client_id = request.data.get("client_id")
        first_name = request.data.get("first_name")
        last_name = request.data.get("last_name")
        client = Client.objects.filter(client_id=client_id).first()
        if client:
            if client.assigned_caseworker != request.user:
                client.assigned_caseworker = request.user
                client.save()
            return Response(ClientSerializer(client).data, status=status.HTTP_200_OK)

        # ✅ Otherwise, create new client for this user
        serializer = ClientCreateSerializer(data=request.data)
        if serializer.is_valid():
            client = serializer.save(assigned_caseworker=request.user)
            return Response(ClientSerializer(client).data, status=status.HTTP_201_CREATED)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# ---------- Case Note Views ----------
class CaseNoteCreateView(APIView):
    """
    Create a new case note for a client.
    Ensures client belongs to the caseworker.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        client_id = request.data.get('client_id')
        try:
            client = Client.objects.get(id=client_id)
            if client.assigned_caseworker != request.user:
                logger.warning(f"Unauthorized access: {request.user.username} tried to access client {client_id}")
                return Response(
                    {"error": "You do not have permission to add notes for this client."},
                    status=status.HTTP_403_FORBIDDEN
                )
        except Client.DoesNotExist:
            return Response({"error": "Client not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = CaseNoteSerializer(data=request.data)
        if serializer.is_valid():
            case_note = serializer.save(client=client, created_by=request.user)
            logger.info(f"Case note created by {request.user.username} for client {client}")
            return Response({
                "id": case_note.id,
                "created_at": case_note.created_at,
                "success": True
            }, status=status.HTTP_201_CREATED)
        logger.warning(f"Case note creation failed: {serializer.errors}")
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CaseNoteListView(APIView):
    """
    List all case notes for a specific client.
    Only if client is assigned to the requesting user.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, client_id):
        try:
            # Ensure client belongs to the current user
            client = Client.objects.get(id=client_id, assigned_caseworker=request.user)
        except Client.DoesNotExist:
            logger.warning(f"Unauthorized or invalid access attempt by {request.user.username} for client {client_id}")
            return Response(
                {"error": "Client not found or not assigned to you."},
                status=status.HTTP_404_NOT_FOUND
            )

        # ✅ Fetch only notes created by this user for this client
        notes = CaseNote.objects.filter(client=client, created_by=request.user).order_by('-created_at')
        serializer = CaseNoteListSerializer(notes, many=True)
        logger.info(f"{request.user.username} viewed {notes.count()} notes for client {client}")
        return Response({"case_notes": serializer.data})
