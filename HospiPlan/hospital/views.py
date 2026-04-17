from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, CreateView, UpdateView, DetailView, TemplateView
from django.urls import reverse_lazy
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta, date
from django.db.models import Prefetch
from django.db import models
from .models import Staff, Service, Shift, Absence, ShiftAssignment, CareUnit, ShiftType
from .forms import StaffForm, AbsenceForm, ShiftAssignmentForm
from .planner import AutoPlanner
from django.http import HttpResponse
from django.template.loader import get_template
from xhtml2pdf import pisa
import io

def dashboard(request):
    context = {
        'total_staff': Staff.objects.count(),
        'active_staff': Staff.objects.filter(is_active=True).count(),
        'total_services': Service.objects.count(),
        'total_shifts': Shift.objects.filter(start_datetime__date=timezone.now().date()).count(),
        'active_absences': Absence.objects.filter(expected_end_date__gte=timezone.now().date(), start_date__lte=timezone.now().date()).count(),
    }
    return render(request, 'hospital/dashboard.html', context)

def generate_planning(request):
    if request.method == 'POST':
        start_date = date.today()
        end_date = start_date + timedelta(days=7)
        planner = AutoPlanner(start_date, end_date)
        results = planner.generate()
        if results['success'] > 0:
            messages.success(request, f"Planning généré : {results['success']} affectations créées. Score : {results['quality_score']}/100")
        if results['failed'] > 0:
            messages.warning(request, f"Attention : {results['failed']} besoins n'ont pas pu être comblés.")
        return redirect('planning_grid')
    return redirect('dashboard')

# --- PLANNING GRID VIEW (STAFF-CENTRIC) ---
class PlanningGridView(TemplateView):
    template_name = 'hospital/planning_grid.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        start_date = date.today()
        days = [start_date + timedelta(days=i) for i in range(7)]
        staff_members = Staff.objects.filter(is_active=True).order_by('last_name')
        shift_types = ShiftType.objects.all().order_by('name')

        # Construction de la grille : grille[staff_id][date_string][shift_type_id] = assignment
        grille = {}
        all_assignments = ShiftAssignment.objects.filter(
            shift__start_datetime__date__in=days
        ).select_related('staff', 'shift__shift_type', 'shift__care_unit')

        for staff in staff_members:
            grille[staff.id] = {d.isoformat(): {st.id: None for st in shift_types} for d in days}

        for assign in all_assignments:
            d_str = assign.shift.start_datetime.date().isoformat()
            if assign.staff_id in grille and d_str in grille[assign.staff_id]:
                grille[assign.staff_id][d_str][assign.shift.shift_type_id] = assign

        # CALCUL DU SCORE DYNAMIQUE
        # On compare par rapport au MAX (idéal) pour que 100% soit la perfection
        stats = Shift.objects.filter(start_datetime__date__in=days).aggregate(
            min_total=models.Sum('min_staff'),
            max_total=models.Sum('max_staff')
        )
        total_min = stats['min_total'] or 0
        total_max = stats['max_total'] or 0
        total_assignments = all_assignments.count()

        if total_max > 0:
            # Le score est le pourcentage de remplissage vers l'objectif MAX
            coverage = (total_assignments / total_max) * 100
            # On plafonne à 100%
            quality_index = min(100, round(coverage))
        elif total_min > 0:
            # Fallback si max n'est pas défini
            quality_index = min(100, round((total_assignments / total_min) * 80))
        else:
            quality_index = 0


        context.update({
            'days': days,
            'staff_members': staff_members,
            'shift_types': shift_types,
            'grille_planning': grille,
            'quality_index': quality_index,
        })
        return context

# --- REST OF VIEWS ---
class StaffListView(ListView):
    model = Staff
    template_name = 'hospital/staff_list.html'
    context_object_name = 'staff_members'
    ordering = ['last_name']

    def get_queryset(self):
        queryset = super().get_queryset()
        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(
                models.Q(first_name__icontains=q) | 
                models.Q(last_name__icontains=q) |
                models.Q(email__icontains=q)
            )
        return queryset

class StaffCreateView(CreateView):
    model = Staff
    form_class = StaffForm
    template_name = 'hospital/staff_form.html'
    success_url = reverse_lazy('staff_list')

class StaffUpdateView(UpdateView):
    model = Staff
    form_class = StaffForm
    template_name = 'hospital/staff_form.html'
    success_url = reverse_lazy('staff_list')

class AbsenceListView(ListView):
    model = Absence
    template_name = 'hospital/absence_list.html'
    context_object_name = 'absences'
    ordering = ['-start_date']

class AbsenceCreateView(CreateView):
    model = Absence
    form_class = AbsenceForm
    template_name = 'hospital/absence_form.html'
    success_url = reverse_lazy('absence_list')

def service_list(request):
    services = Service.objects.all().order_by('name')
    return render(request, 'hospital/service_list.html', {'services': services})

def assign_staff(request, shift_id):
    shift = get_object_or_404(Shift, pk=shift_id)
    if request.method == 'POST':
        form = ShiftAssignmentForm(request.POST, shift=shift)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Affectation réussie.")
                return redirect('planning_grid')
            except Exception as e:
                messages.error(request, f"Erreur : {str(e)}")
    else:
        form = ShiftAssignmentForm(shift=shift)
    return render(request, 'hospital/assign_form.html', {'form': form, 'shift': shift})

def remove_assignment(request, assignment_id):
    assignment = get_object_or_404(ShiftAssignment, pk=assignment_id)
    try:
        assignment.delete()
        messages.success(request, "Affectation supprimée.")
    except Exception as e:
        messages.error(request, str(e))
    return redirect('planning_grid')

def export_planning_pdf(request):
    start_date = date.today()
    days = [start_date + timedelta(days=i) for i in range(7)]
    units = CareUnit.objects.all()
    context = {'days': days, 'units': units, 'export_mode': True}
    template = get_template('hospital/planning_grid.html')
    html = template.render(context)
    result = io.BytesIO()
    pdf = pisa.pisaDocument(io.BytesIO(html.encode("UTF-8")), result)
    if not pdf.err:
        response = HttpResponse(result.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = 'attachment; filename="planning.pdf"'
        return response
    return HttpResponse("Erreur PDF", status=500)
