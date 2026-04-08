import os
import django
import random
from datetime import date, timedelta, time, datetime
from django.utils import timezone
from decimal import Decimal

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'HospiPlan.settings')
django.setup()

from hospital.models import (
    Rule, Staff, Role, Specialty, ContractType, Contract,
    Certification, StaffCertification, Service, CareUnit,
    ServiceStatus, StaffServiceAssignment, ShiftType,
    Shift, ShiftAssignment, AbsenceType, Absence,
    Preference, PatientLoad, StaffLoan
)

def populate():
    print("Starting population...")

    # 1. Roles
    role_names = ['Médecin', 'Infirmier', 'Aide-soignant', 'Stagiaire', 'Cadre Santé']
    roles = [Role.objects.get_or_create(name=name)[0] for name in role_names]
    print(f"Created {len(roles)} roles.")

    # 2. Specialties
    spec_names = ['Cardiologie', 'Pédiatrie', 'Urgences', 'Réanimation', 'Gériatrie']
    specialties = [Specialty.objects.get_or_create(name=name)[0] for name in spec_names]
    print(f"Created {len(specialties)} specialties.")

    # 3. Contract Types
    contract_types_data = [
        ('CDI', 35, 25, True),
        ('CDD', 35, 25, True),
        ('Interim', 40, 0, True),
        ('Stagiaire', 35, 0, False), # RULE_CONTRACT_ELIG
    ]
    contract_types = []
    for name, hours, leave, night in contract_types_data:
        ct, _ = ContractType.objects.get_or_create(
            name=name,
            defaults={'max_hours_per_week': hours, 'leave_days_per_year': leave, 'night_shift_allowed': night}
        )
        contract_types.append(ct)
    print(f"Created {len(contract_types)} contract types.")

    # 4. Services and Units
    service_names = ['Pôle Urgences', 'Pôle Chirurgie', 'Pôle Médecine']
    services = []
    for name in service_names:
        s, _ = Service.objects.get_or_create(
            name=name,
            defaults={'bed_capacity': 50, 'criticality_level': random.randint(1, 5)}
        )
        services.append(s)
        # Care Units
        for i in range(1, 3):
            CareUnit.objects.get_or_create(
                service=s,
                name=f"Unité {name.split()[-1]} {i}"
            )
    all_units = CareUnit.objects.all()
    print(f"Created {len(services)} services and {len(all_units)} units.")

    # 5. Certifications
    cert_names = ['Réanimation RCP', 'Gestion des risques', 'Soins palliatifs', 'Hygiène hospitalière']
    certs = [Certification.objects.get_or_create(name=name)[0] for name in cert_names]
    print(f"Created {len(certs)} certifications.")

    # 6. Staff
    staff_list = []
    for i in range(15):
        first_names = ['Jean', 'Marie', 'Pierre', 'Julie', 'Luc', 'Sarah', 'Thomas', 'Emma', 'Paul', 'Alice']
        last_names = ['Dupont', 'Martin', 'Lefebvre', 'Moreau', 'Simon', 'Laurent', 'Michel', 'Garcia', 'David', 'Bertrand']
        
        s, created = Staff.objects.get_or_create(
            email=f"staff{i}@hospital.com",
            defaults={
                'first_name': random.choice(first_names),
                'last_name': random.choice(last_names),
                'phone': f"060102030{i}",
                'is_active': True
            }
        )
        if created:
            s.roles.add(random.choice(roles))
            s.specialties.add(random.choice(specialties))
            
            # Add some certifications
            if random.random() > 0.3:
                StaffCertification.objects.create(
                    staff=s,
                    certification=random.choice(certs),
                    obtained_date=date.today() - timedelta(days=365),
                    expiration_date=date.today() + timedelta(days=365)
                )
            
            # Create contract
            Contract.objects.create(
                staff=s,
                contract_type=random.choice(contract_types),
                start_date=date.today() - timedelta(days=100),
                workload_percent=100
            )
        staff_list.append(s)
    print(f"Created {len(staff_list)} staff members with contracts and certs.")

    # 7. Shift Types
    shift_types_data = [
        ('Matin', 8, False, False),
        ('Après-midi', 8, False, False),
        ('Nuit', 10, True, True), # RULE_MIN_REST applies
    ]
    shift_types = []
    for name, dur, rest, night in shift_types_data:
        st, _ = ShiftType.objects.get_or_create(
            name=name,
            defaults={'duration_hours': dur, 'requires_rest_after': rest, 'is_night_shift': night}
        )
        shift_types.append(st)
    print(f"Created {len(shift_types)} shift types.")

    # 8. Shifts and Assignments
    print("Generating shifts and assignments (respecting rules)...")
    base_date = timezone.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    for day_offset in range(3): # Next 3 days
        current_day = base_date + timedelta(days=day_offset)
        
        for unit in all_units:
            for st in shift_types:
                # Define start/end based on type
                if st.name == 'Matin':
                    start = current_day.replace(hour=7)
                    end = current_day.replace(hour=15)
                elif st.name == 'Après-midi':
                    start = current_day.replace(hour=14)
                    end = current_day.replace(hour=22)
                else: # Nuit
                    start = current_day.replace(hour=21)
                    end = (current_day + timedelta(days=1)).replace(hour=7)
                
                shift, _ = Shift.objects.get_or_create(
                    care_unit=unit,
                    shift_type=st,
                    start_datetime=start,
                    end_datetime=end,
                    defaults={'min_staff': 1, 'max_staff': 3}
                )
                
                # Assign staff (trying to avoid Rule violations)
                assigned_count = 0
                for staff in staff_list:
                    if assigned_count >= shift.min_staff:
                        break
                    
                    try:
                        # Before creating, we could check manually, 
                        # but ShiftAssignment.clean() handles it.
                        sa = ShiftAssignment(shift=shift, staff=staff)
                        sa.full_clean()
                        sa.save()
                        assigned_count += 1
                    except Exception:
                        # Skip if rule violation (overlap, cert, etc.)
                        continue
    
    # 9. Absences
    abs_types = [AbsenceType.objects.get_or_create(name=n)[0] for n in ['Congé Payé', 'Maladie', 'Formation']]
    for i in range(5):
        staff = random.choice(staff_list)
        Absence.objects.get_or_create(
            staff=staff,
            absence_type=random.choice(abs_types),
            start_date=date.today() + timedelta(days=10 + i),
            expected_end_date=date.today() + timedelta(days=15 + i),
            defaults={'is_planned': True}
        )

    # 10. Rules (Configuration)
    rules_data = [
        ('DUREE_MAX_HEBDO', 'Maximum hours per week', 'HEBDO', 48.00, 'Heures'),
        ('SEUIL_SURACTIVITE', 'Over-activity threshold', 'RATIO', 0.90, 'Ratio'),
    ]
    for name, desc, rtype, val, unit in rules_data:
        Rule.objects.get_or_create(
            name=name,
            defaults={'description': desc, 'rule_type': rtype, 'value': Decimal(str(val)), 'unit': unit, 'valid_from': date.today()}
        )

    print("Population complete!")

if __name__ == "__main__":
    populate()
