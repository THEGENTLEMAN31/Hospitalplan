import os
import django
import sys

# Configuration Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'HospiPlan.settings')
django.setup()

from hospital.models import CareUnit, ShiftType, NeedProfile

def populate_needs():
    units = CareUnit.objects.all()
    shift_types = ShiftType.objects.all()
    
    print(f"Configuration réaliste des besoins...")
    
    for unit in units:
        for shift_type in shift_types:
            for day in range(7):
                # STRATÉGIE RÉALISTE :
                # - Matin/Aprem Urgences : 2 personnes
                # - Nuit Urgences : 1 personne
                # - Autres services (tous shifts) : 1 personne
                
                if 'Urgences' in unit.name:
                    min_s = 1 if 'Nuit' in shift_type.name else 2
                else:
                    min_s = 1
                
                NeedProfile.objects.update_or_create(
                    care_unit=unit,
                    shift_type=shift_type,
                    day_of_week=day,
                    defaults={
                        'min_staff': min_s,
                        'ideal_staff': min_s
                    }
                )
    
    print("Succès : Besoins ajustés (2 le jour aux Urgences, 1 la nuit et ailleurs).")

if __name__ == '__main__':
    populate_needs()
