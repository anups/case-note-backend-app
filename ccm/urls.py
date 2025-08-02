# urls.py
from django.urls import path
from .views import (
    SignupView,
    LoginView,
    LogoutView,
    ClientSearchView,
    ClientCreateView,
    CaseNoteCreateView,
    CaseNoteListView,
ClientViewSet,
)

urlpatterns = [
    path('auth/signup/', SignupView.as_view(), name='signup'),
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/logout/', LogoutView.as_view(), name='logout'),
    path('clients/create/', ClientCreateView.as_view(), name='client-create'),
    path('clients/search/', ClientSearchView.as_view(), name='client-search'),
    path('clients/all/', ClientViewSet.as_view({'get': 'list'}), name='client-list'),
    path('case-notes/', CaseNoteCreateView.as_view(), name='case-note-create'),
    path('case-notes/client/<uuid:client_id>/', CaseNoteListView.as_view(), name='case-note-list'),
]