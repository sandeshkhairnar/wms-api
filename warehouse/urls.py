from django.urls import path
from .views import (
    LocationListView,
    LocationDetailView,
    LoadPalletView,
    UnloadPalletView,
    ShuttleStatusView,
    AuditorDashboardView,
)

urlpatterns = [
    path('locations/', LocationListView.as_view(), name='location_list'),
    path('locations/load/', LoadPalletView.as_view(), name='load_pallet_generic'),
    path('locations/<str:code>/', LocationDetailView.as_view(), name='location_detail'),
    path('locations/<str:code>/load/', LoadPalletView.as_view(), name='load_pallet'),
    path('locations/<str:code>/unload/', UnloadPalletView.as_view(), name='unload_pallet'),
    path('shuttle/', ShuttleStatusView.as_view(), name='shuttle_status'),
    path('dashboard/', AuditorDashboardView.as_view(), name='auditor_dashboard'),
]
