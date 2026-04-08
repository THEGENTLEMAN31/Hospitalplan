from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    
    # Staff
    path('staff/', views.StaffListView.as_view(), name='staff_list'),
    path('staff/create/', views.StaffCreateView.as_view(), name='staff_create'),
    path('staff/<int:pk>/edit/', views.StaffUpdateView.as_view(), name='staff_edit'),
    
    # Services
    path('services/', views.service_list, name='service_list'),
    
    # Planning
    path('planning/', views.PlanningGridView.as_view(), name='planning_grid'),
    path('planning/assign/<int:shift_id>/', views.assign_staff, name='assign_staff'),
    path('planning/remove/<int:assignment_id>/', views.remove_assignment, name='remove_assignment'),
    
    # Absences
    path('absences/', views.AbsenceListView.as_view(), name='absence_list'),
    path('absences/create/', views.AbsenceCreateView.as_view(), name='absence_create'),
]
