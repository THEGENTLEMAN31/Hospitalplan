import datetime
from django.db import transaction, models
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Staff, Shift, ShiftAssignment, CareUnit, NeedProfile, ShiftType, StaffCertification, Absence, Contract

class AutoPlanner:
    PENALTY_PREFERENCE = 10
    PENALTY_OVERTIME = 15

    def __init__(self, start_date, end_date):
        self.start_date = start_date
        self.end_date = end_date
        self.results = {'success': 0, 'failed': 0, 'quality_score': 0, 'total_penalties': 0}
        
        # 1. CHARGEMENT MASSIF (Le seul moment où on touche à la DB)
        self.staff_cache = list(Staff.objects.filter(is_active=True).prefetch_related('certifications', 'preferences', 'contracts__contract_type'))
        self.absences_cache = list(Absence.objects.filter(expected_end_date__gte=start_date, start_date__lte=end_date))
        
        # 2. ÉTAT EN MÉMOIRE
        self.schedule = {staff.id: [] for staff in self.staff_cache}
        self.hours_tracker = {staff.id: 0 for staff in self.staff_cache}
        
        # Cache pour les certifications des soignants (ID -> set de certifs)
        self.staff_certs_map = {
            staff.id: set(sc.certification_id for sc in staff.certifications.all())
            for staff in self.staff_cache
        }

    def generate(self):
        with transaction.atomic():
            # Nettoyage initial
            ShiftAssignment.objects.filter(shift__start_datetime__date__range=[self.start_date, self.end_date]).delete()
            
            # Préparation des shifts avec prefetch des certifications (Crucial !)
            shifts_to_fill = list(self._prepare_all_shifts().prefetch_related('required_certifications'))
            
            # Cache des certifications par Shift ID (Pour éviter les requêtes SQL dans la boucle)
            shift_certs_map = {s.id: set(c.id for c in s.required_certifications.all()) for s in shifts_to_fill}
            
            # Priorité : Certifs + Criticité
            shifts_to_fill.sort(key=lambda s: (len(shift_certs_map.get(s.id, [])), s.care_unit.service.criticality_level, -s.start_datetime.timestamp()), reverse=True)

            assignments_to_create = []

            for shift in shifts_to_fill:
                duration = (shift.end_datetime - shift.start_datetime).total_seconds() / 3600
                required_cert_ids = shift_certs_map.get(shift.id, set())
                
                # RECHERCHE 100% MÉMOIRE (Vitesse pure)
                candidates = []
                for staff in self.staff_cache:
                    if self._is_memory_available(staff, shift, required_cert_ids):
                        h = self.hours_tracker[staff.id]
                        penalty = (h / 10)
                        if h > 35: penalty += self.PENALTY_OVERTIME
                        for p in staff.preferences.all():
                            if 'DISLIKE_NIGHT' in p.type and shift.shift_type.is_night_shift: penalty += self.PENALTY_PREFERENCE
                        candidates.append((staff, penalty))
                
                candidates.sort(key=lambda x: x[1])

                count = 0
                for staff, penalty in candidates:
                    if count >= shift.min_staff: break
                    
                    self.schedule[staff.id].append((shift.start_datetime, shift.end_datetime, shift.shift_type.is_night_shift))
                    self.hours_tracker[staff.id] += duration
                    assignments_to_create.append(ShiftAssignment(staff=staff, shift=shift))
                    self.results['success'] += 1
                    self.results['total_penalties'] += penalty
                    count += 1
                
                if count < shift.min_staff:
                    self.results['failed'] += (shift.min_staff - count)

            ShiftAssignment.objects.bulk_create(assignments_to_create)
        
        self._finalize_score()
        return self.results

    def _is_memory_available(self, staff, shift, req_cert_ids):
        # 1. Absence
        for a in self.absences_cache:
            if a.staff_id == staff.id and a.start_date <= shift.start_datetime.date() <= a.expected_end_date: return False
        
        # 2. Certifs (Utilisation de la MAP en mémoire, pas de SQL)
        if req_cert_ids:
            has_certs = self.staff_certs_map.get(staff.id, set())
            if not req_cert_ids.issubset(has_certs): return False

        # 3. Chevauchement et Repos (Mémoire)
        for start, end, was_night in self.schedule[staff.id]:
            if start < shift.end_datetime and end > shift.start_datetime: return False
            if was_night and shift.start_datetime > end and (shift.start_datetime - end) < datetime.timedelta(hours=11): return False
            if shift.shift_type.is_night_shift and start > shift.end_datetime and (start - shift.end_datetime) < datetime.timedelta(hours=11): return False

        # 4. Contrat (Cache)
        if shift.shift_type.is_night_shift:
            c = staff.contracts.all().first()
            if c and not c.contract_type.night_shift_allowed: return False
        return True

    def _prepare_all_shifts(self):
        """Prépare les objets Shift sans requêtes SQL inutiles."""
        curr = self.start_date
        while curr <= self.end_date:
            needs = NeedProfile.objects.filter(day_of_week=curr.weekday()).select_related('care_unit__service', 'shift_type')
            for n in needs:
                start_time, duration = self._get_times_for_shift_type(n.shift_type)
                start_dt = timezone.make_aware(datetime.datetime.combine(curr, start_time))
                s, created = Shift.objects.get_or_create(care_unit=n.care_unit, shift_type=n.shift_type, start_datetime=start_dt, 
                                           defaults={'end_datetime': start_dt + datetime.timedelta(hours=duration),
                                                     'min_staff': n.min_staff, 'max_staff': n.ideal_staff})
                if created:
                    if 'Urgences' in n.care_unit.name:
                        c = StaffCertification.objects.filter(certification__name__icontains='SAMU').first()
                        if c: s.required_certifications.add(c.certification)
                    elif 'Bloc' in n.care_unit.name or 'Réveil' in n.care_unit.name:
                        c = StaffCertification.objects.filter(certification__name__icontains='Bloc').first()
                        if c: s.required_certifications.add(c.certification)
            curr += datetime.timedelta(days=1)
        return Shift.objects.filter(start_datetime__date__range=[self.start_date, self.end_date])

    def _finalize_score(self):
        total = self.results['success'] + self.results['failed']
        if total == 0: return
        coverage = (self.results['success'] / total) * 100
        penalty = (self.results['total_penalties'] / self.results['success'] * 2) if self.results['success'] > 0 else 0
        self.results['quality_score'] = max(0, round(coverage - penalty))

    def _get_times_for_shift_type(self, st):
        n = st.name.lower()
        if 'matin' in n: return datetime.time(7, 0), 8
        if 'soir' in n or 'après-midi' in n: return datetime.time(14, 0), 8
        if 'nuit' in n: return datetime.time(21, 0), 10
        return datetime.time(9, 0), st.duration_hours
