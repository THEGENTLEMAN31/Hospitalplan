from django.contrib import admin
from .models import (
    Staff, Role, Specialty, ContractType, Contract, Certification, 
    StaffCertification, Service, CareUnit, ServiceStatus, StaffServiceAssignment, 
    ShiftType, Shift, ShiftAssignment, AbsenceType, Absence, Preference, 
    PatientLoad, StaffLoan, Rule
)

@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    list_display = ('first_name', 'last_name', 'email', 'is_active', 'created_at')
    search_fields = ('first_name', 'last_name', 'email')
    filter_horizontal = ('roles', 'specialties')

@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'manager', 'bed_capacity', 'criticality_level')
    search_fields = ('name',)

@admin.register(CareUnit)
class CareUnitAdmin(admin.ModelAdmin):
    list_display = ('name', 'service')
    list_filter = ('service',)

@admin.register(Shift)
class ShiftAdmin(admin.ModelAdmin):
    list_display = ('care_unit', 'shift_type', 'start_datetime', 'end_datetime', 'min_staff', 'max_staff')
    list_filter = ('care_unit', 'shift_type')

# Enregistrement simple pour les autres modèles
admin.site.register(Role)
admin.site.register(Specialty)
admin.site.register(ContractType)
admin.site.register(Contract)
admin.site.register(Certification)
admin.site.register(StaffCertification)
admin.site.register(ServiceStatus)
admin.site.register(StaffServiceAssignment)
admin.site.register(ShiftType)
admin.site.register(ShiftAssignment)
admin.site.register(AbsenceType)
admin.site.register(Absence)
admin.site.register(Preference)
admin.site.register(PatientLoad)
admin.site.register(StaffLoan)
admin.site.register(Rule)
