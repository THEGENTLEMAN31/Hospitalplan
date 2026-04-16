import os
import django
import random
from datetime import date, timedelta

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'HospiPlan.settings')
django.setup()

from hospital.models import Staff, Role, ContractType, Contract, Certification, StaffCertification, Service, CareUnit, Preference

def populate():
    print("--- Population Réaliste (36 Employés Optimisés) ---")
    roles = {n: Role.objects.get_or_create(name=n)[0] for n in ['Médecin', 'Infirmier', 'Aide-soignant']}
    ct_cdi, _ = ContractType.objects.get_or_create(name='CDI', defaults={'max_hours_per_week': 35, 'night_shift_allowed': True})
    cert_urg, _ = Certification.objects.get_or_create(name='Urgences/SAMU')
    cert_bloc, _ = Certification.objects.get_or_create(name='Hygiène/Bloc')

    # Création des soignants
    first_names = ['Jean', 'Marie', 'Pierre', 'Julie', 'Luc', 'Sarah', 'Thomas', 'Emma', 'Paul', 'Alice']
    last_names = ['Dupont', 'Martin', 'Lefebvre', 'Moreau', 'Simon', 'Laurent']

    for i in range(36):
        staff, _ = Staff.objects.get_or_create(
            email=f"staff_pro_{i}@hospital.com",
            defaults={'first_name': random.choice(first_names), 'last_name': random.choice(last_names) + f" {i}", 'is_active': True}
        )
        staff.roles.add(roles['Infirmier'] if i < 24 else (roles['Médecin'] if i < 30 else roles['Aide-soignant']))
        
        # Plus de polyvalence : 18 Urgences, 12 Bloc
        if i < 18: StaffCertification.objects.get_or_create(staff=staff, certification=cert_urg, defaults={'obtained_date': date.today()})
        elif i < 30: StaffCertification.objects.get_or_create(staff=staff, certification=cert_bloc, defaults={'obtained_date': date.today()})
        
        Contract.objects.get_or_create(staff=staff, contract_type=ct_cdi, defaults={'start_date': date.today()-timedelta(days=365), 'workload_percent':100})
        if i % 5 == 0: Preference.objects.create(staff=staff, type='DISLIKE_NIGHT')

    print("Population terminée : 36 soignants prêts.")

if __name__ == "__main__":
    populate()
