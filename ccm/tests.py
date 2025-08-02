# tests.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase, APIClient
from rest_framework import status
from uuid import uuid4
from .models import Client, CaseNote

CustomUser = get_user_model()


class CaseNoteAPITest(APITestCase):
    def setUp(self):
        # Create two caseworkers
        self.user1 = CustomUser.objects.create_user(
            username="sarah.smith",
            first_name="Sarah",
            last_name="Smith",
            password="pass123",
            phone="+1234567890"
        )
        self.user2 = CustomUser.objects.create_user(
            username="john.doe",
            first_name="John",
            last_name="Doe",
            password="pass123",
            phone="+1987654321"
        )

        # Create clients
        self.client1 = Client.objects.create(
            client_id="CL-2024-001",
            first_name="Jane",
            last_name="Wilson",
            assigned_caseworker=self.user1
        )
        self.client2 = Client.objects.create(
            client_id="CL-2024-002",
            first_name="Robert",
            last_name="Brown",
            assigned_caseworker=self.user2
        )

        self.client = APIClient()

    def test_user_signup(self):
        data = {
            "username": "newuser",
            "first_name": "New",
            "last_name": "User",
            "email": "new@example.com",
            "password": "pass12345",
            "confirm_password": "pass12345",
            "phone": "+1122334455"
        }
        response = self.client.post('/ccm/auth/signup/', data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(CustomUser.objects.filter(username="newuser").exists())

        # Verify phone number was saved
        new_user = CustomUser.objects.get(username="newuser")
        self.assertEqual(new_user.phone, "+1122334455")

    def test_client_search(self):
        self.client.force_authenticate(user=self.user1)
        response = self.client.get('/ccm/clients/search/?q=Jane')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['client_id'], 'CL-2024-001')

    def test_client_search_no_access(self):
        self.client.force_authenticate(user=self.user1)
        response = self.client.get('/ccm/clients/search/?q=Robert')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['results']), 0)

    def test_create_case_note(self):
        self.client.force_authenticate(user=self.user1)
        data = {
            "client_id": str(self.client1.id),
            "content": "Discussed housing application.",
            "interaction_type": "phone"
        }
        response = self.client.post('/ccm/case-notes/', data)
        self.assertEqual(response.status_code, 201)
        self.assertTrue(CaseNote.objects.filter(content="Discussed housing application.").exists())

        # Verify created_by was automatically set
        case_note = CaseNote.objects.get(content="Discussed housing application.")
        self.assertEqual(case_note.created_by, self.user1)

    def test_list_case_notes(self):
        # Create multiple notes to test pagination/filtering
        CaseNote.objects.create(
            client=self.client1,
            content="Initial consultation",
            interaction_type="in-person",
            created_by=self.user1
        )
        CaseNote.objects.create(
            client=self.client1,
            content="Follow-up call",
            interaction_type="phone",
            created_by=self.user1
        )

        self.client.force_authenticate(user=self.user1)
        response = self.client.get(f'/ccm/case-notes/client/{self.client1.id}/')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data['case_notes']), 2)
        self.assertEqual(response.data['case_notes'][0]['content'], 'Follow-up call')
        self.assertEqual(response.data['case_notes'][1]['content'], 'Initial consultation')

    def test_case_note_created_by_validation(self):
        """Test that case notes can only be created by assigned caseworker"""
        self.client.force_authenticate(user=self.user2)  # user2 is not assigned to client1
        data = {
            "client_id": str(self.client1.id),
            "content": "Unauthorized note attempt",
            "interaction_type": "email"
        }
        response = self.client.post('/ccm/case-notes/', data)
        self.assertEqual(response.status_code, 403)  # Should be forbidden