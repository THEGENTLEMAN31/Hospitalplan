import os
import django
import sys

# Configuration de l'environnement Django
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'HospiPlan.settings')
django.setup()

from hospital.models import CareUnit, ShiftType, NeedProfile

def populate_needs():
    units = CareUnit.objects.all()
    shift_types = ShiftType.objects.all()
    
    if not units or not shift_types:
        print("Erreur : Assurez-vous d'avoir des Unités et des Types de Garde en base.")
        return

    print(f"Création des besoins pour {units.count()} unités...")
    
    count = 0
    for unit in units:
        for shift_type in shift_types:
            for day in range(7): # Du Lundi (0) au Dimanche (6)
                # On crée un besoin de 2 personnes minimum pour chaque créneau
                need, created = NeedProfile.objects.get_or_create(
                    care_unit=unit,
                    shift_type=shift_type,
                    day_of_week=day,
                    defaults={
                        'min_staff': 2,
                        'ideal_staff': 3
                    }
                )
                if created:
                    count += 1
    
    print(f"Succès : {count} profils de besoins créés.")

if __name__ == '__main__':
    populate_needs()
