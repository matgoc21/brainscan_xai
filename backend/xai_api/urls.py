from django.urls import path
from .views import PatientListView, ScanDetailView, ScanListCreateView

urlpatterns = [
    path('scans/', ScanListCreateView.as_view(), name='scan-list-create'),
    path('scans/<int:pk>/', ScanDetailView.as_view(), name='scan-detail'),
    path('patients/', PatientListView.as_view(), name='patient-list'),
]