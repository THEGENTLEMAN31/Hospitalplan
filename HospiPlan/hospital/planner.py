import datetime
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Staff, Shift, ShiftAssignment, CareUnit, NeedProfile, ShiftType, StaffCertification

class AutoPlanner:
    # Constantes de pénalités (Contraintes molles)
    PENALTY_PREFERENCE = 50      # Le soignant n'aime pas ce type de garde
    PENALTY_CONSECUTIVE_NIGHT = 100 # Trop de nuits consécutives
    PENALTY_WEEKEND_EQUITY = 30  # A déjà travaillé le week-end dernier
    PENALTY_OVERTIME = 10        # Par heure au-delà de 35h

    def __init__(self, start_date, end_date):
        self.start_date = start_date
        self.end_date = end_date
        self.results = {
            'success': 0,
            'failed': 0,
            'errors': [],
            'quality_score': 100,
            'total_penalties': 0
        }

    def generate(self):
        """Génère le planning pour la période donnée."""
        current_date = self.start_date
        while current_date <= self.end_date:
            self._plan_day(current_date)
            current_date += datetime.timedelta(days=1)
        
        self._finalize_score()
        return self.results

    def _finalize_score(self):
        """Calcule le score de qualité final (Base 100)."""
        if self.results['success'] == 0:
            self.results['quality_score'] = 0
            return
        
        # On réduit le score en fonction des pénalités accumulées
        # Moyenne de pénalité par affectation
        avg_penalty = self.results['total_penalties'] / self.results['success']
        # Score = 100 - (moyenne pondérée), min 0
        self.results['quality_score'] = max(0, round(100 - (avg_penalty / 2)))

    def _plan_day(self, day):
        """Planifie une journée spécifique."""
        day_of_week = day.weekday()
        needs = NeedProfile.objects.filter(day_of_week=day_of_week)
        
        for need in needs:
            start_time, duration = self._get_times_for_shift_type(need.shift_type)
            start_datetime = timezone.make_aware(datetime.datetime.combine(day, start_time))
            end_datetime = start_datetime + datetime.timedelta(hours=duration)

            shift = Shift.objects.filter(
                care_unit=need.care_unit,
                shift_type=need.shift_type,
                start_datetime=start_datetime
            ).first()

            if not shift:
                shift = Shift.objects.create(
                    care_unit=need.care_unit,
                    shift_type=need.shift_type,
                    start_datetime=start_datetime,
                    end_datetime=end_datetime,
                    min_staff=need.min_staff,
                    max_staff=need.ideal_staff or need.min_staff
                )

            current_count = shift.assignments.count()
            while current_count < shift.min_staff:
                best_candidate, penalty = self._find_best_candidate(shift)
                if best_candidate:
                    try:
                        with transaction.atomic():
                            ShiftAssignment.objects.create(staff=best_candidate, shift=shift)
                        self.results['success'] += 1
                        self.results['total_penalties'] += penalty
                        current_count += 1
                    except ValidationError as e:
                        self.results['failed'] += 1
                        self.results['errors'].append(f"Erreur d'affectation pour {best_candidate}: {e}")
                        break
                else:
                    self.results['failed'] += 1
                    self.results['errors'].append(f"Aucun candidat disponible pour {shift}")
                    break

    def _get_times_for_shift_type(self, shift_type):
        """Retourne (heure_debut, duree) selon le nom du type de garde."""
        name = shift_type.name.lower()
        if 'matin' in name:
            return datetime.time(7, 0), 8
        if 'soir' in name or 'après-midi' in name:
            return datetime.time(14, 0), 8
        if 'nuit' in name:
            return datetime.time(21, 0), 10
        return datetime.time(9, 0), shift_type.duration_hours

    def _find_best_candidate(self, shift):
        """Trouve le meilleur soignant en minimisant les pénalités."""
        assigned_staff_ids = shift.assignments.values_list('staff_id', flat=True)
        candidates = Staff.objects.filter(is_active=True).exclude(id__in=assigned_staff_ids)
        
        valid_candidates = []
        
        for staff in candidates:
            assignment = ShiftAssignment(staff=staff, shift=shift)
            try:
                assignment.clean()
                
                # Calcul du score de pénalité pour ce candidat
                penalty = 0
                
                # 1. Équité de charge (Heures hebdomadaires)
                hours = staff.get_weekly_hours(shift.start_datetime.date())
                if hours > 35:
                    penalty += (hours - 35) * self.PENALTY_OVERTIME
                else:
                    penalty += hours # Petit bonus pour ceux qui ont moins d'heures

                # 2. Préférences personnelles
                penalty += self._get_preference_penalty(staff, shift)
                
                # 3. Nuits consécutives
                if shift.shift_type.is_night_shift:
                    penalty += self._get_consecutive_nights_penalty(staff, shift)
                
                # 4. Équité des week-ends
                if shift.start_datetime.date().weekday() >= 5:
                    penalty += self._get_weekend_penalty(staff, shift)

                valid_candidates.append((staff, penalty))
            except ValidationError:
                continue
        
        if not valid_candidates:
            return None, 0
            
        # On trie par pénalité croissante
        valid_candidates.sort(key=lambda x: x[1])
        return valid_candidates[0]

    def _get_preference_penalty(self, staff, shift):
        """Pénalise si le shift ne correspond pas aux préférences."""
        penalty = 0
        prefs = staff.preferences.filter(
            models.Q(start_date__isnull=True) | models.Q(start_date__lte=shift.start_datetime.date()),
            models.Q(end_date__isnull=True) | models.Q(end_date__gte=shift.start_datetime.date())
        )
        
        for p in prefs:
            if 'DISLIKE_NIGHT' in p.type and shift.shift_type.is_night_shift:
                penalty += self.PENALTY_PREFERENCE
            if 'PREFER_MORNING' in p.type and 'matin' not in shift.shift_type.name.lower():
                penalty += self.PENALTY_PREFERENCE / 2
        return penalty

    def _get_consecutive_nights_penalty(self, staff, shift):
        """Pénalise si le soignant a déjà fait plusieurs nuits de suite."""
        # On regarde les 2 jours précédents
        yesterday = shift.start_datetime.date() - datetime.timedelta(days=1)
        prev_night = ShiftAssignment.objects.filter(
            staff=staff,
            shift__start_datetime__date=yesterday,
            shift__shift_type__is_night_shift=True
        ).exists()
        
        if prev_night:
            return self.PENALTY_CONSECUTIVE_NIGHT
        return 0

    def _get_weekend_penalty(self, staff, shift):
        """Pénalise si le soignant a travaillé le week-end précédent."""
        last_weekend = shift.start_datetime.date() - datetime.timedelta(days=7)
        had_weekend_shift = ShiftAssignment.objects.filter(
            staff=staff,
            shift__start_datetime__date__range=[last_weekend - datetime.timedelta(days=2), last_weekend + datetime.timedelta(days=2)],
            shift__start_datetime__date__week_day__in=[1, 7] # Dimanche=1, Samedi=7 en Django
        ).exists()
        
        if had_weekend_shift:
            return self.PENALTY_WEEKEND_EQUITY
        return 0

